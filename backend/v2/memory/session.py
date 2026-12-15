
import json
import time

from backend.v2.memory.store import memory_store
from backend.v2.memory.context import context_engine
from backend.v2.intelligence.agent import agent


class ConversationManager:

    def __init__(self):

        self.store = memory_store
        self.context = context_engine
        self.agent = agent

    def create_session(self, title="New conversation"):

        return self.store.create_session(title)

    def get_session(self, session_id):

        return self.store.get_session(session_id)

    def list_sessions(self, limit=50):

        return self.store.list_sessions(limit)

    def get_history(self, session_id, limit=20):

        return self.store.get_messages(
            session_id,
            limit
        )

    def delete_session(self, session_id):

        return self.store.delete_session(session_id)

    def clear_session(self, session_id):

        return self.store.clear_session(session_id)

    def build_metadata(self, result):

        evidence = result.get("evidence", [])

        cities = self.context.extract_entities({
            "evidence": evidence
        })

        metrics = self.context.extract_metrics(
            result.get("question", "")
        )

        compact_evidence = []

        for item in evidence:

            if item.get("status") in {
                "error", "failed", "no_evidence"
            }:
                continue

            entry = {
                "tool": item.get("tool"),
                "source": item.get("source"),
                "status": item.get(
                    "status", "returned"
                )
            }

            if item.get("tool") == "execute_sql":

                entry["columns"] = item.get(
                    "columns", []
                )

                entry["rows"] = item.get(
                    "rows", []
                )[:10]

                entry["sql"] = item.get("sql")

                entry["row_count"] = item.get(
                    "row_count", 0
                )

            elif item.get("tool") == "search_reviews":

                entry["scope"] = item.get(
                    "scope", {}
                )

                entry["retrieved_templates"] = item.get(
                    "retrieved_templates", 0
                )

            elif item.get("tool") == "get_weather":

                entry["location"] = item.get(
                    "location", {}
                )

                entry["retrieved_at"] = item.get(
                    "retrieved_at"
                )

            compact_evidence.append(entry)

        return {
            "status": result.get("status"),
            "cities": cities,
            "metrics": metrics,
            "tool_calls": result.get(
                "tool_calls", 0
            ),
            "tools_used": [
                item.get("tool")
                for item in result.get(
                    "execution_trace", []
                )
            ],
            "evidence": compact_evidence,
            "generated_at": result.get(
                "generated_at"
            ),
            "fallback_used": result.get(
                "fallback_used", False
            )
        }

    def chat(self, question, session_id=None):

        start = time.perf_counter()

        if not isinstance(question, str):
            raise ValueError("Question must be text")

        question = question.strip()

        if not question or len(question) > 2000:
            raise ValueError("Invalid question length")

        new_session = session_id is None

        if new_session:

            session_id = self.create_session(
                title=question[:80]
            )

        session = self.store.get_session(session_id)

        if not session:
            raise ValueError("Session does not exist")

        # Retrieve history before saving the new
        # question to avoid duplicating it in context.

        conversation_context = (
            self.context.build_context(
                session_id,
                question
            )
        )

        # Persist the incoming user message.

        user_message_id = self.store.add_message(
            session_id,
            "user",
            question,
            metadata={
                "is_follow_up": (
                    conversation_context["is_follow_up"]
                ),
                "requested_metrics": (
                    conversation_context[
                        "requested_metrics"
                    ]
                )
            }
        )

        # Execute the existing autonomous agent.

        try:

            result = self.agent.execute(
                question,
                conversation_context=(
                    conversation_context
                    if conversation_context["has_history"]
                    else None
                )
            )

        except Exception as error:

            result = {
                "status": "error",
                "question": question,
                "answer": None,
                "agent_error": type(error).__name__,
                "evidence": [],
                "execution_trace": [],
                "tool_calls": 0
            }

        answer = result.get("answer")

        if not answer:

            answer = (
                "I could not complete this analysis. "
                "Please try again or refine the question."
            )

        metadata = self.build_metadata(result)

        assistant_message_id = self.store.add_message(
            session_id,
            "assistant",
            answer,
            metadata=metadata
        )

        # Preserve the existing agent response structure.

        return {
            **result,
            "answer": answer,
            "session_id": session_id,
            "new_session": new_session,
            "user_message_id": user_message_id,
            "assistant_message_id": assistant_message_id,
            "memory": {
                "is_follow_up": (
                    conversation_context["is_follow_up"]
                ),
                "history_messages": len(
                    conversation_context["history"]
                ),
                "previous_cities": (
                    conversation_context["active_cities"]
                ),
                "previous_metrics": (
                    conversation_context["previous_metrics"]
                ),
                "requested_metrics": (
                    conversation_context["requested_metrics"]
                ),
                "context_characters": (
                    len(self.context.serialize(
                        conversation_context
                    ))
                    if conversation_context["has_history"]
                    else 0
                ),
                "stored_cities": metadata["cities"],
                "stored_metrics": metadata["metrics"]
            },
            "conversation_total_seconds": round(
                time.perf_counter() - start,
                4
            )
        }


conversation_manager = ConversationManager()


if __name__ == "__main__":

    import argparse

    parser = argparse.ArgumentParser(
        description="Conversational intelligence CLI"
    )

    parser.add_argument(
        "question",
        nargs="+",
        help="Business analytics question"
    )

    parser.add_argument(
        "--session",
        default=None,
        help="Existing conversation session ID"
    )

    args = parser.parse_args()

    result = conversation_manager.chat(
        question=" ".join(args.question),
        session_id=args.session
    )

    print(json.dumps(
        result,
        indent=2,
        default=str,
        ensure_ascii=False
    ))
