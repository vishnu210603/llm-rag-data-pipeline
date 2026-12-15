"use client";

import type { ReactNode } from "react";
import { LoaderCircle, AlertCircle } from "lucide-react";
import type { Metric } from "@/lib/v2-types";
import ModuleSkeleton from "./ui/ModuleSkeleton";

export const METRICS: {
  value: Metric;
  label: string;
}[] = [
  { value: "revenue", label: "Delivered revenue" },
  { value: "orders", label: "Total orders" },
  { value: "cancellation_rate", label: "Cancellation rate" },
  { value: "delivery_time", label: "Delivery time" },
  { value: "aov", label: "Average order value" },
];

export function number(
  value: unknown,
  digits = 0
) {
  if (
    value === null ||
    value === undefined ||
    value === ""
  ) return "—";

  const n = Number(value);

  if (!Number.isFinite(n)) return "—";

  return new Intl.NumberFormat("en-IN", {
    maximumFractionDigits: digits,
  }).format(n);
}

export function currency(value: unknown) {
  if (
    value === null ||
    value === undefined ||
    value === ""
  ) return "—";

  const n = Number(value);

  if (!Number.isFinite(n)) return "—";

  if (Math.abs(n) >= 10000000) {
    return `₹${number(n / 10000000, 2)} Cr`;
  }

  if (Math.abs(n) >= 100000) {
    return `₹${number(n / 100000, 2)} L`;
  }

  return `₹${number(n, 2)}`;
}

export function metricValue(
  value: unknown,
  unit: string
) {
  if (value === null || value === undefined) {
    return "—";
  }

  if (unit === "INR") return currency(value);

  if (unit === "percent") {
    return `${number(value, 2)}%`;
  }

  if (unit === "minutes") {
    return `${number(value, 2)} min`;
  }

  return number(value, 2);
}

export function Heading({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="v2-heading">
      <div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {action}
    </div>
  );
}

export function KPI({
  label,
  value,
  note,
}: {
  label: string;
  value: ReactNode;
  note?: string;
}) {
  return (
    <div className="v2-kpi">
      <span>{label}</span>
      <strong>{value}</strong>
      {note && <small>{note}</small>}
    </div>
  );
}

export function Panel({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: ReactNode;
}) {
  return (
    <section className="v2-panel">
      <h2>{title}</h2>
      {subtitle && (
        <p className="v2-muted">{subtitle}</p>
      )}
      {children}
    </section>
  );
}

export function Loading({
  text = "Preparing your data",
  variant = "generic",
}: {
  text?: string;
  variant?:
    | "dashboard"
    | "sources"
    | "forecast"
    | "investigation"
    | "health"
    | "weather"
    | "generic";
}) {
  return (
    <ModuleSkeleton
      variant={variant}
      message={text}
    />
  );
}
export function ErrorState({
  message,
  retry,
}: {
  message: string;
  retry?: () => void;
}) {
  return (
    <div className="v2-error" role="alert">
      <AlertCircle size={20} />
      <p>{message}</p>
      {retry && (
        <button
          className="v2-button"
          onClick={retry}
        >
          Try again
        </button>
      )}
    </div>
  );
}


export function Limitations({
  items,
}: {
  items?: string[];
}) {
  const validItems = Array.isArray(items)
    ? [...new Set(
        items
          .filter(
            item =>
              typeof item === "string" &&
              item.trim().length > 0
          )
          .map(item => item.trim())
      )]
    : [];

  if (!validItems.length) return null;

  return (
    <details className="v2-limitations">
      <summary>
        Methodology & limitations ({validItems.length})
      </summary>

      <ul style={{
        paddingLeft: "20px",
        marginTop: "12px",
        listStyleType: "disc",
      }}>
        {validItems.map((item, index) => (
          <li
            key={index}
            style={{
              fontSize: "12px",
              lineHeight: 1.8,
              marginBottom: "6px",
              color: "var(--ink, #425466)",
            }}
          >
            {item}
          </li>
        ))}
      </ul>
    </details>
  );
}


export function DataGrid({
  rows,
  columns,
}: {
  rows: Record<string, unknown>[];
  columns?: string[];
}) {
  if (!rows.length) {
    return <p className="v2-muted">No records available.</p>;
  }

  const keys = columns ?? Object.keys(rows[0]);

  return (
    <div className="v2-table-wrap">
      <table>
        <thead>
          <tr>
            {keys.map(key => (
              <th key={key}>
                {key.replaceAll("_", " ")}
              </th>
            ))}
          </tr>
        </thead>

        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {keys.map(key => {
                const value = row[key];

                return (
                  <td key={key}>
                    {value === null ||
                    value === undefined
                      ? "—"
                      : typeof value === "number"
                      ? number(value, 2)
                      : typeof value === "object"
                      ? JSON.stringify(value)
                      : String(value)}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}