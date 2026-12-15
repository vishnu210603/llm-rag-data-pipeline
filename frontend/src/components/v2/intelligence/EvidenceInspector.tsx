
"use client";

import {
  Database,
  Code2,
  ShieldCheck,
  PanelRightClose,
  Copy,
  CheckCircle2,
  AlertCircle,
  Layers,
} from "lucide-react";

import { useState } from "react";

import type {
  Evidence,
  V2ChatResponse,
} from "@/lib/v2-types";

import { DataGrid } from "../Shared";
import ExecutionTimeline from "./ExecutionTimeline";

export type InspectorTab =
  | "evidence"
  | "execution"
  | "validation";

export interface EvidenceEntry {
  id: string;
  label: string;
  data: Evidence;
}

export function collectEvidence(
  evidence: Evidence[] = []
): EvidenceEntry[] {
  const entries: EvidenceEntry[] = [];
  const seen = new Set<string>();

  function visit(value: unknown, inheritedLabel = "") {
    if (Array.isArray(value)) {
      value.forEach(item => visit(item, inheritedLabel));
      return;
    }

    if (!value || typeof value !== "object") return;

    const item = value as Record<string, unknown>;

    const label = String(
      item.tool ??
      item.dimension ??
      inheritedLabel ??
      "Evidence"
    );

    if (
      typeof item.source_id === "string" &&
      !seen.has(item.source_id)
    ) {
      seen.add(item.source_id);

      const result =
        item.result &&
        typeof item.result === "object" &&
        !Array.isArray(item.result)
          ? item.result as Record<string, unknown>
          : {};

      entries.push({
        id: item.source_id,
        label: label.replaceAll("_", " "),
        data: {
          ...item,
          ...result,
          source_id: item.source_id,
        } as Evidence,
      });
    }

    Object.values(item).forEach(child => {
      if (child && typeof child === "object") {
        visit(child, label);
      }
    });
  }

  visit(evidence);

  return entries;
}

function CopyButton({
  text,
}: {
  text: string;
}) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <button
      className="studio-small-button"
      onClick={() => void copy()}
    >
      <Copy size={13} />
      {copied ? "Copied" : "Copy"}
    </button>
  );
}

export default function EvidenceInspector({
  response,
  tab,
  onTab,
  selectedSource,
  onSource,
  onClose,
}: {
  response?: V2ChatResponse;
  tab: InspectorTab;
  onTab: (tab: InspectorTab) => void;
  selectedSource?: string;
  onSource: (source: string) => void;
  onClose: () => void;
}) {
  const entries = collectEvidence(
    response?.evidence ?? []
  );

  const selected =
    entries.find(item => item.id === selectedSource) ??
    entries[0];

  const data = selected?.data;

  const rows = Array.isArray(data?.rows)
    ? data.rows
    : Array.isArray(data?.forecast)
    ? data.forecast as Record<string, unknown>[]
    : [];

  const limitations = [
    ...(response?.limitations ?? []),
    ...(Array.isArray(data?.limitations)
      ? data.limitations
      : []),
  ].filter(
    (item): item is string =>
      typeof item === "string" &&
      item.trim().length > 0
  );

  const uniqueLimitations = [...new Set(limitations)];

  const validation = response?.citation_validation;

  return (
    <aside className="studio-inspector">
      <div className="studio-inspector-header">
       <div>
  <h3>Evidence inspector</h3>
</div>

        <button
          className="studio-icon-button"
          aria-label="Close analysis inspector"
          onClick={onClose}
        >
          <PanelRightClose size={18} />
        </button>
      </div>

      <div className="studio-inspector-tabs">
        {(
          ["evidence", "execution", "validation"] as const
        ).map(item => (
          <button
            key={item}
            className={tab === item ? "active" : ""}
            onClick={() => onTab(item)}
          >
            {item}
          </button>
        ))}
      </div>

      <div className="studio-inspector-scroll">
        {tab === "evidence" && (
          <div className="studio-inspector-content">
            {!selected ? (
              <div className="studio-inspector-empty">
                <Layers size={28} />
                <h4>No evidence selected</h4>
                <p>
                  Ask a question to explore its data,
                  sources and analytical methods.
                </p>
              </div>
            ) : (
              <>
                <div className="studio-field-label">
                  AVAILABLE SOURCES
                </div>

                <div className="studio-source-list">
                  {entries.map(entry => (
                    <button
                      key={entry.id}
                      className={
                        selected.id === entry.id
                          ? "active"
                          : ""
                      }
                      onClick={() => onSource(entry.id)}
                    >
                      <Database size={15} />

                      <span>
                        <small>SOURCE {entry.id}</small>
                        <strong>{entry.label}</strong>
                      </span>
                    </button>
                  ))}
                </div>

                <div className="studio-source-card">
                  <small>SOURCE {selected.id}</small>
                  <h4>{selected.label}</h4>

                  <div className={
                    data?.status === "success"
                      ? "studio-success-text"
                      : "studio-muted"
                  }>
                    {data?.status === "success"
                      ? <CheckCircle2 size={14} />
                      : <AlertCircle size={14} />}

                    {String(data?.status ?? "Returned")}
                  </div>
                </div>

                {data?.sql && (
                  <section>
                    <div className="studio-section-heading">
                      <h4>
                        <Code2 size={15} />
                        Generated SQL
                      </h4>

                      <CopyButton text={data.sql} />
                    </div>

                    <pre className="studio-sql">
                      {data.sql}
                    </pre>
                  </section>
                )}

                <section>
                  <h4>Source context</h4>

                  <dl className="studio-source-context">
                    <div>
                      <dt>Tool</dt>
                      <dd>
                        {String(data?.tool ?? selected.label)}
                      </dd>
                    </div>

                    {data?.source != null && (
                      <div>
                        <dt>Data source</dt>
                        <dd>{String(data.source)}</dd>
                      </div>
                    )}

                    {data?.city != null && (
                      <div>
                        <dt>City</dt>
                        <dd>{String(data.city)}</dd>
                      </div>
                    )}

                    {data?.metric != null && (
                      <div>
                        <dt>Metric</dt>
                        <dd>{String(data.metric)}</dd>
                      </div>
                    )}

                    {data?.row_count != null && (
                      <div>
                        <dt>Returned rows</dt>
                        <dd>{String(data.row_count)}</dd>
                      </div>
                    )}
                  </dl>
                </section>

                {rows.length > 0 && (
                  <section>
                    <h4>Underlying data</h4>

                    <DataGrid rows={rows.slice(0, 10)} />

                    {rows.length > 10 && (
                      <p className="studio-muted">
                        Previewing 10 of {rows.length} records.
                      </p>
                    )}
                  </section>
                )}

                {typeof data?.text === "string" && (
                  <section>
                    <h4>Retrieved review</h4>
                    <p>{data.text}</p>
                  </section>
                )}

                <details className="studio-details">
                  <summary>Inspect raw evidence</summary>
                  <pre>
                    {JSON.stringify(data, null, 2)}
                  </pre>
                </details>
              </>
            )}
          </div>
        )}

        {tab === "execution" && (
          <ExecutionTimeline response={response} />
        )}

        {tab === "validation" && (
          <div className="studio-inspector-content">
            <div className="studio-validation-card">
              <ShieldCheck size={23} />

              <h4>Evidence integrity</h4>

              <p>
                Citation validation checks source references.
                It does not establish the factual accuracy
                of every generated claim.
              </p>
            </div>

            {validation ? (
              <section>
                <h4>Citation validation</h4>

                <dl className="studio-source-context">
                  {Object.entries(validation).map(
                    ([key, value]) => (
                      <div key={key}>
                        <dt>{key.replaceAll("_", " ")}</dt>
                        <dd>
                          {typeof value === "object"
                            ? JSON.stringify(value)
                            : String(value)}
                        </dd>
                      </div>
                    )
                  )}
                </dl>
              </section>
            ) : (
              <p className="studio-muted">
                No citation validation result available.
              </p>
            )}

            {response?.fallback_used && (
              <div className="studio-warning">
                AI synthesis was unavailable.
                Structured evidence may still be valid.
              </div>
            )}

            {uniqueLimitations.length > 0 && (
              <section>
                <h4>Methodology and limitations</h4>

                <ul className="studio-limitations">
                  {uniqueLimitations.map(item => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </section>
            )}
          </div>
        )}
      </div>

      <div className="studio-inspector-footer">
        <ShieldCheck size={15} />
        AI interpretations require verification.
      </div>
    </aside>
  );
}
