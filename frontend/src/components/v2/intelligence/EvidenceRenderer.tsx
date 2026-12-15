
"use client";

import type { Evidence } from "@/lib/v2-types";

import ForecastResult from "./ForecastResult";
import SQLResult from "./SQLResult";
import InvestigationResult from "./InvestigationResult";
import WeatherResult, {
  HistoricalWeatherResult,
  BusinessWeatherResult,
} from "./WeatherResult";
export default function EvidenceRenderer({
  evidence,
}: {
  evidence?: Evidence[];
}) {
  if (!Array.isArray(evidence)) return null;

  return (
    <div className="ai-results">
      {evidence.map((item, index) => {
        const key = `${item.source_id ?? "source"}-${index}`;

        if (
          item.status === "error" ||
          item.status === "failed" ||
          item.status === "no_evidence"
        ) {
          return (
            <div className="ai-evidence-warning" key={key}>
              {item.tool ?? "Tool"}:{" "}
              {String(
                item.message ??
                item.reason ??
                "Evidence unavailable"
              )}
            </div>
          );
        }

        switch (item.tool) {
          case "get_weather":
  return (
    <WeatherResult
      key={key}
      evidence={item}
    />
  );

case "get_historical_weather":
  return (
    <HistoricalWeatherResult
      key={key}
      evidence={item}
    />
  );

case "business_weather":
  return (
    <BusinessWeatherResult
      key={key}
      evidence={item}
    />
  );
          case "forecast_metric":
            return (
              <ForecastResult
                key={key}
                evidence={item}
              />
            );

          case "execute_sql":
            return (
              <SQLResult
                key={key}
                evidence={item}
              />
            );

          case "investigate_business":
            return (
              <InvestigationResult
                key={key}
                evidence={item}
              />
            );

          case "scan_business_health":
            return (
              <section className="ai-result" key={key}>
                <span className="ai-eyebrow">
                  PROACTIVE INTELLIGENCE
                </span>

                <h3>Business health scan</h3>

                <div className="ai-result-kpis">
                  <div>
                    <span>Metrics scanned</span>
                    <strong>
                      {String(item.metrics_scanned ?? "—")}
                    </strong>
                  </div>

                  <div>
                    <span>Candidate alerts</span>
                    <strong>
                      {String(item.candidate_alerts ?? "—")}
                    </strong>
                  </div>
                </div>

                {item.candidate_alerts === 0 && (
                  <p className="ai-methodology">
                    No candidate alerts were detected
                    within the evaluated scope.
                    This does not establish that all
                    business risks are absent.
                  </p>
                )}
              </section>
            );

          default:
            return null;
        }
      })}
    </div>
  );
}
