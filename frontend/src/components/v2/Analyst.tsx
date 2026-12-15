
"use client";

import {
  useEffect,
  useRef,
  useState,
} from "react";

import {
  Database,
  Sparkles,
  Activity,
  ChartNoAxesCombined,
  Search,
  TrendingUp,
  MessageSquare,
  ArrowUpRight,
  PanelRightOpen,
  Plus,
  AlertCircle,
  Layers,
  Code2,
  Download,
  ShieldCheck,
  Copy,
  LoaderCircle,
  ArrowUp,
  CloudSun,
} from "lucide-react";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import IntelligenceLoader from "./ui/IntelligenceLoader";

import { v2Api } from "@/lib/v2-api";

import type {
  Evidence,
  V2ChatResponse,
} from "@/lib/v2-types";

import EvidenceRenderer from "./intelligence/EvidenceRenderer";

import EvidenceInspector, {
  collectEvidence,
  type InspectorTab,
} from "./intelligence/EvidenceInspector";


/* ==========================================
   TYPES
   ========================================== */

type Message = {
  role: "user" | "assistant";
  text: string;
  response?: V2ChatResponse;
  error?: boolean;
};


/* ==========================================
   SUGGESTED QUESTIONS
   ========================================== */

const suggestions = [
  {
    icon: Database,
    category: "Revenue intelligence",
    question:
      "Which cities generate the most revenue?",
    description:
      "Explore geographic revenue performance.",
  },
  {
    icon: TrendingUp,
    category: "Predictive analytics",
    question:
      "Forecast Bangalore revenue for the next 14 dataset days",
    description:
      "Explore future estimates and model accuracy.",
  },
  {
    icon: Search,
    category: "Business investigation",
    question:
      "Analyse the cancellation rates of Bangalore and write the preventive steps",
    description:
      "Investigate performance and operational risks.",
  },
  {
    icon: Activity,
    category: "Business health",
    question:
      "Scan business health for Bangalore",
    description:
      "Identify unusual historical observations.",
  },
  {
    icon: MessageSquare,
    category: "Customer intelligence",
    question:
      "What are the customer complaints in Mumbai?",
    description:
      "Explore retrieved customer feedback.",
  },
  {
    icon: ChartNoAxesCombined,
    category: "Business metrics",
    question:
      "What is the total revenue?",
    description:
      "Query the historical analytical warehouse.",
  },
  {
    icon: CloudSun,
    category: "Weather intelligence",
    question:
      "Show me the current weather and three-day forecast for Bangalore.",
    description:
      "Explore current conditions and weather forecasts.",
  },
  {
    icon: CloudSun,
    category: "Weather exposure",
    question:
      "Evaluate rain-related operational exposure across our top five revenue cities.",
    description:
      "Combine live weather with historical business metrics.",
  },
];


/* ==========================================
   STRUCTURED EVIDENCE
   ========================================== */

const visualizationRequest =
  /^(?:please\s+)?(?:plot|draw|show|visualize|visualise|generate|create)\s+(?:me\s+)?(?:the\s+|a\s+)?(?:graph|chart|visualization)(?:\s+(?:for|of)\s+(?:this|that|the previous|the last)\s+(?:forecast|result|analysis))?[.!?]?$/i;


function isRecord(
  value: unknown
): value is Record<string, unknown> {
  return (
    value !== null &&
    typeof value === "object" &&
    !Array.isArray(value)
  );
}


function chartableEvidence(
  evidence: Evidence[]
) {
  return evidence.filter(item =>
    (
      item.status === "success" ||
      item.status === "partial"
    ) &&
    (
      (
        item.tool === "forecast_metric" &&
        Array.isArray(item.forecast) &&
        item.forecast.length > 0
      ) ||
      (
        item.tool === "execute_sql" &&
        Array.isArray(item.rows) &&
        item.rows.length > 1
      ) ||
      (
        item.tool === "investigate_business" &&
        Array.isArray(item.evidence) &&
        item.evidence.length > 0
      ) ||
      (
        item.tool === "get_weather" &&
        isRecord(item.current) &&
        Object.keys(item.current).length > 0
      ) ||
      (
        item.tool === "get_historical_weather" &&
        Array.isArray(item.historical_weather) &&
        item.historical_weather.length > 0
      ) ||
      (
        item.tool === "business_weather" &&
        Array.isArray(item.results) &&
        item.results.length > 0
      )
    )
  );
}


/* ==========================================
   FILE EXPORT UTILITIES
   ========================================== */

function downloadFile(
  content: string,
  filename: string,
  type: string
) {
  const blob = new Blob(
    [content],
    { type }
  );

  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");

  link.href = url;
  link.download = filename;

  document.body.appendChild(link);
  link.click();
  link.remove();

  setTimeout(
    () => URL.revokeObjectURL(url),
    1000
  );
}


function csvCell(value: unknown) {
  let text =
    value == null
      ? ""
      : typeof value === "object"
      ? JSON.stringify(value)
      : String(value);

  // Prevent spreadsheet formula injection.
  if (
    typeof value === "string" &&
    /^[\s]*[=+\-@\t\r]/.test(text)
  ) {
    text = "'" + text;
  }

  return `"${text.replaceAll('"', '""')}"`;
}


function getExportRows(
  data: Record<string, unknown>
): Record<string, unknown>[] {
  const candidates = [
    data.forecast,
    data.rows,
    data.historical_weather,
    data.results,
  ];

  for (const candidate of candidates) {
    if (
      Array.isArray(candidate) &&
      candidate.length > 0
    ) {
      const rows = candidate.filter(isRecord);

      if (rows.length > 0) {
        return rows;
      }
    }
  }

  // Open-Meteo forecast uses column-oriented arrays.
  if (isRecord(data.forecast)) {
    const forecast = data.forecast;

    if (Array.isArray(forecast.time)) {
      return forecast.time.map(
        (date, index) => {
          const row: Record<string, unknown> = {
            date,
          };

          for (
            const [key, value]
            of Object.entries(forecast)
          ) {
            if (
              key !== "time" &&
              Array.isArray(value)
            ) {
              row[key] = value[index] ?? null;
            }
          }

          return row;
        }
      );
    }
  }

  return [];
}


function exportResults(
  response: V2ChatResponse
) {
  const entries = collectEvidence(
    response.evidence ?? []
  );

  for (const entry of entries) {
    const rows = getExportRows(
      entry.data
    );

    if (!rows.length) continue;

    const keys = [
      ...new Set(
        rows.flatMap(
          row => Object.keys(row)
        )
      ),
    ];

    const csv = [
      keys.map(csvCell).join(","),
      ...rows.map(row =>
        keys
          .map(key => csvCell(row[key]))
          .join(",")
      ),
    ].join("\n");

    downloadFile(
      csv,
      `analytica-${entry.id}.csv`,
      "text/csv;charset=utf-8"
    );

    return;
  }

  downloadFile(
    response.answer ?? "",
    "analytica-analysis.md",
    "text/markdown;charset=utf-8"
  );
}


/* ==========================================
   CITATION UTILITIES
   ========================================== */

function addCitationLinks(
  text: string,
  evidence: Evidence[]
) {
  const ids = new Set(
    collectEvidence(evidence)
      .map(item => item.id)
  );

  return text.replace(
    /\[(T\d+(?:_[IR]\d+)*)\](?!\()/g,
    (match, id: string) =>
      ids.has(id)
        ? `[${id}](#evidence-${id})`
        : match
  );
}


/* ==========================================
   MARKDOWN RENDERER
   ========================================== */

function ResponseMarkdown({
  text,
  evidence,
  onCitation,
}: {
  text: string;
  evidence: Evidence[];
  onCitation: (id: string) => void;
}) {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        a: ({ href, children }) => {
          if (
            href?.startsWith("#evidence-")
          ) {
            const id = href.slice(
              "#evidence-".length
            );

            return (
              <button
                type="button"
                className="studio-citation"
                onClick={() => onCitation(id)}
                title={`Inspect source ${id}`}
              >
                {children}
              </button>
            );
          }

          return (
            <a
              href={href}
              target="_blank"
              rel="noreferrer noopener"
            >
              {children}
            </a>
          );
        },

        table: ({ children }) => (
          <div className="studio-markdown-table">
            <table>{children}</table>
          </div>
        ),
      }}
    >
      {addCitationLinks(text, evidence)}
    </ReactMarkdown>
  );
}


/* ==========================================
   MAIN ANALYST COMPONENT
   ========================================== */

export default function Analyst() {

  /* Conversation state */

  const [messages, setMessages] =
    useState<Message[]>([]);

  const [question, setQuestion] =
    useState("");

  const [sessionId, setSessionId] =
    useState<string>();

  const [busy, setBusy] =
    useState(false);


  /* Evidence inspector state */

  const [inspectorOpen, setInspectorOpen] =
    useState(false);

  const [inspectorTab, setInspectorTab] =
    useState<InspectorTab>("evidence");

  const [activeMessage, setActiveMessage] =
    useState<number | null>(null);

  const [selectedSource, setSelectedSource] =
    useState<string>();


  /* Presentation state */

  const [expandedAnswers, setExpandedAnswers] =
    useState<number[]>([]);

  const [copiedMessage, setCopiedMessage] =
    useState<number | null>(null);


  /* References */

  const scrollRef =
    useRef<HTMLDivElement>(null);

  const inFlight =
    useRef(false);

  const inputRef =
    useRef<HTMLTextAreaElement>(null);


  const activeResponse =
    activeMessage !== null
      ? messages[activeMessage]?.response
      : undefined;


  /* Automatically scroll to latest message */

  useEffect(() => {
    const panel = scrollRef.current;

    if (panel) {
      panel.scrollTo({
        top: panel.scrollHeight,
        behavior: "smooth",
      });
    }
  }, [messages, busy]);


  /* ========================================
     EVIDENCE INSPECTOR CONTROLS
     ======================================== */

  function inspect(
    index: number,
    tab: InspectorTab = "evidence",
    source?: string
  ) {
    setActiveMessage(index);
    setInspectorTab(tab);
    setSelectedSource(source);
    setInspectorOpen(true);
  }


  /* ========================================
     NEW CONVERSATION
     ======================================== */

  function newChat() {
    if (inFlight.current) return;

    setMessages([]);
    setQuestion("");
    setSessionId(undefined);

    setActiveMessage(null);
    setSelectedSource(undefined);
    setExpandedAnswers([]);
    setCopiedMessage(null);

    setInspectorTab("evidence");
    setInspectorOpen(false);

    inputRef.current?.focus();
  }


  /* ========================================
     COPY RESPONSE
     ======================================== */

  async function copyAnswer(
    index: number,
    text: string
  ) {
    try {
      await navigator.clipboard.writeText(
        text
      );

      setCopiedMessage(index);
    } catch {
      setCopiedMessage(null);
    }
  }


  /* ========================================
     SEND QUESTION
     ======================================== */

  async function send(text: string) {
    const q = text.trim();

    if (
      !q ||
      q.length > 2000 ||
      inFlight.current
    ) {
      return;
    }


    /* --------------------------------------
       LOCAL VISUALIZATION FOLLOW-UP

       Reuse previous structured evidence.
       No additional backend or LLM request.
       -------------------------------------- */

    if (visualizationRequest.test(q)) {
      const previous = [...messages]
        .reverse()
        .find(message =>
          message.role === "assistant" &&
          chartableEvidence(
            message.response?.evidence ?? []
          ).length > 0
        );

      if (previous?.response) {
        const evidence = chartableEvidence(
          previous.response.evidence ?? []
        );

        const response: V2ChatResponse = {
          status: "success",

          question: q,

          answer:
            "Here is the visualization of the previous " +
            "analytical result. Existing evidence has " +
            "been reused without recomputation.",

          execution_mode:
            "Local visualization",

          evidence,

          tool_calls: 0,

          total_seconds: 0,

          llm_usage: {
            llm_requests: 0,
            total_tokens: 0,
          },

          limitations: [
            "Reuses existing conversation evidence.",
            "No new analytical query was executed.",
            "Weather observations and forecasts may no longer be current.",
          ],
        };

        setMessages(current => [
          ...current,

          {
            role: "user",
            text: q,
          },

          {
            role: "assistant",
            text: response.answer,
            response,
          },
        ]);

        setActiveMessage(
          messages.length + 1
        );

        setSelectedSource(undefined);
        setInspectorTab("evidence");
        setQuestion("");

        return;
      }
    }


    /* --------------------------------------
       BACKEND INTELLIGENCE REQUEST
       -------------------------------------- */

    inFlight.current = true;

    setBusy(true);
    setQuestion("");

    const assistantIndex =
      messages.length + 1;

    setMessages(current => [
      ...current,
      {
        role: "user",
        text: q,
      },
    ]);

    try {
      const response =
        await v2Api.chat(
          q,
          sessionId
        );

      if (response.session_id) {
        setSessionId(
          response.session_id
        );
      }

      setMessages(current => [
        ...current,

        {
          role: "assistant",

          text:
            response.answer ??
            response.reason ??
            "No analytical response was returned.",

          response,

          error:
            response.status === "error",
        },
      ]);

      setActiveMessage(assistantIndex);
      setSelectedSource(undefined);
      setInspectorTab("evidence");

    } catch (error) {

      setMessages(current => [
        ...current,

        {
          role: "assistant",

          text:
            error instanceof Error
              ? error.message
              : "Unable to complete the analysis.",

          error: true,
        },
      ]);

      setActiveMessage(assistantIndex);
      setSelectedSource(undefined);

    } finally {

      inFlight.current = false;
      setBusy(false);

    }
  }


  /* ========================================
     EXPAND / COLLAPSE AI EXPLANATION
     ======================================== */

  function toggleAnswer(index: number) {
    setExpandedAnswers(current =>
      current.includes(index)
        ? current.filter(
            item => item !== index
          )
        : [...current, index]
    );
  }


  /* ========================================
     COMPONENT RENDERING
     ======================================== */

  return (
    <div className="studio-root">

      {/* ==================================
          STUDIO HEADER
          ================================== */}

      <header className="studio-header">

        <div className="studio-brand">

          <div className="studio-brand-icon">
            <Sparkles size={22} />
          </div>

          <div>
            <h1>AI Research Studio</h1>

            <p>
              Autonomous analytical intelligence
            </p>
          </div>

        </div>

        <div className="studio-header-actions">

          <button
            type="button"
            className="studio-secondary-button"
            onClick={() =>
              setInspectorOpen(value => !value)
            }
            aria-expanded={inspectorOpen}
            title="Toggle evidence inspector"
          >
            <PanelRightOpen size={16} />

            <span>Inspector</span>
          </button>

          <button
            type="button"
            className="studio-primary-button"
            disabled={busy}
            onClick={newChat}
          >
            <Plus size={17} />

            New conversation
          </button>

        </div>

      </header>


      {/* ==================================
          STUDIO BODY
          ================================== */}

      <div
        className={`studio-body ${
          inspectorOpen
            ? "with-inspector"
            : ""
        }`}
      >

        <section className="studio-conversation">

          <div
            className="studio-scroll"
            ref={scrollRef}
          >

            <div className="studio-message-container">


              {/* ==========================
                  WELCOME SCREEN
                  ========================== */}

              {messages.length === 0 && (
                <div className="studio-welcome">

                  <div className="studio-welcome-icon">
                    <Sparkles size={30} />
                  </div>

                  <span className="studio-eyebrow">
                    YOUR INTELLIGENCE WORKSPACE
                  </span>

                  <h2>
                    What would you like to investigate?
                  </h2>

                  <p>
                    Explore historical business performance,
                    customer feedback, statistical forecasts,
                    weather intelligence and evidence-backed
                    investigations.
                  </p>

                  <div className="studio-suggestions">

                    {suggestions.map(item => (
                      <button
                        type="button"
                        key={item.category}
                        disabled={busy}
                        onClick={() =>
                          void send(item.question)
                        }
                      >

                        <div className="studio-suggestion-top">

                          <span>
                            <item.icon size={18} />
                          </span>

                          <ArrowUpRight size={15} />

                        </div>

                        <strong>
                          {item.category}
                        </strong>

                        <p>
                          {item.description}
                        </p>

                      </button>
                    ))}

                  </div>

                  <div className="studio-dataset-note">
                    <Database size={15} />

                    Historical food-delivery dataset.
                    Weather is retrieved on demand.
                    Not a live business operations feed.
                  </div>

                </div>
              )}


              {/* ==========================
                  CONVERSATION MESSAGES
                  ========================== */}

              {messages.map((message, index) => {

                /* User message */

                if (message.role === "user") {
                  return (
                    <div
                      className="studio-user-message"
                      key={index}
                    >
                      <div>
                        {message.text}
                      </div>
                    </div>
                  );
                }


                /* Assistant message */

                const response =
                  message.response;

                const evidence =
                  response?.evidence ?? [];

                const hasCharts =
                  chartableEvidence(
                    evidence
                  ).length > 0;

                const expanded =
                  expandedAnswers.includes(
                    index
                  );

                return (
                  <article
                    className="studio-assistant-message"
                    key={index}
                  >

                    <div className="studio-avatar">
                      <Sparkles size={18} />
                    </div>

                    <div className="studio-answer">


                      {/* Answer header */}

                      <div className="studio-answer-header">

                        <strong>
                          Analytica Intelligence
                        </strong>

                        <span>
                          {response?.execution_mode ===
                          "Local visualization"
                            ? "Existing evidence visualization"
                            : "Evidence-driven analysis"}
                        </span>

                      </div>


                      {/* Error state */}

                      {message.error && (
                        <div className="studio-warning">

                          <AlertCircle size={16} />

                          Analysis could not be completed.

                        </div>
                      )}


                      {/* Partial result warning */}

                      {response?.status === "partial" && (
                        <div className="studio-warning">

                          <AlertCircle size={16} />

                          Partial analysis. Some findings
                          may be unavailable or unverified.

                        </div>
                      )}


                      {/* Unverified result warning */}

                      {response?.status === "unverified" && (
                        <div className="studio-warning">

                          <AlertCircle size={16} />

                          This response does not have
                          fully verified supporting evidence.

                        </div>
                      )}


                      {/* ====================
                          STRUCTURED RESULTS

                          SQL charts
                          Forecast charts
                          Investigations
                          Weather cards
                          Historical weather
                          Business weather
                          ==================== */}

                      {evidence.length > 0 && (
                        <EvidenceRenderer
                          evidence={evidence}
                        />
                      )}


                      {/* ====================
                          AI EXPLANATION
                          ==================== */}

                      {hasCharts ? (

                        <div className="studio-analysis-details">

                          <button
                            type="button"
                            className="studio-explanation-toggle"
                            aria-expanded={expanded}
                            onClick={() =>
                              toggleAnswer(index)
                            }
                          >

                            <MessageSquare size={15} />

                            {expanded
                              ? "Hide full analysis"
                              : "Read full AI analysis"}

                          </button>

                          {expanded && (
                            <div className="studio-markdown">

                              <ResponseMarkdown
                                text={message.text}
                                evidence={evidence}
                                onCitation={id =>
                                  inspect(
                                    index,
                                    "evidence",
                                    id
                                  )
                                }
                              />

                            </div>
                          )}

                        </div>

                      ) : (

                        <div className="studio-markdown">

                          <ResponseMarkdown
                            text={message.text}
                            evidence={evidence}
                            onCitation={id =>
                              inspect(
                                index,
                                "evidence",
                                id
                              )
                            }
                          />

                        </div>

                      )}


                      {/* ====================
                          RESPONSE ACTIONS
                          ==================== */}

                      <div className="studio-response-actions">

                        {response && (
                          <>

                            <button
                              type="button"
                              onClick={() =>
                                inspect(
                                  index,
                                  "evidence"
                                )
                              }
                            >
                              <Layers size={14} />

                              View evidence
                            </button>


                            {/* SQL inspector */}

                            {collectEvidence(evidence)
                              .some(item => item.data.sql) && (

                              <button
                                type="button"
                                onClick={() => {

                                  const sqlSource =
                                    collectEvidence(evidence)
                                      .find(
                                        item => item.data.sql
                                      );

                                  inspect(
                                    index,
                                    "evidence",
                                    sqlSource?.id
                                  );

                                }}
                              >

                                <Code2 size={14} />

                                Inspect SQL

                              </button>
                            )}


                            {/* Export results */}

                            <button
                              type="button"
                              onClick={() =>
                                exportResults(response)
                              }
                            >

                              <Download size={14} />

                              Export results

                            </button>


                            {/* Validation */}

                            <button
                              type="button"
                              onClick={() =>
                                inspect(
                                  index,
                                  "validation"
                                )
                              }
                            >

                              <ShieldCheck size={14} />

                              Validation

                            </button>

                          </>
                        )}


                        {/* Copy response */}

                        <button
                          type="button"
                          onClick={() =>
                            void copyAnswer(
                              index,
                              message.text
                            )
                          }
                        >

                          <Copy size={14} />

                          {copiedMessage === index
                            ? "Copied"
                            : "Copy answer"}

                        </button>

                      </div>


                      {/* ====================
                          EXECUTION METADATA
                          ==================== */}

                      {response && (

                        <div className="studio-response-meta">

                          <span
                            className={`studio-status ${
                              response.status
                            }`}
                          >
                            {response.status}
                          </span>

                          <button
                            type="button"
                            onClick={() =>
                              inspect(
                                index,
                                "execution"
                              )
                            }
                          >
                            {response.tool_calls ?? 0}
                            {" tools"}
                          </button>

                          {response.total_seconds != null && (
                            <span>
                              {response.total_seconds
                                .toFixed(2)}s
                            </span>
                          )}

                          {response.llm_usage?.llm_requests
                            != null && (
                            <span>
                              {response.llm_usage.llm_requests}
                              {" LLM requests"}
                            </span>
                          )}

                        </div>

                      )}

                    </div>

                  </article>
                );
              })}


              {/* ==========================
                  LOADING STATE
                  ========================== */}

              {busy && (
  <IntelligenceLoader
    message="Analysing your question"
    showElapsed={true}
  />
)}


            </div>

          </div>


          {/* ==============================
              MESSAGE COMPOSER
              ============================== */}

          <footer className="studio-composer-area">

            <form
              className="studio-composer"
              onSubmit={event => {
                event.preventDefault();
                void send(question);
              }}
            >

              <textarea
                ref={inputRef}
                value={question}
                maxLength={2000}
                rows={1}
                aria-label="Ask an analytical question"

                placeholder={
                  messages.length
                    ? "Ask a follow-up question..."
                    : "Ask anything about the dataset..."
                }

                onChange={event =>
                  setQuestion(
                    event.target.value
                  )
                }

                onKeyDown={event => {
                  if (
                    event.key === "Enter" &&
                    !event.shiftKey &&
                    !event.nativeEvent.isComposing
                  ) {
                    event.preventDefault();
                    void send(question);
                  }
                }}
              />


              <div className="studio-composer-toolbar">

                <span>

                  <Database size={13} />

                  Historical warehouse

                </span>

                <div>

                  <small>
                    {question.length}/2000
                  </small>

                  <button
                    type="submit"
                    aria-label="Send question"
                    disabled={
                      busy ||
                      !question.trim()
                    }
                  >

                    {busy ? (
                      <LoaderCircle
                        size={18}
                        className="studio-spin"
                      />
                    ) : (
                      <ArrowUp size={19} />
                    )}

                  </button>

                </div>

              </div>

            </form>

            <p className="studio-composer-note">
              Historical business data. Weather retrieved
              on demand. AI findings require verification.
            </p>

          </footer>

        </section>


        {/* ==================================
            RIGHT EVIDENCE INSPECTOR

            Closed by default.
            Opened through citations, evidence
            actions or the header toggle.
            ================================== */}

        {inspectorOpen && (
          <EvidenceInspector
            response={activeResponse}
            tab={inspectorTab}
            onTab={setInspectorTab}
            selectedSource={selectedSource}
            onSource={setSelectedSource}
            onClose={() =>
              setInspectorOpen(false)
            }
          />
        )}

      </div>

    </div>
  );
}
