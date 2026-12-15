
"use client";

import {
  Search,
  ShieldCheck,
  AlertTriangle,
} from "lucide-react";

import type { Evidence } from "@/lib/v2-types";

import { number } from "../Shared";
import SQLResult from "./SQLResult";

function asObject(value: unknown): Record<string, unknown> {
  return value && typeof value === "object"
    ? value as Record<string, unknown>
    : {};
}

export default function InvestigationResult({
  evidence,
}: {
  evidence: Evidence;
}) {
  const children = Array.isArray(evidence.evidence)
    ? evidence.evidence
    : [];

  const verification = asObject(evidence.verification);

  const calculations = Array.isArray(
    verification.verified_calculations
  )
    ? verification.verified_calculations
    : [];

  const baseline = children.find(
    child => child.dimension === "baseline"
  );

  const baselineResult = asObject(baseline?.result);

  const baselineRows = Array.isArray(baselineResult.rows)
    ? baselineResult.rows
    : [];

  const metrics = asObject(baselineRows[0]);

  const cancellationAnalysis =
    metrics.cancellation_rate_pct != null;

  return (
    <section className="ai-result">
      <div className="ai-result-header">
        <div className="ai-result-heading">
          <span className="ai-result-icon">
            <Search size={19} />
          </span>

          <div>
            <span className="ai-eyebrow">
              DIAGNOSTIC INTELLIGENCE
            </span>

            <h3>Business investigation</h3>
            <p>Baseline, segments and supporting evidence</p>
          </div>
        </div>

        <span className="ai-source">
          {evidence.source_id}
        </span>
      </div>

      <div className="ai-verification">
        {verification.status === "passed"
          ? <ShieldCheck size={19} />
          : <AlertTriangle size={19} />}

        <div>
          <strong>
            Arithmetic verification:{" "}
            {String(
              verification.status ?? "Not evaluated"
            )}
          </strong>

          <p>
            Arithmetic checks do not establish causation
            or validate every AI-generated claim.
          </p>
        </div>
      </div>

      {!!calculations.length && (
        <div className="ai-result-kpis">
          {calculations.map((item, index) => {
            const finding = asObject(item);

            return (
              <div key={index}>
                <span>
                  {String(finding.metric ?? "")
                    .replaceAll("_", " ")}
                </span>

                <strong>
                  {typeof finding.value === "number"
                    ? number(finding.value, 4)
                    : String(finding.value ?? "Unavailable")}
                </strong>

                <small>
                  {String(finding.month ?? "")}
                  {" "}
                  {String(finding.source ?? "")}
                </small>
              </div>
            );
          })}
        </div>
      )}

      {children.map((child, index) => {
        const result = asObject(child.result);

        if (result.status !== "success") {
          return (
            <p key={index} className="ai-methodology">
              {String(child.dimension ?? "Evidence")}:{" "}
              {String(result.status ?? "Unavailable")}
            </p>
          );
        }

        const reviews = Array.isArray(result.sources)
          ? result.sources
          : [];

        return (
          <div className="ai-investigation-step" key={index}>
            <h4>
              {String(child.dimension ?? "Evidence")
                .replaceAll("_", " ")}
            </h4>

            {Array.isArray(result.rows) && (
              <SQLResult
                evidence={{
                  ...result,
                  source_id: child.source_id,
                  tool: "execute_sql",
                } as Evidence}
              />
            )}

            {!!reviews.length && (
              <div className="ai-review-list">
                {reviews.map((review, i) => {
                  const source = asObject(review);

                  return (
                    <div className="ai-review" key={i}>
                      <span className="ai-source">
                        {String(source.source_id ?? "")}
                      </span>

                      <p>{String(source.text ?? "")}</p>

                      <small>
                        Retrieved review example
                      </small>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        );
      })}

      {cancellationAnalysis && (
        <div className="ai-recommendations">
          <span className="ai-eyebrow">
            SUGGESTED PREVENTIVE ACTIONS
          </span>

          <h3>Operational action plan</h3>

          <article>
            <strong>01 · Capture cancellation reasons</strong>
            <p>
              Separate customer, restaurant, delivery
              partner and payment-related cancellations.
            </p>
          </article>

          <article>
            <strong>02 · Prioritize operational audits</strong>
            <p>
              Compare cancellation volume and rate together.
              Audit high-volume segments without assuming
              that they are the underlying cause.
            </p>
          </article>

          <article>
            <strong>03 · Review fulfilment reliability</strong>
            <p>
              Test restaurant acceptance times,
              inventory availability and delivery assignment.
            </p>
          </article>

          <article>
            <strong>04 · Monitor intervention outcomes</strong>
            <p>
              Track cancellation rate, completion rate
              and customer satisfaction before and after
              controlled operational changes.
            </p>
          </article>

          <small>
            Rule-based suggestions, not proven root causes
            or guaranteed improvements.
          </small>
        </div>
      )}
    </section>
  );
}
