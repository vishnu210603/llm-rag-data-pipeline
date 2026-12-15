import json
import re
import time
from functools import lru_cache
import numpy as np
from fastembed import TextEmbedding
from backend.v2.config import DATA_DIR
from backend.v2.connectors.registry import registry
INDEX_DIR = DATA_DIR / "review_index"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
@lru_cache(maxsize=1)
def load_model():
    return TextEmbedding(
        model_name=MODEL_NAME,
        threads=2
    )
@lru_cache(maxsize=1)
def load_index():
    manifest = json.loads(
        (INDEX_DIR / "manifest.json").read_text(
            encoding="utf-8"
        )
    )
    if manifest["model"] != MODEL_NAME:
        raise RuntimeError("Embedding model mismatch")
    with np.load(
        INDEX_DIR / "review_index.npz",
        allow_pickle=False
    ) as index:
        embeddings = index["embeddings"]
        texts = index["texts"].tolist()
    if embeddings.shape != (len(texts), 384):
        raise RuntimeError("Invalid index dimensions")
    if not np.isfinite(embeddings).all():
        raise RuntimeError("Invalid embeddings")
    return embeddings, texts, manifest
STOP_WORDS = {
    "what", "are", "the", "in", "of", "for",
    "and", "is", "a", "an", "to", "about",
    "customers", "customer", "reviews", "review",
    "show", "me", "tell", "some", "most",
    "complaints", "complaint", "issues",
    "feedback", "problems", "people", "say"
}
class ReviewSearchEngine:
    name = "search_reviews"
    def __init__(self):
        self.database = registry.get("duckdb")
    @lru_cache(maxsize=1)
    def get_cities(self):
        rows = self.database.execute("""
            SELECT DISTINCT city
            FROM api_reviews
            WHERE city IS NOT NULL
            ORDER BY city
        """)
        return {
            row["city"].lower(): row["city"]
            for row in rows
        }
    def resolve_city(self, city):
        if not city:
            return None
        aliases = {
            "bengaluru": "bangalore",
            "bombay": "mumbai",
            "calcutta": "kolkata",
            "madras": "chennai"
        }
        city = city.lower().strip()
        city = aliases.get(city, city)
        resolved = self.get_cities().get(city)
        if not resolved:
            raise ValueError("City not found in dataset")
        return resolved
    def detect_city(self, question):
        question = question.lower()
        aliases = {
            "bengaluru": "Bangalore",
            "bombay": "Mumbai",
            "calcutta": "Kolkata",
            "madras": "Chennai"
        }
        matches = set()
        for alias, city in aliases.items():
            if re.search(
                r"\b" + re.escape(alias) + r"\b",
                question
            ):
                matches.add(city)
        for city in self.get_cities():
            if re.search(
                r"\b" + re.escape(city) + r"\b",
                question
            ):
                matches.add(
                    self.get_cities()[city]
                )
        if len(matches) == 1:
            return next(iter(matches))
        if len(matches) > 1:
            raise ValueError(
                "Multiple cities detected. "
                "Search each city separately."
            )
        return None
    def detect_sentiment(self, question):
        question = question.lower()
        negative = re.search(
            r"\b(complaints?|problems?|issues?|"
            r"negative|poor|bad|worst|unhappy|"
            r"delays?|overpriced|dissatisfied)\b",
            question
        )
        positive = re.search(
            r"\b(positive|praise|excellent|"
            r"happy|best|appreciate|helpful|"
            r"satisfied|good)\b",
            question
        )
        if negative and not positive:
            return "negative"
        if positive and not negative:
            return "positive"
        return "all"
    def tokenize(self, text):
        return {
            word for word in re.findall(
                r"[a-z0-9]+",
                text.lower()
            )
            if word not in STOP_WORDS
        }
    def build_scope(self, city, sentiment):
        conditions = [
            "comment IS NOT NULL",
            "TRIM(comment) != ''"
        ]
        if city:
            safe_city = city.replace("'", "''")
            conditions.append(
                f"city = '{safe_city}'"
            )
        if sentiment == "negative":
            conditions.append(
                "rating BETWEEN 1 AND 2"
            )
        elif sentiment == "positive":
            conditions.append(
                "rating BETWEEN 4 AND 5"
            )
        elif sentiment == "neutral":
            conditions.append("rating = 3")
        return " AND ".join(conditions)
    def get_scoped_reviews(self, scope):
        rows = self.database.execute(f"""
            SELECT
                LOWER(TRIM(comment)) AS text,
                COUNT(*) AS frequency,
                ROUND(AVG(rating), 2) AS avg_rating,
                MIN(review_id) AS example_review_id
            FROM api_reviews
            WHERE {scope}
            GROUP BY text
            ORDER BY text
        """)
        total = self.database.execute(f"""
            SELECT COUNT(*) AS total
            FROM api_reviews
            WHERE {scope}
        """)
        expected = int(total[0]["total"])
        actual = sum(
            int(row["frequency"])
            for row in rows
        )
        if actual != expected:
            raise RuntimeError(
                "Incomplete scoped review retrieval"
            )
        return rows
    def diversify(
        self,
        candidates,
        embeddings,
        top_k
    ):
        selected = []
        remaining = candidates.copy()
        while remaining and len(selected) < top_k:
            best = None
            best_score = float("-inf")
            for candidate in remaining:
                relevance = candidate["score"]
                if selected:
                    redundancy = max(
                        float(
                            embeddings[candidate["idx"]]
                            @ embeddings[item["idx"]]
                        )
                        for item in selected
                    )
                else:
                    redundancy = 0.0
                mmr_score = (
                    0.8 * relevance
                    - 0.2 * redundancy
                )
                if mmr_score > best_score:
                    best_score = mmr_score
                    best = candidate
            selected.append(best)
            remaining.remove(best)
        return selected
    def execute(
        self,
        question,
        city=None,
        sentiment="auto",
        top_k=8
    ):
        start = time.perf_counter()
        if not isinstance(question, str):
            raise ValueError("Question must be text")
        if not question.strip() or len(question) > 2000:
            raise ValueError("Invalid question length")
        if type(top_k) is not int or not 1 <= top_k <= 15:
            raise ValueError("top_k must be between 1 and 15")
        if sentiment not in {
            "auto", "all", "positive",
            "negative", "neutral"
        }:
            raise ValueError("Invalid sentiment")
        city = (
            self.resolve_city(city)
            if city
            else self.detect_city(question)
        )
        if sentiment == "auto":
            sentiment = self.detect_sentiment(
                question
            )
        scope = self.build_scope(
            city,
            sentiment
        )
        scoped_rows = self.get_scoped_reviews(
            scope
        )
        scoped_total = sum(
            int(row["frequency"])
            for row in scoped_rows
        )
        if not scoped_rows:
            return {
                "status": "no_evidence",
                "tool": self.name,
                "question": question,
                "scope": {
                    "city": city,
                    "rating_sentiment": sentiment,
                    "review_count": 0
                },
                "sources": []
            }
        embeddings, texts, manifest = load_index()
        text_to_idx = {
            text: idx
            for idx, text in enumerate(texts)
        }
        missing = [
            row["text"]
            for row in scoped_rows
            if row["text"] not in text_to_idx
        ]
        if missing:
            raise RuntimeError(
                "Review index is stale. Rebuild it."
            )
        search_query = question
        if city:
            search_query = re.sub(
                r"\b" + re.escape(city) + r"\b",
                "",
                search_query,
                flags=re.IGNORECASE
            )
        model = load_model()
        vector = np.asarray(
            list(model.embed([search_query]))[0],
            dtype=np.float32
        )
        norm = np.linalg.norm(vector)
        if not np.isfinite(norm) or norm <= 1e-12:
            raise RuntimeError("Invalid query embedding")
        vector /= norm
        semantic_scores = embeddings @ vector
        query_tokens = self.tokenize(search_query)
        candidates = []
        for row in scoped_rows:
            idx = text_to_idx[row["text"]]
            semantic = float(
                semantic_scores[idx]
            )
            text_tokens = self.tokenize(
                row["text"]
            )
            lexical = (
                len(query_tokens & text_tokens)
                / max(len(query_tokens), 1)
            )
            score = (
                0.85 * semantic
                + 0.15 * lexical
            )
            candidates.append({
                "idx": idx,
                "score": score,
                "semantic": semantic,
                "lexical": lexical,
                "row": row
            })
        candidates.sort(
            key=lambda item: (
                -item["score"],
                item["idx"]
            )
        )
        selected = self.diversify(
            candidates[:max(top_k * 4, 30)],
            embeddings,
            top_k
        )
        sources = []
        for rank, item in enumerate(selected, 1):
            row = item["row"]
            frequency = int(row["frequency"])
            sources.append({
                "source_id": f"R{rank}",
                "review_id": row["example_review_id"],
                "text": row["text"],
                "frequency_in_scope": frequency,
                "share_of_scope_pct": round(
                    100 * frequency / scoped_total,
                    4
                ),
                "avg_rating": row["avg_rating"],
                "semantic_similarity": round(
                    item["semantic"], 4
                ),
                "lexical_similarity": round(
                    item["lexical"], 4
                ),
                "retrieval_score": round(
                    item["score"], 4
                )
            })
        represented = sum(
            item["frequency_in_scope"]
            for item in sources
        )
        return {
            "status": "success",
            "tool": self.name,
            "question": question,
            "scope": {
                "city": city,
                "rating_sentiment": sentiment,
                "review_count": scoped_total,
                "unique_texts": len(scoped_rows)
            },
            "index": {
                "model": manifest["model"],
                "unique_texts": len(texts),
                "total_reviews_at_build": (
                    manifest["total_reviews"]
                )
            },
            "retrieved_templates": len(sources),
            "represented_review_records": represented,
            "represented_share_pct": round(
                100 * represented / scoped_total,
                2
            ),
            "sources": sources,
            "execution_seconds": round(
                time.perf_counter() - start,
                4
            ),
            "limitations": [
                "Corpus contains repeated review templates.",
                "Sentiment filters use numeric ratings.",
                "Rating and textual sentiment can disagree.",
                "Similarity is not a confidence probability.",
                "Retrieved frequencies are not topic prevalence.",
                "Review IDs are representative examples.",
                "Review dates are unavailable."
            ]
        }
review_search = ReviewSearchEngine()
if __name__ == "__main__":
    import sys
    question = (
        " ".join(sys.argv[1:])
        if len(sys.argv) > 1
        else "What are the packaging complaints in Bangalore?"
    )
    result = review_search.execute(question)
    print(json.dumps(
        result,
        indent=2,
        default=str
    ))
