
"use client";

import { useState } from "react";

import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
} from "recharts";

import {
  Database,
  Copy,
  ChartNoAxesCombined,
  Table2,
} from "lucide-react";

import type { Evidence } from "@/lib/v2-types";
import { DataGrid, number } from "../Shared";

function isNumeric(value: unknown) {
  return (
    (typeof value === "number" ||
      (typeof value === "string" &&
        value.trim() !== "")) &&
    Number.isFinite(Number(value))
  );
}

function label(key: string) {
  return key.replaceAll("_", " ");
}

export default function SQLResult({
  evidence,
}: {
  evidence: Evidence;
}) {
  const [view, setView] = useState("chart");
  const [copied, setCopied] = useState(false);
  const [selectedMetric, setSelectedMetric] = useState("");

  const rows = Array.isArray(evidence.rows)
    ? evidence.rows
    : [];

  if (!rows.length) return null;

  const columns = evidence.columns?.length
    ? evidence.columns
    : Object.keys(rows[0]);

  const numericColumns = columns.filter(key =>
    rows.every(row => isNumeric(row[key]))
  );

  const dateColumn = columns.find(key =>
    rows.every(row =>
      typeof row[key] === "string" &&
      /^\d{4}-\d{2}-\d{2}/.test(String(row[key]))
    )
  );

  const categoryColumn =
    dateColumn ??
    columns.find(key =>
      !numericColumns.includes(key) &&
      rows.every(row => typeof row[key] === "string")
    );

  const metricColumns = numericColumns.filter(
    key => !/(^id$|_id$)/i.test(key)
  );

  const metric = metricColumns.includes(selectedMetric)
    ? selectedMetric
    : metricColumns[0];

  const canChart =
    rows.length > 1 &&
    Boolean(categoryColumn) &&
    Boolean(metric);

  const chartRows = rows.map(row => ({
    ...row,
    ...(metric
      ? { [metric]: Number(row[metric]) }
      : {}),
  }));

  if (dateColumn) {
    chartRows.sort((a, b) =>
      String(a[dateColumn]).localeCompare(
        String(b[dateColumn])
      )
    );
  }

  async function copySQL() {
    if (!evidence.sql) return;

    try {
      await navigator.clipboard.writeText(evidence.sql);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <section className="ai-result">
      <div className="ai-result-header">
        <div className="ai-result-heading">
          <span className="ai-result-icon">
            <Database size={19} />
          </span>

          <div>
            <span className="ai-eyebrow">
              QUANTITATIVE INTELLIGENCE
            </span>

            <h3>Historical analysis</h3>
            <p>{rows.length} returned records</p>
          </div>
        </div>

        <span className="ai-source">
          {evidence.source_id ?? "SQL"}
        </span>
      </div>

      {rows.length === 1 && (
        <div className="ai-result-kpis">
          {columns.map(key => (
            <div key={key}>
              <span>{label(key)}</span>
              <strong>
                {isNumeric(rows[0][key])
                  ? number(rows[0][key], 2)
                  : String(rows[0][key] ?? "Unavailable")}
              </strong>
            </div>
          ))}
        </div>
      )}

      {canChart && (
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

          <select
            className="v2-select"
            value={metric}
            onChange={event =>
              setSelectedMetric(event.target.value)
            }
          >
            {metricColumns.map(key => (
              <option key={key} value={key}>
                {label(key)}
              </option>
            ))}
          </select>
        </div>
      )}

      {canChart && view === "chart" ? (
        <div className="ai-chart">
          <ResponsiveContainer
  width="100%"
  height={
    dateColumn
      ? 280
      : Math.max(
          180,
          Math.min(rows.length, 15) * 35 + 45
        )
  }
>
            {dateColumn ? (
              <LineChart data={chartRows}>
                <CartesianGrid
                  vertical={false}
                  strokeDasharray="4 4"
                />
                <XAxis
                  dataKey={categoryColumn}
                  tick={{ fontSize: 11 }}
                  tickFormatter={value =>
                    String(value).slice(5, 10)
                  }
                />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line
                  dataKey={metric}
                  name={label(metric)}
                  stroke="#635bff"
                  strokeWidth={2.5}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            ) : (
              
<BarChart
  data={chartRows.slice(0, 15)}
  layout="vertical"
  margin={{
    top: 8,
    right: 18,
    bottom: 8,
    left: 8,
  }}
>
  <CartesianGrid
    horizontal={false}
    strokeDasharray="3 3"
    stroke="var(--line, #e2e8f0)"
  />

  <XAxis
    type="number"
    tick={{ fontSize: 10 }}
    tickLine={false}
    axisLine={false}
    tickFormatter={value =>
      Intl.NumberFormat("en-IN", {
        notation: "compact",
        maximumFractionDigits: 1,
      }).format(Number(value))
    }
  />

  <YAxis
    type="category"
    dataKey={categoryColumn}
    width={100}
    tick={{ fontSize: 11 }}
    tickLine={false}
    axisLine={false}
  />

  <Tooltip
    formatter={value =>
      number(value, 2)
    }
  />

  <Bar
    dataKey={metric}
    name={label(metric)}
    fill="#635bff"
    radius={[0, 5, 5, 0]}
    maxBarSize={24}
    isAnimationActive={false}
  />
</BarChart>

            )}
          </ResponsiveContainer>

          {!dateColumn && rows.length > 15 && (
            <p className="ai-methodology">
              Showing the first 15 returned records.
              Switch to Table for all returned records.
            </p>
          )}
        </div>
      ) : (
        rows.length > 1 && (
          <DataGrid rows={rows} columns={columns} />
        )
      )}

      {evidence.sql && (
        <details className="ai-result-details">
          <summary>Inspect generated SQL</summary>

          <div className="ai-code-toolbar">
            <span>DuckDB SQL</span>

            <button
              className="ai-export-button"
              onClick={() => void copySQL()}
            >
              <Copy size={14} />
              {copied ? "Copied" : "Copy SQL"}
            </button>
          </div>

          <pre className="ai-code">
            {evidence.sql}
          </pre>
        </details>
      )}
    </section>
  );
}
