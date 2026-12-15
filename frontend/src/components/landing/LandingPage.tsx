
"use client";

import { useState } from "react";
import Link from "next/link";

import {
  ArrowRight,
  ArrowUpRight,
  Activity,
  Database,
  Sparkles,
  ChartNoAxesCombined,
  Search,
  Layers,
  GitFork,
  ShieldCheck,
  Cpu,
  Globe,
  Menu,
  X,
  Check,
  BookOpen,
  ChevronDown,
  Workflow,
  Braces,
  Play,
  LayoutDashboard,
} from "lucide-react";

const GITHUB =
  "https://github.com/vishnu210603/llm-rag-data-pipeline";

const TUTORIAL =
  "https://www.youtube.com/watch?v=kYwaNMQ3XT8";

const modules = [
  {
    icon: LayoutDashboard,
    title: "Business Overview",
    section: "Overview",
    category: "DESCRIPTIVE ANALYTICS",
    description:
      "Explore revenue, orders, delivery performance and city-level business metrics.",
    example: "Understand business performance across cities.",
  },
  {
    icon: Sparkles,
    title: "AI Analyst",
    section: "AI Analyst",
    category: "AGENTIC INTELLIGENCE",
    description:
      "Ask business questions in natural language and inspect the tools, queries and evidence behind each answer.",
    example: "Which cities generate the highest delivered revenue?",
  },
  {
    icon: Activity,
    title: "Business Health",
    section: "Business Health",
    category: "PROACTIVE INTELLIGENCE",
    description:
      "Identify unusual changes in business metrics using statistical anomaly detection.",
    example: "Detect unusual cancellation patterns in Bangalore.",
  },
  {
    icon: ChartNoAxesCombined,
    title: "Forecast Studio",
    section: "Forecast Studio",
    category: "PREDICTIVE ANALYTICS",
    description:
      "Compare forecasting models, historical backtests and estimated uncertainty ranges.",
    example: "Forecast revenue beyond the historical snapshot.",
  },
  {
    icon: Search,
    title: "Investigations",
    section: "Investigations",
    category: "DIAGNOSTIC INTELLIGENCE",
    description:
      "Investigate historical events using comparable periods and segment-level evidence.",
    example: "Investigate cancellation rates on February 2, 2026.",
  },
  {
    icon: Database,
    title: "Data Sources",
    section: "Data Sources",
    category: "CONNECTED INTELLIGENCE",
    description:
      "Understand data provenance, freshness, external weather and available analytical tools.",
    example: "Inspect dataset coverage and connected sources.",
  },
];

const architecture = [
  {
    icon: Database,
    title: "Data engineering",
    tools: ["Airflow", "Snowflake", "dbt", "Parquet"],
    description:
      "Transform historical business records into structured analytical datasets.",
  },
  {
    icon: Layers,
    title: "Analytical storage",
    tools: ["DuckDB", "SQLite", "Vector Index"],
    description:
      "Local analytical storage, semantic retrieval, caching and conversation memory.",
  },
  {
    icon: Cpu,
    title: "Intelligence engine",
    tools: ["Groq", "SQLGlot", "FastEmbed", "Python"],
    description:
      "Autonomous tool orchestration, statistical models and validated SQL generation.",
  },
  {
    icon: Braces,
    title: "Application layer",
    tools: ["FastAPI", "Next.js", "TypeScript", "Recharts"],
    description:
      "An interactive application exposing intelligence through a unified workspace.",
  },
];

const faqs = [
  {
    question: "Is this an official Zomato product?",
    answer:
      "No. Analytica Lab is an independent educational and portfolio project using a Zomato-themed demonstration dataset.",
  },
  {
    question: "Is the business data live?",
    answer:
      "No. The historical business dataset covers January 2024 through June 2026. Metrics are calculated dynamically, but the underlying snapshot is fixed.",
  },
  {
    question: "Are the AI responses hardcoded?",
    answer:
      "No. The workspace executes analytical tools and generates AI interpretations dynamically. Tutorial examples and interface descriptions are predefined.",
  },
  {
    question: "Can I use forecasts for real business decisions?",
    answer:
      "Forecasts are experimental estimates based on historical demonstration data. They do not represent actual future Zomato performance.",
  },
  {
    question: "Are the customer reviews authentic?",
    answer:
      "The review corpus contains heavily repeated and templated text. Its authenticity as independent customer feedback has not been established.",
  },
  {
    question: "What external data is available?",
    answer:
      "Current and historical weather can be retrieved from Open-Meteo when available. External weather is kept separate from historical business records.",
  },
  {
    question: "How reliable are the AI findings?",
    answer:
      "The system uses structured evidence, SQL validation and citation checks. AI interpretations can still contain errors, so inspect the underlying evidence.",
  },
];

function workspaceLink(section: string) {
  return `/workspace?section=${encodeURIComponent(section)}`;
}

function Brand() {
  return (
    <Link href="/" className="alp-brand">
      <span className="alp-logo">
        <ChartNoAxesCombined size={22} />
      </span>

      <span>
        analytica<span className="alp-accent">lab.</span>
      </span>
    </Link>
  );
}

function ProductPreview() {
  return (
    <div className="alp-preview">
      <div className="alp-preview-header">
        <div className="alp-window-dots">
          <i />
          <i />
          <i />
        </div>

        <span>Analytica Lab / Workspace</span>

        <span className="alp-preview-tag">
          Product preview
        </span>
      </div>

      <div className="alp-preview-body">
        <aside className="alp-preview-sidebar">
          <ChartNoAxesCombined size={24} />

          {modules.map(({ icon: Icon, title }, index) => (
            <div
              key={title}
              title={title}
              className={
                index === 0
                  ? "alp-preview-nav active"
                  : "alp-preview-nav"
              }
            >
              <Icon size={17} />
            </div>
          ))}
        </aside>

        <div className="alp-preview-content">
          <div className="alp-preview-title">
            <div>
              <small>BUSINESS INTELLIGENCE</small>
              <h3>Performance overview</h3>
            </div>

            <span className="alp-preview-status">
              <Database size={12} />
              Snapshot
            </span>
          </div>

          <div className="alp-preview-metrics">
            {[
              ["10M", "Historical orders"],
              ["552", "Cities"],
              ["300K", "Review records"],
            ].map(([value, label]) => (
              <div key={label}>
                <small>{label}</small>
                <strong>{value}</strong>
              </div>
            ))}
          </div>

          <div className="alp-preview-chart">
            <div className="alp-chart-heading">
              <div>
                <strong>Revenue performance</strong>
                <small>Illustrative visualization</small>
              </div>

              <Activity size={17} />
            </div>

            <svg
              viewBox="0 0 500 180"
              role="img"
              aria-label="Illustrative revenue trend, not actual business data"
            >
              <defs>
                <linearGradient
                  id="alp-chart-fill"
                  x1="0"
                  y1="0"
                  x2="0"
                  y2="1"
                >
                  <stop
                    offset="0%"
                    stopColor="#635bff"
                    stopOpacity=".23"
                  />
                  <stop
                    offset="100%"
                    stopColor="#635bff"
                    stopOpacity=".01"
                  />
                </linearGradient>
              </defs>

              {[25, 65, 105, 145].map(y => (
                <line
                  key={y}
                  x1="0"
                  x2="500"
                  y1={y}
                  y2={y}
                  stroke="#e8edf5"
                  strokeDasharray="4 4"
                />
              ))}

              <path
                d="M0 150 L35 130 L70 140 L105 98 L140 112 L175 80 L210 96 L245 55 L280 73 L315 42 L350 60 L385 25 L420 45 L460 18 L500 29 L500 180 L0 180 Z"
                fill="url(#alp-chart-fill)"
              />

              <path
                d="M0 150 L35 130 L70 140 L105 98 L140 112 L175 80 L210 96 L245 55 L280 73 L315 42 L350 60 L385 25 L420 45 L460 18 L500 29"
                stroke="#635bff"
                strokeWidth="3"
                strokeLinejoin="round"
                fill="none"
              />
            </svg>
          </div>

          <div className="alp-preview-ai">
            <span className="alp-ai-icon">
              <Sparkles size={20} />
            </span>

            <div>
              <strong>Ask your AI Analyst</strong>
              <small>
                Turn business questions into analytical workflows.
              </small>
            </div>

            <ArrowRight size={18} />
          </div>
        </div>
      </div>
    </div>
  );
}

export default function LandingPage() {
  const [mobileMenu, setMobileMenu] = useState(false);

  return (
    <div className="alp-site">

      <header className="alp-header">
        <div className="alp-container alp-header-inner">

          <Brand />

          <nav
            className={`alp-nav ${mobileMenu ? "open" : ""}`}
            aria-label="Main navigation"
          >
            {[
              ["Platform", "#capabilities"],
              ["How it works", "#guide"],
              ["Architecture", "#architecture"],
              ["Dataset", "#dataset"],
            ].map(([label, href]) => (
              <a
                key={href}
                href={href}
                onClick={() => setMobileMenu(false)}
              >
                {label}
              </a>
            ))}
          </nav>

          <div className="alp-header-actions">
            <a
              className="alp-github"
              href={GITHUB}
              target="_blank"
              rel="noreferrer"
              aria-label="GitHub repository"
            >
              <GitFork size={20} />
            </a>

            <Link
              href="/workspace"
              className="alp-button primary"
            >
              Launch workspace
              <ArrowUpRight size={15} />
            </Link>

            <button
              type="button"
              className="alp-menu"
              aria-label="Toggle navigation"
              aria-expanded={mobileMenu}
              onClick={() => setMobileMenu(v => !v)}
            >
              {mobileMenu ? <X /> : <Menu />}
            </button>
          </div>

        </div>
      </header>

      <main>

        <section className="alp-hero">
          <div className="alp-hero-glow" />

          <div className="alp-container alp-hero-grid">
            <div className="alp-hero-copy">

              <div className="alp-eyebrow">
                <Sparkles size={14} />
                THE INTELLIGENCE SANDBOX
              </div>

              <h1>
                Complex data.
                <br />
                Clearer decisions.
                <br />
                <span>Intelligent exploration.</span>
              </h1>

              <p>
                An interactive business intelligence environment
                combining autonomous AI, predictive analytics
                and evidence-driven decision making.
              </p>

              <div className="alp-hero-actions">
                <Link
                  href="/workspace"
                  className="alp-button primary large"
                >
                  Explore the workspace
                  <ArrowRight size={18} />
                </Link>

                <Link
                  href="/workspace?tour=1"
                  className="alp-button secondary large"
                >
                  <Play size={16} />
                  Take a guided tour
                </Link>
              </div>

              <div className="alp-trust">
                <ShieldCheck size={16} />
                Historical demonstration data.
                Not a live Zomato feed.
              </div>
            </div>

            <ProductPreview />
          </div>
        </section>

        <section className="alp-stats-section">
          <div className="alp-container alp-stats">
            {[
              ["10M", "Historical orders"],
              ["300K", "Review records"],
              ["552", "Cities"],
              ["14", "Intelligence tools"],
            ].map(([value, label]) => (
              <div key={label}>
                <strong>{value}</strong>
                <span>{label}</span>
              </div>
            ))}
          </div>

          <p className="alp-stats-note">
            Reference figures from the V2 project snapshot.
          </p>
        </section>

        <section
          className="alp-section"
          id="capabilities"
        >
          <div className="alp-container">

            <div className="alp-section-heading">
              <span className="alp-eyebrow">
                THE PLATFORM
              </span>

              <h2>
                One workspace.
                <br />
                Multiple ways to explore.
              </h2>

              <p>
                From understanding historical performance
                to investigating anomalies and forecasting
                future estimates.
              </p>
            </div>

            <div className="alp-module-grid">
              {modules.map((item, index) => {
                const Icon = item.icon;

                return (
                  <article
                    className="alp-module-card"
                    key={item.title}
                  >
                    <div className="alp-card-top">
                      <span className="alp-card-icon">
                        <Icon size={24} />
                      </span>

                      <span>
                        0{index + 1}
                      </span>
                    </div>

                    <small>{item.category}</small>
                    <h3>{item.title}</h3>
                    <p>{item.description}</p>

                    <div className="alp-example">
                      <span>TRY EXPLORING</span>
                      <p>{item.example}</p>
                    </div>

                    <Link
                      href={workspaceLink(item.section)}
                      className="alp-text-link"
                    >
                      Explore module
                      <ArrowUpRight size={15} />
                    </Link>
                  </article>
                );
              })}
            </div>

          </div>
        </section>

        <section
          className="alp-section alp-guide"
          id="guide"
        >
          <div className="alp-container">

            <div className="alp-section-heading">
              <span className="alp-eyebrow">
                GETTING STARTED
              </span>

              <h2>
                Your first analysis starts here.
              </h2>

              <p>
                No SQL knowledge required.
                Explore the workspace in a few simple steps.
              </p>
            </div>

            <div className="alp-guide-grid">
              {[
                {
                  icon: Database,
                  title: "Understand the data",
                  text: "Explore historical metrics, coverage and available data sources.",
                },
                {
                  icon: Sparkles,
                  title: "Ask a question",
                  text: "Use natural language or select a dedicated analytical tool.",
                },
                {
                  icon: ShieldCheck,
                  title: "Inspect the evidence",
                  text: "Review the underlying data, calculations and limitations.",
                },
              ].map(({ icon: Icon, title, text }, i) => (
                <article key={title}>
                  <span className="alp-guide-number">
                    STEP 0{i + 1}
                  </span>

                  <Icon size={30} />
                  <h3>{title}</h3>
                  <p>{text}</p>
                </article>
              ))}
            </div>

            <div className="alp-guide-action">
              <Link
                href="/workspace?tour=1"
                className="alp-button primary large"
              >
                <Play size={17} />
                Start interactive tutorial
                <ArrowRight size={17} />
              </Link>
            </div>

          </div>
        </section>

        <section
          className="alp-section"
          id="dataset"
        >
          <div className="alp-container">

            <div className="alp-section-heading">
              <span className="alp-eyebrow">
                DATA TRANSPARENCY
              </span>

              <h2>Know your data. Know its limits.</h2>
            </div>

            <div className="alp-dataset-grid">

              <article className="alp-data-card">
                <Database size={28} />

                <h3>Historical food-delivery dataset</h3>

                {[
                  ["Domain", "Food delivery"],
                  ["Coverage", "Jan 2024 - Jun 2026"],
                  ["Analytical storage", "DuckDB"],
                  ["Business data", "Fixed historical snapshot"],
                  ["Query execution", "Dynamic computation"],
                  ["Live Zomato integration", "Not connected"],
                  ["Review authenticity", "Not verified"],
                ].map(([label, value]) => (
                  <div
                    className="alp-data-row"
                    key={label}
                  >
                    <span>{label}</span>
                    <strong>{value}</strong>
                  </div>
                ))}
              </article>

              <div className="alp-data-notes">
                {[
                  {
                    icon: Activity,
                    title: "Dynamic does not mean live",
                    text: "Business metrics are computed dynamically from a fixed historical dataset.",
                  },
                  {
                    icon: Globe,
                    title: "Connected external intelligence",
                    text: "Weather and demonstration feeds are identified separately from historical business data.",
                  },
                  {
                    icon: ShieldCheck,
                    title: "Evidence before conclusions",
                    text: "AI interpretations and statistical estimates require careful validation.",
                  },
                ].map(({ icon: Icon, title, text }) => (
                  <article key={title}>
                    <Icon size={24} />
                    <h3>{title}</h3>
                    <p>{text}</p>
                  </article>
                ))}
              </div>

            </div>
          </div>
        </section>

        <section
          className="alp-section alp-architecture"
          id="architecture"
        >
          <div className="alp-container">

            <div className="alp-section-heading">
              <span className="alp-eyebrow">
                UNDER THE HOOD
              </span>

              <h2>Engineered for intelligence.</h2>

              <p>
                Connecting data engineering, deterministic
                analytics and autonomous AI.
              </p>
            </div>

            <div className="alp-architecture-grid">
              {architecture.map((item, index) => {
                const Icon = item.icon;

                return (
                  <article key={item.title}>
                    <small>LAYER 0{index + 1}</small>
                    <Icon size={28} />
                    <h3>{item.title}</h3>
                    <p>{item.description}</p>

                    <div className="alp-tech-tags">
                      {item.tools.map(tool => (
                        <span key={tool}>{tool}</span>
                      ))}
                    </div>
                  </article>
                );
              })}
            </div>

            <div className="alp-engineering-note">
              <Workflow size={28} />

              <div>
                <h3>
                  From a data pipeline to an intelligence system.
                </h3>

                <p>
                  Built on a tutorial-based engineering foundation
                  and extended through custom application engineering,
                  autonomous agents, forecasting, caching,
                  conversational memory and evidence inspection.
                </p>
              </div>
            </div>

          </div>
        </section>

        <section className="alp-section" id="faq">
          <div className="alp-container alp-faq-grid">

            <div className="alp-section-heading">
              <span className="alp-eyebrow">
                BEFORE YOU EXPLORE
              </span>

              <h2>Frequently asked questions.</h2>
            </div>

            <div className="alp-faq-list">
              {faqs.map(item => (
                <details key={item.question}>
                  <summary>
                    {item.question}
                    <ChevronDown size={17} />
                  </summary>

                  <p>{item.answer}</p>
                </details>
              ))}
            </div>

          </div>
        </section>

        <section className="alp-final">
          <div className="alp-container">
            <Sparkles size={32} />

            <h2>Curiosity is the beginning of intelligence.</h2>

            <p>
              Ask a question. Challenge an assumption.
              Explore the evidence.
            </p>

            <Link
              href="/workspace"
              className="alp-button white large"
            >
              Enter Analytica Lab
              <ArrowRight size={18} />
            </Link>
          </div>
        </section>

      </main>

      <footer className="alp-footer">
        <div className="alp-container">

          <div className="alp-footer-grid">
            <div>
              <Brand />
              <p>
                An independent AI and data engineering project
                built for analytical exploration.
              </p>
            </div>

            <div>
              <strong>Explore</strong>
              <Link href="/workspace">Workspace</Link>
              <Link href="/workspace?tour=1">Guided tutorial</Link>
              <a href="#capabilities">Capabilities</a>
            </div>

            <div>
              <strong>Understand</strong>
              <a href="#dataset">Dataset</a>
              <a href="#architecture">Architecture</a>
              <a href="#faq">FAQs</a>
            </div>

            <div>
              <strong>Project</strong>

              <a
                href={GITHUB}
                target="_blank"
                rel="noreferrer"
              >
                GitHub repository
              </a>

              <a
                href={TUTORIAL}
                target="_blank"
                rel="noreferrer"
              >
                Original tutorial
              </a>

            </div>
          </div>

          <div className="alp-attribution">
            <BookOpen size={18} />

            <p>
              The initial data engineering foundation was
              inspired by Darshil Parmar&apos;s end-to-end
              data engineering tutorial.
            </p>
          </div>

          <div className="alp-footer-bottom">
            <span>Analytica Lab | Built by Vishnu Yadav</span>
            <span>Educational project | Not affiliated with Zomato</span>
          </div>

        </div>
      </footer>

    </div>
  );
}
