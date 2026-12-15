
"use client";

import { useState } from "react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  ChartNoAxesCombined,
  Download,
  Table2,
  TrendingUp,
} from "lucide-react";

import type { Evidence } from "@/lib/v2-types";

import {
  currency,
  number,
  metricValue,
  DataGrid,
} from "../Shared";

type ForecastRow = {
  date: string;
  predicted: number;
  lower_estimate: number;
  upper_estimate: number;
};

type ModelRow = {
  method: string;
  mae: number;
  rmse: number;
  wape_pct: number | null;
};

export default function ForecastResult({
  evidence,
}: {
  evidence: Evidence;
}) {
  const [view, setView] = useState<"chart" | "table">(
    "chart"
  );

  const rows = Array.isArray(evidence.forecast)
    ? (evidence.forecast as ForecastRow[]).filter(
        row =>
          typeof row.date === "string" &&
          Number.isFinite(row.predicted) &&
          Number.isFinite(row.lower_estimate) &&
          Number.isFinite(row.upper_estimate) &&
          row.lower_estimate <= row.upper_estimate
      )
    : [];

  const models = Array.isArray(evidence.model_comparison)
    ? evidence.model_comparison as ModelRow[]
    : [];

  const unit = String(evidence.unit ?? "");
  const metric = String(evidence.metric ?? "Metric");
  const city = String(evidence.city ?? "All cities");

  const selectedModel = String(
    evidence.selected_model ?? "Unknown"
  );

  const bestModel = models.find(
    model => model.method === selectedModel
  );

  if (!rows.length) return null;

  const total = rows.reduce(
    (sum, row) => sum + row.predicted,
    0
  );

  const average = total / rows.length;

  const peak = rows.reduce(
    (best, row) =>
      row.predicted > best.predicted ? row : best
  );

  const additive =
    metric === "revenue" || metric === "orders";

  const chartData = rows.map(row => ({
    ...row,
    range: [
      row.lower_estimate,
      row.upper_estimate,
    ],
  }));

  function exportCSV() {
    const csv = [
      "date,predicted,lower_estimate,upper_estimate",
      ...rows.map(row =>
        [
          row.date,
          row.predicted,
          row.lower_estimate,
          row.upper_estimate,
        ].join(",")
      ),
    ].join("\n");

    const blob = new Blob([csv], {
      type: "text/csv;charset=utf-8",
    });

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");
    link.href = url;
    link.download = "analytica-forecast.csv";
    link.click();

    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return (
    <section className="ai-result">
      <div className="ai-result-header">
        <div className="ai-result-heading">
          <span className="ai-result-icon">
            <TrendingUp size={19} />
          </span>

          <div>
            <span className="ai-eyebrow">
              PREDICTIVE INTELLIGENCE
            </span>

            <h3>
              {city} · {metric.replaceAll("_", " ")} forecast
            </h3>

            <p>
              {rows[0].date} to {rows.at(-1)?.date}
            </p>
          </div>
        </div>

        <span className="ai-source">
          {evidence.source_id ?? "Forecast"}
        </span>
      </div>

      <div className="ai-result-kpis">
        <div>
          <span>
            {additive
              ? "Projected total"
              : "Mean daily estimate"}
          </span>

          <strong>
            {metricValue(
              additive ? total : average,
              unit
            )}
          </strong>
        </div>

        <div>
          <span>Peak daily estimate</span>
          <strong>
            {metricValue(peak.predicted, unit)}
          </strong>
          <small>{peak.date}</small>
        </div>

        <div>
          <span>Backtest WAPE</span>
          <strong>
            {bestModel?.wape_pct != null
              ? `${number(bestModel.wape_pct, 2)}%`
              : "Unavailable"}
          </strong>
        </div>

        <div>
          <span>Forecast horizon</span>
          <strong>{rows.length} days</strong>
        </div>
      </div>

      <div className="ai-chart-toolbar">
        <div className="ai-view-switch">
          <button
            className={view === "chart" ? "active" : ""}
            onClick={() => setView("chart")}
          >
            <ChartNoAxesCombined size={15} />
            Chart
          </button>

          <button
            className={view === "table" ? "active" : ""}
            onClick={() => setView("table")}
          >
            <Table2 size={15} />
            Table
          </button>
        </div>

        <button
          className="ai-export-button"
          onClick={exportCSV}
        >
          <Download size={15} />
          Export CSV
        </button>
      </div>

      {view === "chart" ? (
        <div className="ai-chart">
          <ResponsiveContainer width="100%" height={300}>
            <ComposedChart data={chartData}>
              <CartesianGrid
                stroke="var(--line, #e3e8ee)"
                strokeDasharray="4 4"
                vertical={false}
              />

              <XAxis
                dataKey="date"
                tickFormatter={value => String(value).slice(5)}
                tick={{ fontSize: 11 }}
                tickLine={false}
                axisLine={false}
              />

              <YAxis
                width={75}
                tick={{ fontSize: 11 }}
                tickFormatter={value =>
                  unit === "INR"
                    ? currency(value)
                    : number(value, 1)
                }
                tickLine={false}
                axisLine={false}
              />

              <Tooltip
                formatter={value => {
                  if (Array.isArray(value)) {
                    return value
                      .map(v => metricValue(v, unit))
                      .join(" – ");
                  }

                  return metricValue(value, unit);
                }}
              />

              <Area
                dataKey="range"
                name="Empirical uncertainty range"
                fill="#635bff"
                fillOpacity={0.12}
                stroke="none"
                isAnimationActive={false}
              />

              <Line
                dataKey="predicted"
                name="Predicted value"
                type="linear"
                stroke="#635bff"
                strokeWidth={2.5}
                dot={{ r: 3 }}
                activeDot={{ r: 5 }}
                isAnimationActive={false}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <DataGrid
          rows={rows.map(row => ({ ...row }))}
        />
      )}

      <div className="ai-model-summary">
        <div>
          <span>Selected model</span>
          <strong>
            {selectedModel.replaceAll("_", " ")}
          </strong>
        </div>

        <div>
          <span>Training observations</span>
          <strong>
            {number(evidence.training_observations)}
          </strong>
        </div>

        <div>
          <span>Training end</span>
          <strong>
            {String(evidence.training_end ?? "Unknown")}
          </strong>
        </div>

        <div>
          <span>Backtest folds</span>
          <strong>
            {number(evidence.backtest_folds)}
          </strong>
        </div>
      </div>

      {!!models.length && (
        <details className="ai-result-details">
          <summary>Compare forecasting models</summary>

          <DataGrid
            rows={models.map(model => ({ ...model }))}
          />
        </details>
      )}

      <p className="ai-methodology">
        Forecasts extend the historical dataset.
        Shaded ranges are empirical residual estimates,
        not guaranteed confidence intervals.
        Backtest error is not future predictive accuracy.
      </p>
    </section>
  );
}
