
"use client";

import {
  CheckCircle2,
  AlertCircle,
  Circle,
  Clock,
  Cpu,
} from "lucide-react";

import type { V2ChatResponse } from "@/lib/v2-types";

export default function ExecutionTimeline({
  response,
}: {
  response?: V2ChatResponse;
}) {
  if (!response) {
    return (
      <div className="studio-inspector-empty">
        Run an analysis to inspect its execution.
      </div>
    );
  }

  const trace = response.execution_trace ?? [];

  return (
    <div className="studio-inspector-content">
      <div className="studio-inspector-metrics">
        <div>
          <Clock size={15} />
          <span>Execution time</span>
          <strong>
            {response.total_seconds != null
              ? `${response.total_seconds.toFixed(2)}s`
              : "Unavailable"}
          </strong>
        </div>

        <div>
          <Cpu size={15} />
          <span>LLM requests</span>
          <strong>
            {response.llm_usage?.llm_requests ?? "Unknown"}
          </strong>
        </div>

        <div>
          <span>Tools executed</span>
          <strong>{response.tool_calls ?? 0}</strong>
        </div>

        <div>
          <span>Tokens consumed</span>
          <strong>
            {response.llm_usage?.total_tokens
              ?.toLocaleString("en-IN") ?? "Unknown"}
          </strong>
        </div>
      </div>

      <h4>Execution timeline</h4>

      <div className="studio-timeline">
        <div className="studio-timeline-step">
          <CheckCircle2 size={17} />
          <div>
            <strong>Question received</strong>
            <p>{response.question}</p>
          </div>
        </div>

        {trace.map((step, index) => {
          const failed =
            step.status === "error" ||
            step.status === "failed";

          return (
            <div
              className={`studio-timeline-step ${
                failed ? "failed" : ""
              }`}
              key={index}
            >
              {failed
                ? <AlertCircle size={17} />
                : step.status === "success"
                ? <CheckCircle2 size={17} />
                : <Circle size={17} />}

              <div>
                <small>STEP {index + 1}</small>

                <strong>
                  {String(step.tool ?? "Analytical operation")
                    .replaceAll("_", " ")}
                </strong>

                <p>
                  {step.source_id ?? "Tool execution"}
                  {" | "}
                  {step.status ?? "Returned"}
                </p>
              </div>
            </div>
          );
        })}

        <div
          className={`studio-timeline-step ${
            response.status === "success" ? "" : "failed"
          }`}
        >
          {response.status === "success"
            ? <CheckCircle2 size={17} />
            : <AlertCircle size={17} />}

          <div>
            <strong>Analysis returned</strong>
            <p>
              {response.fallback_used
                ? "Deterministic fallback report"
                : response.execution_mode ??
                  "Autonomous analysis"}
            </p>
            <p>Status: {response.status}</p>
          </div>
        </div>
      </div>

      {response.agent_error && (
        <div className="studio-warning">
          <strong>Execution issue</strong>
          <p>{response.agent_error}</p>
        </div>
      )}

      <details className="studio-details">
        <summary>Raw execution trace</summary>
        <pre>{JSON.stringify(trace, null, 2)}</pre>
      </details>
    </div>
  );
}
