# Zomato AI Data Intelligence Platform

**Conversational business analytics powered by Text-to-SQL, RAG and an end-to-end data pipeline.**

[![Live Demo](https://img.shields.io/badge/Live-Demo-success)](https://llm-rag-data-pipeline.vercel.app/) ![Python](https://img.shields.io/badge/Python-3776AB) ![Next.js](https://img.shields.io/badge/Next.js-black) ![FastAPI](https://img.shields.io/badge/FastAPI-009688) ![Status](https://img.shields.io/badge/Version-1.0-blue)

[Live application](https://llm-rag-data-pipeline.vercel.app/) · [Source code](https://github.com/vishnu210603/llm-rag-data-pipeline) · [Original tutorial](https://www.youtube.com/watch?v=kYwaNMQ3XT8)

## Overview

What if exploring millions of business transactions were as simple as asking a question?

This project combines data engineering, natural-language SQL generation, semantic review retrieval and interactive business intelligence in a single web application. It extends Darshil Parmar's Zomato AI Data Engineering tutorial into an independently deployed full-stack product that others can explore without setting up the pipeline locally.

The goal is to reduce the friction between a business question and an evidence-based answer, rather than replace the need for reliable data models or analytical validation.

## Dataset

| Dataset characteristic | Scale |
|---|---:|
| Orders | 10 million |
| Customer reviews | 300,000 |
| Source datasets | 7 |
| Total source data | 2+ GB |

The underlying dataset comes from the tutorial project and is intended for demonstration, not as an authoritative representation of Zomato's actual business performance. The current RAG implementation searches a bounded review sample, not the complete corpus.

## Try the application

Open the [live demo](https://llm-rag-data-pipeline.vercel.app/) and choose a mode from the sidebar.

| Mode | What it does | Example question |
|---|---|---|
| AI Analyst | Generates SQL, executes analytical queries and presents results with tables and charts | Which five cities generate the highest revenue? |
| Customer Intelligence | Retrieves relevant customer reviews and synthesizes qualitative feedback | What do customers say about packaging in Bangalore? |
| Business Dashboard | Displays KPIs, revenue trends and city/cuisine performance | Explore the dashboard directly |

Initial requests may be slow because the backend uses free-tier hosting. The live demo also depends on available Snowflake credits and LLM API quotas.

## System architecture

```mermaid
flowchart TB
    subgraph Pipeline[Data engineering - local orchestration]
        A[Source datasets] --> B[Snowflake raw stage]
        B --> C[RAW tables]
        C --> D[dbt staging models]
        D --> E[dbt analytical marts]
        D --> F[Review enrichment via Groq]
        F --> G[AI enrichment tables and marts]
        H[Apache Airflow] -. orchestrates .-> B
        H -. orchestrates .-> D
        H -. orchestrates .-> F
    end
    subgraph Warehouse[Snowflake - restricted analytical access]
        E --> I[Approved analytical tables and views]
        D --> J[Approved review view]
        G --> K[Approved enrichment view]
    end
    subgraph Backend[Render - FastAPI]
        L[API authentication and rate limits]
        L --> M[Text-to-SQL engine]
        L --> N[RAG engine]
        L --> O[Dashboard endpoints]
        M --> P[SQLGlot validation]
        P --> I
        O --> I
        N --> J
        N --> K
        N --> Q[FastEmbed MiniLM]
        M <--> R[Groq GPT-OSS-20B]
        N <--> R
    end
    subgraph Frontend[Vercel - Next.js]
        S[User interface] <--> T[Server-side API proxy]
        S --> U[Tables and Recharts visualizations]
    end
    T <--> L
```

Airflow is intended to orchestrate the batch pipeline locally; continuous scheduled refresh in the cloud is not part of the current deployment. The deployed application queries existing warehouse data independently of the local Airflow process.

## Request workflows

### Text-to-SQL

```mermaid
flowchart TD
    A[Business question] --> B[Next.js server-side proxy]
    B --> C[FastAPI authentication and rate limit]
    C --> D[LLM receives question and approved schema context]
    D --> E[Generate SQL]
    E --> F{SQL validation passes?}
    F -- No --> G[Return controlled error]
    F -- Yes --> H[Execute using restricted Snowflake role]
    H --> I[Bounded result set]
    I --> J[Summarize results and select chart]
    J --> K[Answer, table and visualization]
```

The SQL engine uses explicit schema context and business definitions, SQLGlot parsing, approved relation checks, read-only warehouse permissions and bounded output. These controls reduce risk but do not guarantee semantic correctness or enforce aggregation in every possible generated query.

### Retrieval-augmented generation

```mermaid
flowchart TD
    A[Customer feedback question] --> B[Detect supported filters]
    B --> C[Retrieve scoped review sample from Snowflake]
    C --> D[Normalize and deduplicate reviews]
    D --> E[Generate or reuse MiniLM embeddings]
    A --> F[Embed question]
    E --> G[Similarity scoring]
    F --> G
    G --> H[Diversity-aware selection - up to 8 reviews]
    H --> I[LLM synthesis with evidence and coverage context]
    I --> J[Answer and supporting review excerpts]
```

Current retrieval uses up to 500 sampled reviews and up to eight selected excerpts, with bounded caching. It supports qualitative discovery, not reliable population-wide complaint rankings. Enrichment is currently demonstrated on a small subset of reviews.

### Deployment and security boundary

```mermaid
sequenceDiagram
    actor User
    participant Web as Vercel Next.js
    participant API as Render FastAPI
    participant DB as Snowflake
    participant LLM as Groq
    User->>Web: Ask a question
    Web->>API: Allowed endpoint + server-side API key
    API->>API: Authenticate and rate limit
    API->>LLM: Generate SQL or synthesize evidence
    API->>DB: Restricted query using RSA service account
    DB-->>API: Query results
    API-->>Web: Structured response
    Web-->>User: Answer, evidence and charts
```

The sequence is illustrative: the order of LLM and database calls varies by mode. The shared backend secret is not end-user authentication; a publicly accessible frontend proxy can still be used by anonymous visitors.

## Technology stack

| Layer | Technologies |
|---|---|
| Ingestion and orchestration | Apache Airflow, Docker Compose |
| Warehouse | Snowflake |
| Transformation | dbt Core |
| LLM | GPT-OSS-20B via Groq |
| Embeddings | FastEmbed, sentence-transformers/all-MiniLM-L6-v2 |
| Query validation | SQLGlot |
| Backend | Python, FastAPI, Uvicorn |
| Frontend | Next.js, TypeScript, Tailwind CSS |
| Visualization | Recharts |
| Deployment | Render, Vercel |

## My contributions beyond the tutorial

The original tutorial provides the dataset and foundational data engineering and AI workflows. My extensions focus on productization and accessibility:

- Built a custom Next.js interface and separate FastAPI backend instead of relying on a locally running Streamlit interface.
- Integrated GPT-OSS-20B through Groq and local MiniLM embeddings to reduce reliance on paid inference and embedding APIs.
- Enhanced review retrieval with supported metadata filters, deduplication, diversity-aware selection, caching and evidence presentation.
- Added SQL structural validation, bounded query results and restricted warehouse permissions.
- Implemented RSA service-account authentication, server-side API proxying and basic API rate limiting.
- Created a unified interface for conversational analytics, review intelligence, KPI dashboards and interactive visualizations.
- Deployed frontend and backend independently so others can test the application online.

## Repository structure

```text
llm-rag-data-pipeline/
├── airflow/                 # Local batch orchestration
│   └── dags/
│       └── zomato_batch.py
├── zomato/                  # dbt project
├── ai/                      # AI experiments and enrichment scripts
├── backend/
│   ├── main.py              # FastAPI routes
│   ├── config.py            # Runtime configuration
│   ├── database.py          # Snowflake access
│   ├── sql_engine.py        # Text-to-SQL
│   ├── rag_engine.py        # Review retrieval
│   ├── security.py          # Authentication and rate limits
│   └── requirements.txt
└── frontend/
    ├── src/app/             # Next.js pages and API proxy
    ├── src/components/      # Chat, dashboard, charts and tables
    └── src/lib/             # API client and types
```

## Local development

### Prerequisites

- Python 3.13.2 (used for the deployed backend)
- Node.js compatible with the frontend's Next.js version and npm
- Snowflake account with the required transformed tables and restricted views
- Groq API key
- RSA key pair registered for the Snowflake service user
- Docker Compose and dbt for running the data pipeline locally

### 1. Clone and install the backend

```bash
git clone https://github.com/vishnu210603/llm-rag-data-pipeline.git
cd llm-rag-data-pipeline
python -m venv .venv-prod
```

Windows PowerShell:

```powershell
.\.venv-prod\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
```

macOS/Linux:

```bash
source .venv-prod/bin/activate
python -m pip install -r backend/requirements.txt
```

### 2. Configure backend environment

Create `ai/.env` locally (never commit it):

```dotenv
APP_ENV=development
API_SECRET=replace_with_a_long_random_secret
GROQ_API_KEY=your_groq_key
SNOWFLAKE_ACCOUNT=your_account
SNOWFLAKE_API_USER=ZOMATO_API_USER
SNOWFLAKE_API_ROLE=ZOMATO_API_ROLE
SNOWFLAKE_WAREHOUSE=ZOMATO_WH
SNOWFLAKE_PRIVATE_KEY_PATH=secrets/rsa_key.p8
SNOWFLAKE_PRIVATE_KEY_PASSPHRASE=your_key_passphrase
```

Generate a random API secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Provision the service user and approved database views separately. These environment variables alone do not create the warehouse or load data.

### 3. Run the backend

From the repository root:

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Check `http://127.0.0.1:8000/api/live` for process liveness.

### 4. Run the frontend

Create `frontend/.env.local`:

```dotenv
BACKEND_API_URL=http://127.0.0.1:8000
API_SECRET=the_same_secret_as_the_backend
```

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. Keep secrets server-side; do not use the `NEXT_PUBLIC_` prefix for them.

### 5. Data pipeline

The local Airflow DAG coordinates raw ingestion, dbt transformations and review enrichment. Configure the source stage, dbt profiles and ETL credentials for your own Snowflake account before running the DAG. From the `airflow/` directory, `docker compose up -d` starts the configured services. The repository is not a one-command reproduction of the original source datasets or warehouse provisioning.

## API reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/live` | Public process liveness |
| GET | `/api/health` | Authenticated warehouse connectivity |
| GET | `/api/metrics` | Business KPIs |
| GET | `/api/dashboard` | Dashboard datasets |
| POST | `/api/chat/sql` | Natural-language structured analytics |
| POST | `/api/chat/rag` | Customer review intelligence |

Protected backend endpoints require the `X-API-Key` header. The frontend proxy supplies this server-side.

Example local request (PowerShell, with `$env:API_SECRET` already set):

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/api/chat/sql `
  -Headers @{ 'X-API-Key' = $env:API_SECRET } `
  -ContentType 'application/json' `
  -Body (@{question='Which five cities generate the highest revenue?'} | ConvertTo-Json)
```

## Cloud deployment

**Render:** Python web service, repository root as working directory, build command `pip install -r backend/requirements.txt`, start command `python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT`, health check `/api/live`. Set `APP_ENV=production`, configure the backend environment and mount the encrypted RSA key as a secret file. Set the key path to `/etc/secrets/rsa_key.p8` when using that Render secret-file location.

**Vercel:** Import the `frontend` directory as a Next.js project. Set `BACKEND_API_URL` to the Render service base URL and `API_SECRET` to the matching backend secret. Use the standard Next.js build configuration.

## Current limitations

- RAG uses sampled retrieval; full-corpus sentiment statistics and complaint rankings are not supported reliably yet.
- SQL and RAG are separate user-selected modes; autonomous hybrid planning is not deployed.
- Generated SQL and interpretations may be incorrect even when structurally valid.
- Free hosting can introduce cold starts, timeouts and memory constraints; API quotas and Snowflake trial credits limit availability.
- Current rate limiting is process-local and is not a complete production abuse-prevention system.
- The pipeline's continuous cloud scheduling and full production load testing are not established.
- Public access requires appropriate dataset permissions, credential rotation, privacy review and end-user access controls where necessary.

## Version 2 roadmap

The next version aims to move beyond static schema prompts and fixed retrieval toward a more independent analytical engine.

```mermaid
flowchart TD
    A[Question and conversation context] --> B[Bounded analytical planner]
    B --> C[Dynamic schema and metric catalog]
    B --> D[SQL tool]
    B --> E[Full-corpus semantic retrieval]
    B --> F[Sentiment and topic aggregation]
    C --> D
    D --> G[Evidence and result validation]
    E --> G
    F --> G
    G --> H{More evidence needed?}
    H -- Yes, within budget --> B
    H -- No or budget exhausted --> I[Grounded answer and visualization]
```

- [ ] Offline embeddings and persistent indexing of the complete eligible review corpus
- [ ] Open-source sentiment classification and topic discovery
- [ ] Adaptive retrieval and population-level aggregation
- [ ] Dynamic schema discovery and semantic metric catalog
- [ ] Automatic SQL, RAG and hybrid tool selection
- [ ] Multi-step analysis and SQL correction
- [ ] Evidence validation and conversational context
- [ ] Latency profiling, caching and evaluation benchmarks
- [ ] Evaluate DuckDB/Parquet migration to reduce dependence on Snowflake trial credits

These are planned features, not current capabilities. The development goal is zero additional paid infrastructure where feasible; sustained free cloud deployment at full scale is not guaranteed.

## Acknowledgements

Special thanks to **Darshil Parmar** for the foundational [Zomato AI Data Engineering tutorial](https://www.youtube.com/watch?v=kYwaNMQ3XT8). This project builds on his tutorial's dataset and pipeline concepts, extending them with a custom full-stack interface, backend APIs, retrieval improvements, security controls and cloud deployment for others to explore.

## Author

**Vishnu Yadav** — IIT Roorkee

[GitHub](https://github.com/vishnu210603) · [Live application](https://llm-rag-data-pipeline.vercel.app/)

Feedback, questions and suggestions are welcome. This is an educational portfolio project and is not affiliated with Zomato. Check the original dataset and repository terms before redistributing source data or derived assets.
