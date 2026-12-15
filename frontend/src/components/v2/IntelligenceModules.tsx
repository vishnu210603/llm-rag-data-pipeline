
"use client";

import {
  managedRequest,
  invalidateRequestCache,
} from "@/lib/request-manager";


import { useEffect, useState } from "react";

import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Database,
  CloudSun,
  RefreshCw,
  Search,
  TrendingUp,
  ShieldCheck,
  Clock,
  Layers,
} from "lucide-react";

import {
  AreaChart,
  Area,
  LineChart,
  Line,
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  Legend,
} from "recharts";

import {
  Heading,
  KPI,
  Panel,
  Loading,
  ErrorState,
  Limitations,
  DataGrid,
  METRICS,
  currency,
  number,
  metricValue,
} from "./Shared";

import type { Metric } from "@/lib/v2-types";
import CitySelector from "./ui/CitySelector";

/* =====================================================
   COMMON TYPES AND API UTILITIES
   ===================================================== */

type Row = Record<string, unknown>;

type BaseResponse = {
  status: string;
  reason?: string;
  limitations?: string[];
  total_seconds?: number;
};

export type InvestigationTarget = {
  metric: Metric;
  city?: string;
  event_date: string;
};

const tooltipStyle = {
  background: "var(--surface)",
  border: "1px solid var(--line)",
  borderRadius: 10,
  color: "var(--ink)",
};

async function api<T extends BaseResponse>(
    endpoint: string,
    payload?: object
    ): Promise<T> {
    return managedRequest<T>(
    endpoint,
    payload
    );
        }

function errorMessage(error: unknown) {
  return error instanceof Error
    ? error.message
    : "Unable to retrieve intelligence.";
}

function readable(value: string) {
  return value
    .replaceAll("_", " ")
    .replace(/\b\w/g, char => char.toUpperCase());
}

function signed(value: unknown, digits = 2) {
  if (value === null || value === undefined) return "—";

  const n = Number(value);

  if (!Number.isFinite(n)) return "—";

  return `${n > 0 ? "+" : ""}${number(n, digits)}`;
}

function CityField({
  city,
  onChange,
}: {
  city: string;
  onChange: (value: string) => void;
}) {
  return (
    <CitySelector
      city={city}
      onChange={onChange}
    />
  );
}

function MetricField({
  metric,
  onChange,
}: {
  metric: Metric;
  onChange: (value: Metric) => void;
}) {
  return (
    <div className="v2-field">
      <label>Business metric</label>

      <select
        value={metric}
        onChange={event =>
          onChange(event.target.value as Metric)
        }
      >
        {METRICS.map(item => (
          <option key={item.value} value={item.value}>
            {item.label}
          </option>
        ))}
      </select>
    </div>
  );
}

function PartialNotice({
  status,
}: {
  status: string;
}) {
  if (status !== "partial") return null;

  return (
    <div className="v2-notice">
      Some analytical results are unavailable.
      The following findings represent partial evidence.
    </div>
  );
}

/* =====================================================
   MODULE 1: BUSINESS HEALTH
   ===================================================== */

type BusinessAlert = {
  alert_id: string;
  metric: Metric;
  unit: string;
  city: string;
  title: string;
  date: string;
  observed_value: number;
  baseline_value: number;
  absolute_deviation: number;
  relative_deviation_pct: number | null;
  anomaly_score: number;
  order_count: number;
  priority_score: number;
  priority: string;
  age_at_snapshot_days: number;
  recommended_investigation?: unknown;
  actions?: string[];
  causal_status?: string;
};

type HealthResponse = BaseResponse & {
  scope: unknown;
  metrics_requested: unknown;
  metrics_scanned: number;
  candidate_alerts: number;
  returned_alerts: number;
  alerts: BusinessAlert[];
  scan_results?: unknown;
};

type Anomaly = {
  date: string;
  observed_value: number;
  baseline_value: number;
  absolute_deviation: number;
  deviation_pct: number | null;
  anomaly_score: number;
  order_count: number;
  direction: string;
  business_risk: string;
};

type AnomalyResponse = BaseResponse & {
  metric: Metric;
  unit: string;
  city: string;
  observations: number;
  anomaly_count: number;
  adverse_count: number;
  anomalies: Anomaly[];
  series?: {
    date: string;
    value: number;
    order_count: number;
  }[];
};

export function BusinessHealth({
  onInvestigate,
}: {
  onInvestigate: (
    target: InvestigationTarget
  ) => void;
}) {
  const [city, setCity] = useState("Bangalore");
  const [days, setDays] = useState(180);

  const [metric, setMetric] =
    useState<Metric>("cancellation_rate");

  const [mode, setMode] =
    useState<"health" | "anomalies">("health");

  const [data, setData] =
    useState<HealthResponse | null>(null);

  const [anomalies, setAnomalies] =
    useState<AnomalyResponse | null>(null);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function scan() {
    setBusy(true);
    setError("");
    setData(null);
    setAnomalies(null);

    try {
      if (mode === "health") {
        const result = await api<HealthResponse>(
          "alerts",
          {
            city: city.trim() || undefined,
            days,
            max_alerts: 20,
          }
        );

        setData(result);
      } else {
        const result = await api<AnomalyResponse>(
          "anomalies",
          {
            metric,
            city: city.trim() || undefined,
            days,
            window: 28,
          }
        );

        setAnomalies(result);
      }
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const alerts = data?.alerts ?? [];

  const high = alerts.filter(
    item => item.priority === "high"
  ).length;

  const medium = alerts.filter(
    item => item.priority === "medium"
  ).length;

  return (
    <div className="v2-content">
      <Heading
        title="Business health"
        description="Identify abnormal performance and prioritize operational investigations."
      />

      <div className="v2-notice">
        Historical intelligence. Alerts are detected within
        the selected historical observation period,
        not monitored continuously in real time.
      </div>

      <Panel title="Configure analysis">
        <div className="v2-controls">
          <div className="v2-field">
            <label>Analysis mode</label>

            <select
              value={mode}
              disabled={busy}
              onChange={event => {
                setMode(
                  event.target.value as
                    "health" | "anomalies"
                );

                setData(null);
                setAnomalies(null);
                setError("");
              }}
            >
              <option value="health">
                Business health scan
              </option>

              <option value="anomalies">
                Metric anomaly detection
              </option>
            </select>
          </div>

          <CityField city={city} onChange={setCity} />

          {mode === "anomalies" && (
            <MetricField
              metric={metric}
              onChange={setMetric}
            />
          )}

          <div className="v2-field">
            <label>Observation period</label>

            <select
              value={days}
              onChange={event =>
                setDays(Number(event.target.value))
              }
            >
              <option value={60}>60 days</option>
              <option value={90}>90 days</option>
              <option value={180}>180 days</option>
              <option value={365}>365 days</option>
            </select>
          </div>

          <button
            className="v2-primary-button"
            disabled={busy}
            onClick={() => void scan()}
          >
            <Activity size={16} />
            {busy ? "Scanning..." : "Run analysis"}
          </button>
        </div>
      </Panel>

      {busy && (
        <Loading text="Scanning historical business performance..." />
      )}

      {error && (
        <ErrorState
          message={error}
          retry={() => void scan()}
        />
      )}

      {!busy && !error && !data && !anomalies && (
        <div className="v2-empty">
          <Activity size={36} />
          <h3>Discover operational risks</h3>
          <p>
            Scan all five business metrics or investigate
            anomalies within a specific metric.
          </p>
        </div>
      )}

      {data && (
        <>
          <PartialNotice status={data.status} />

          <div className="v2-kpi-grid">
            <KPI
              label="Metrics scanned"
              value={number(data.metrics_scanned)}
            />

            <KPI
              label="Candidate alerts"
              value={number(data.candidate_alerts)}
            />

            <KPI
              label="High priority shown"
              value={high}
            />

            <KPI
              label="Medium priority shown"
              value={medium}
            />
          </div>

          <Panel
            title="Prioritized business alerts"
            subtitle={`${alerts.length} alerts returned`}
          >
            {!alerts.length && (
              <div className="v2-empty">
                <ShieldCheck size={32} />
                <h3>No adverse alerts detected</h3>
                <p>
                  No anomalies met the configured
                  detection criteria.
                </p>
              </div>
            )}

            <div className="v2-alert-list">
              {alerts.map(alert => (
                <article
                  key={alert.alert_id}
                  className={`v2-alert-card ${alert.priority}`}
                >
                  <div className="v2-alert-header">
                    <div>
                      <h3>{alert.title}</h3>

                      <p className="v2-muted">
                        {alert.city} · {alert.date}
                      </p>
                    </div>

                    <span
                      className={`v2-badge ${alert.priority}`}
                    >
                      <AlertTriangle size={12} />
                      {readable(alert.priority)} priority
                    </span>
                  </div>

                  <div className="v2-alert-metrics">
                    <div className="v2-alert-metric">
                      <span>Observed value</span>
                      <strong>
                        {metricValue(
                          alert.observed_value,
                          alert.unit
                        )}
                      </strong>
                    </div>

                    <div className="v2-alert-metric">
                      <span>Expected baseline</span>
                      <strong>
                        {metricValue(
                          alert.baseline_value,
                          alert.unit
                        )}
                      </strong>
                    </div>

                    <div className="v2-alert-metric">
                      <span>Relative deviation</span>
                      <strong className="v2-negative">
                        {signed(
                          alert.relative_deviation_pct
                        )}%
                      </strong>
                    </div>

                    <div className="v2-alert-metric">
                      <span>Priority score</span>
                      <strong>
                        {number(alert.priority_score, 1)}
                        /100
                      </strong>
                    </div>
                  </div>

                  <p className="v2-muted">
                    Anomaly score:{" "}
                    {number(alert.anomaly_score, 2)}
                    {" · "}
                    {number(alert.order_count)} orders
                    {" · "}
                    {alert.age_at_snapshot_days} days
                    before snapshot end
                  </p>

                  {!!alert.actions?.length && (
                    <div className="v2-recommendations">
                      <h4>Recommended next actions</h4>

                      <ul>
                        {alert.actions.map((action, i) => (
                          <li key={i}>{action}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <div className="v2-alert-actions">
                    <button
                      className="v2-primary-button"
                      onClick={() =>
                        onInvestigate({
                          metric: alert.metric,
                          city:
                            alert.city === "All cities"
                              ? undefined
                              : alert.city,
                          event_date: alert.date,
                        })
                      }
                    >
                      Investigate alert
                      <ArrowRight size={15} />
                    </button>
                  </div>
                </article>
              ))}
            </div>
          </Panel>

          <Limitations items={data.limitations} />
        </>
      )}

      {anomalies && (
        <>
          <PartialNotice status={anomalies.status} />

          <div className="v2-kpi-grid">
            <KPI
              label="Metric"
              value={readable(anomalies.metric)}
            />

            <KPI
              label="Observations"
              value={number(anomalies.observations)}
            />

            <KPI
              label="Detected anomalies"
              value={number(anomalies.anomaly_count)}
            />

            <KPI
              label="Adverse anomalies"
              value={number(anomalies.adverse_count)}
            />
          </div>

          {!!anomalies.series?.length && (
            <Panel title="Historical metric performance">
              <ResponsiveContainer
                width="100%"
                height={300}
              >
                <LineChart data={anomalies.series}>
                  <CartesianGrid
                    stroke="var(--line)"
                    strokeDasharray="3 3"
                    vertical={false}
                  />

                  <XAxis
                    dataKey="date"
                    minTickGap={35}
                    tick={{ fontSize: 11 }}
                  />

                  <YAxis tick={{ fontSize: 11 }} />

                  <Tooltip
                    contentStyle={tooltipStyle}
                    formatter={value =>
                      metricValue(value, anomalies.unit)
                    }
                  />

                  <Line
                    dataKey="value"
                    name="Observed metric"
                    stroke="#e23744"
                    strokeWidth={2}
                    dot={false}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </Panel>
          )}

          <Panel title="Detected anomalies">
            {!anomalies.anomalies.length && (
              <p className="v2-muted">
                No anomalies met the detection threshold.
              </p>
            )}

            <div className="v2-table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Observed</th>
                    <th>Baseline</th>
                    <th>Deviation</th>
                    <th>Score</th>
                    <th>Risk</th>
                    <th>Action</th>
                  </tr>
                </thead>

                <tbody>
                  {anomalies.anomalies.map(item => (
                    <tr key={item.date}>
                      <td>{item.date}</td>

                      <td>
                        {metricValue(
                          item.observed_value,
                          anomalies.unit
                        )}
                      </td>

                      <td>
                        {metricValue(
                          item.baseline_value,
                          anomalies.unit
                        )}
                      </td>

                      <td>
                        {signed(item.deviation_pct)}%
                      </td>

                      <td>
                        {number(item.anomaly_score, 2)}
                      </td>

                      <td>{item.business_risk}</td>

                      <td>
                        <button
                          className="v2-button"
                          onClick={() =>
                            onInvestigate({
                              metric: anomalies.metric,
                              city:
                                anomalies.city === "All cities"
                                  ? undefined
                                  : anomalies.city,
                              event_date: item.date,
                            })
                          }
                        >
                          Investigate
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>

          <Limitations items={anomalies.limitations} />
        </>
      )}
    </div>
  );
}

/* =====================================================
   MODULE 2: FORECAST STUDIO
   ===================================================== */

type ForecastResponse = BaseResponse & {
  metric: Metric;
  unit: string;
  city: string;
  selected_model: string;
  training_observations: number;
  training_end: string;
  forecast_horizon: number;
  backtest_folds: number;
  backtest_horizon: number;

  model_comparison: {
    method: string;
    mae: number;
    rmse: number;
    wape_pct: number | null;
  }[];

  forecast: {
    date: string;
    predicted: number;
    lower_estimate: number;
    upper_estimate: number;
  }[];

  historical_series?: {
    date: string;
    value: number;
    order_count: number;
  }[];
};

export function ForecastStudio() {
  const [metric, setMetric] =
    useState<Metric>("revenue");

  const [city, setCity] = useState("Bangalore");
  const [horizon, setHorizon] = useState(14);
  const [days, setDays] = useState(180);

  const [data, setData] =
    useState<ForecastResponse | null>(null);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function generate() {
    setBusy(true);
    setError("");
    setData(null);

    try {
      const result = await api<ForecastResponse>(
        "forecast",
        {
          metric,
          city: city.trim() || undefined,
          horizon,
          days,
        }
      );

      setData(result);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const selected = data?.model_comparison?.find(
    model => model.method === data.selected_model
  );

  const historical = (
    data?.historical_series ?? []
  ).slice(-45);

  const chartData = [
    ...historical.map((item, i) => ({
      date: item.date,
      actual: Number(item.value),

      predicted:
        i === historical.length - 1
          ? Number(item.value)
          : null,

      range: null as [number, number] | null,
    })),

    ...(data?.forecast ?? []).map(item => ({
      date: item.date,
      actual: null,
      predicted: Number(item.predicted),

      range: [
        Number(item.lower_estimate),
        Number(item.upper_estimate),
      ] as [number, number],
    })),
  ];

  return (
    <div className="v2-content">
      <Heading
        title="Forecast studio"
        description="Generate statistical business forecasts with automatic model selection and historical backtesting."
      />

      <div className="v2-notice">
        Forecasts begin after the latest historical
        observation, not necessarily after today's date.
      </div>

      <Panel title="Forecast configuration">
        <div className="v2-controls">
          <MetricField
            metric={metric}
            onChange={setMetric}
          />

          <CityField city={city} onChange={setCity} />

          <div className="v2-field">
            <label>Forecast horizon</label>

            <select
              value={horizon}
              onChange={event =>
                setHorizon(Number(event.target.value))
              }
            >
              <option value={7}>7 days</option>
              <option value={14}>14 days</option>
              <option value={21}>21 days</option>
              <option value={30}>30 days</option>
            </select>
          </div>

          <div className="v2-field">
            <label>Training period</label>

            <select
              value={days}
              onChange={event =>
                setDays(Number(event.target.value))
              }
            >
              <option value={90}>90 days</option>
              <option value={180}>180 days</option>
              <option value={365}>365 days</option>
            </select>
          </div>

          <button
            className="v2-primary-button"
            disabled={busy}
            onClick={() => void generate()}
          >
            <TrendingUp size={16} />
            {busy ? "Generating..." : "Generate forecast"}
          </button>
        </div>
      </Panel>

      {busy && (
        <Loading text="Backtesting and selecting the forecasting model..." />
      )}

      {error && (
        <ErrorState
          message={error}
          retry={() => void generate()}
        />
      )}

      {!data && !busy && !error && (
        <div className="v2-empty">
          <TrendingUp size={36} />
          <h3>Build a business forecast</h3>
          <p>
            Select a metric, city and forecast horizon
            to compare statistical forecasting models.
          </p>
        </div>
      )}

      {data && (
        <>
          <PartialNotice status={data.status} />

          <div className="v2-kpi-grid">
            <KPI
              label="Selected model"
              value={readable(data.selected_model)}
            />

            <KPI
              label="Backtest WAPE"
              value={
                selected?.wape_pct == null
                  ? "—"
                  : `${number(selected.wape_pct, 2)}%`
              }
              note="Lower is better"
            />

            <KPI
              label="Training observations"
              value={number(data.training_observations)}
            />

            <KPI
              label="Forecast horizon"
              value={`${data.forecast_horizon} days`}
              note={`Training ends ${data.training_end}`}
            />
          </div>

          <Panel
            title={`${readable(data.metric)} forecast`}
            subtitle={`${data.city} · Historical observations and projected values`}
          >
            <div className="v2-forecast-chart">
              <ResponsiveContainer
                width="100%"
                height={360}
              >
                <AreaChart data={chartData}>
                  <CartesianGrid
                    stroke="var(--line)"
                    strokeDasharray="3 3"
                    vertical={false}
                  />

                  <XAxis
                    dataKey="date"
                    tick={{ fontSize: 11 }}
                    minTickGap={35}
                  />

                  <YAxis
                    tick={{ fontSize: 11 }}
                    tickFormatter={value =>
                      metricValue(value, data.unit)
                    }
                    width={85}
                  />

                  <Tooltip
                    contentStyle={tooltipStyle}
                    formatter={value =>
                      Array.isArray(value)
                        ? value
                            .map(item =>
                              metricValue(item, data.unit)
                            )
                            .join(" – ")
                        : metricValue(value, data.unit)
                    }
                  />

                  <Legend />

                  <ReferenceLine
                    x={data.training_end}
                    stroke="var(--muted)"
                    strokeDasharray="4 4"
                  />

                  <Area
                    type="linear"
                    dataKey="range"
                    name="Empirical uncertainty range"
                    fill="#e23744"
                    fillOpacity={0.12}
                    stroke="none"
                    isAnimationActive={false}
                  />

                  <Area
                    type="linear"
                    dataKey="actual"
                    name="Historical"
                    stroke="#64748b"
                    strokeWidth={2}
                    fill="transparent"
                    isAnimationActive={false}
                  />

                  <Area
                    type="linear"
                    dataKey="predicted"
                    name="Forecast"
                    stroke="#e23744"
                    strokeWidth={2}
                    strokeDasharray="5 3"
                    fill="transparent"
                    isAnimationActive={false}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>

            <p className="v2-muted">
              The shaded area represents an empirical
              residual-based uncertainty range, not a
              guaranteed prediction interval.
            </p>
          </Panel>

          <Panel
            title="Model comparison"
            subtitle={`${data.backtest_folds} rolling backtest folds · ${data.backtest_horizon}-day validation horizon`}
          >
            <div className="v2-two-columns">
              {data.model_comparison.map(model => (
                <div
                  key={model.method}
                  className={`v2-model-card ${
                    model.method === data.selected_model
                      ? "selected"
                      : ""
                  }`}
                >
                  <h3>{readable(model.method)}</h3>

                  {model.method === data.selected_model && (
                    <span className="v2-badge success">
                      Selected model
                    </span>
                  )}

                  <div className="v2-model-metrics">
                    <div>
                      <p>MAE</p>
                      <strong>
                        {metricValue(model.mae, data.unit)}
                      </strong>
                    </div>

                    <div>
                      <p>RMSE</p>
                      <strong>
                        {metricValue(model.rmse, data.unit)}
                      </strong>
                    </div>

                    <div>
                      <p>WAPE</p>
                      <strong>
                        {model.wape_pct == null
                          ? "—"
                          : `${number(model.wape_pct, 2)}%`}
                      </strong>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </Panel>

          <Panel title="Daily forecast estimates">
            <div className="v2-table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Forecast</th>
                    <th>Lower estimate</th>
                    <th>Upper estimate</th>
                  </tr>
                </thead>

                <tbody>
                  {data.forecast.map(item => (
                    <tr key={item.date}>
                      <td>{item.date}</td>

                      <td>
                        {metricValue(
                          item.predicted,
                          data.unit
                        )}
                      </td>

                      <td>
                        {metricValue(
                          item.lower_estimate,
                          data.unit
                        )}
                      </td>

                      <td>
                        {metricValue(
                          item.upper_estimate,
                          data.unit
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>

          <Limitations items={data.limitations} />
        </>
      )}
    </div>
  );
}

/* =====================================================
   MODULE 3: INVESTIGATION CENTRE
   ===================================================== */

type InvestigationResponse = BaseResponse & {
  metric: Metric;
  unit?: string;
  city?: string;
  event_date?: string;
  comparable_days?: string[];
  comparison?: unknown;
  segments?: unknown;
  event_metrics?: unknown;
  baseline_metrics?: unknown;
  [key: string]: unknown;
};

function asRows(value: unknown): Row[] {
  if (Array.isArray(value)) {
    return value.filter(
      item =>
        item !== null &&
        typeof item === "object" &&
        !Array.isArray(item)
    ) as Row[];
  }

  if (value && typeof value === "object") {
    return Object.entries(
      value as Record<string, unknown>
    ).map(([key, item]) => ({
      metric: readable(key),

      ...(item &&
      typeof item === "object" &&
      !Array.isArray(item)
        ? item as Row
        : { value: item }),
    }));
  }

  return [];
}

export function Investigation({
  initialTarget,
}: {
  initialTarget?: InvestigationTarget;
}) {
  const [metric, setMetric] = useState<Metric>(
    initialTarget?.metric ?? "cancellation_rate"
  );

  const [city, setCity] = useState(
    initialTarget
      ? initialTarget.city ?? ""
      : "Bangalore"
  );

  const [eventDate, setEventDate] = useState(
    initialTarget?.event_date ?? "2026-02-02"
  );

  const [data, setData] =
    useState<InvestigationResponse | null>(null);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function investigate() {
    if (!eventDate) return;

    setBusy(true);
    setError("");
    setData(null);

    try {
      const result =
        await api<InvestigationResponse>(
          "investigate",
          {
            metric,
            city: city.trim() || undefined,
            event_date: eventDate,
          }
        );

      setData(result);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const comparison = asRows(data?.comparison);
  const segments = asRows(data?.segments);

  const metricComparison = comparison.find(
    item =>
      item.metric === "Metric Value" ||
      item.metric === "metric_value" ||
      item.metric === data?.metric
  );

  const observed =
    metricComparison?.observed_value ??
    metricComparison?.observed ??
    metricComparison?.event_value;

  const baseline =
    metricComparison?.baseline_value ??
    metricComparison?.baseline ??
    metricComparison?.baseline_mean;

  const deviation =
    metricComparison?.relative_deviation_pct ??
    metricComparison?.deviation_pct ??
    metricComparison?.relative_change_pct;

  return (
    <div className="v2-content">
      <Heading
        title="Investigation centre"
        description="Examine historical anomalies, compare business baselines and explore contributing segments."
      />

      <div className="v2-notice">
        Investigations identify measurable differences
        and possible areas to examine. They do not
        establish causal explanations.
      </div>

      <Panel title="Investigation configuration">
        <div className="v2-controls">
          <MetricField
            metric={metric}
            onChange={setMetric}
          />

          <CityField city={city} onChange={setCity} />

          <div className="v2-field">
            <label>Event date</label>

            <input
              type="date"
              value={eventDate}
              min="2024-01-01"
              max="2026-06-30"
              onChange={event =>
                setEventDate(event.target.value)
              }
            />
          </div>

          <button
            className="v2-primary-button"
            disabled={busy || !eventDate}
            onClick={() => void investigate()}
          >
            <Search size={16} />
            {busy ? "Investigating..." : "Run investigation"}
          </button>
        </div>
      </Panel>

      {busy && (
        <Loading text="Comparing historical event-day evidence..." />
      )}

      {error && (
        <ErrorState
          message={error}
          retry={() => void investigate()}
        />
      )}

      {!data && !busy && !error && (
        <div className="v2-empty">
          <Search size={36} />
          <h3>Investigate a business event</h3>
          <p>
            Compare a selected date with preceding
            matching weekdays and examine cuisine-level
            performance.
          </p>
        </div>
      )}

      {data && (
        <>
          <PartialNotice status={data.status} />

          <div className="v2-investigation-summary">
            <h3>
              {readable(data.metric)} investigation
            </h3>

            <p>
              {data.city || "All cities"}
              {" · "}
              {data.event_date || eventDate}
            </p>

            <p>
              Baseline: preceding comparable weekdays.
              Segment results describe event-day
              performance, not proven causes.
            </p>
          </div>

          {metricComparison && (
            <div className="v2-comparison-grid">
              <div className="v2-comparison-card">
                <span>Event-day value</span>

                <strong>
                  {metricValue(
                    observed,
                    data.unit ?? ""
                  )}
                </strong>
              </div>

              <div className="v2-comparison-card">
                <span>Comparable baseline</span>

                <strong>
                  {metricValue(
                    baseline,
                    data.unit ?? ""
                  )}
                </strong>
              </div>

              <div className="v2-comparison-card">
                <span>Relative change</span>

                <strong>{signed(deviation)}%</strong>
              </div>
            </div>
          )}

          <Panel title="Comparable historical dates">
            {data.comparable_days?.length ? (
              <div className="v2-alert-actions">
                {data.comparable_days.map(date => (
                  <span
                    key={date}
                    className="v2-badge neutral"
                  >
                    <Clock size={12} />
                    {date}
                  </span>
                ))}
              </div>
            ) : (
              <p className="v2-muted">
                No comparable dates supplied.
              </p>
            )}
          </Panel>

          <Panel title="Business metric comparison">
            <DataGrid rows={comparison} />
          </Panel>

          {!!segments.length && (
            <Panel
              title="Cuisine-level performance"
              subtitle="Event-day segment observations"
            >
              <DataGrid rows={segments} />
            </Panel>
          )}

          <details className="v2-evidence">
            <summary>Complete investigation evidence</summary>

            <pre>{JSON.stringify(data, null, 2)}</pre>
          </details>

          <Limitations items={data.limitations} />
        </>
      )}
    </div>
  );
}

/* =====================================================
   MODULE 4: DATA SOURCES
   ===================================================== */

type BusinessSource = {
  source_id: string;
  type: string;
  warehouse: string;
  total_orders: number;
  earliest_date: string;
  latest_date: string;
  freshness?: string;
  last_ingestion?: string;
  query_tool: string;
  continuous_ingestion_verified: boolean;
};

type SourcesResponse = BaseResponse & {
  source_count: number;
  sources: BusinessSource[];

  external_sources: {
    source_id: string;
    type: string;
    query_tool: string;
    retrieval: string;
  }[];
};

type FreshnessResponse = BaseResponse & {
  business_data: {
    earliest_date: string;
    latest_date: string;
    total_orders: number;
    age_days: number;
    freshness: string;
    continuous_ingestion_verified: boolean;
  };

  customer_intelligence: {
    total_reviews: number;
    enriched_review_records: number;
    enrichment_coverage_pct: number;
    review_date_available: boolean;
  };

  checked_at: string;
  data_version: string;
};

type ToolsResponse = BaseResponse & {
  total_tools: number;

  tools: {
    type: string;
    function: {
      name: string;
      description: string;
      parameters: unknown;
    };
  }[];
};

type IncomingResponse = BaseResponse & {
  source: string;
  data_kind: string;
  is_demo: boolean;
  metrics: Row;
  city_breakdown: Row[];
  daily_trend: Row[];
  continuous_ingestion_verified: boolean;
};

function SourceRow({
  label,
  value,
}: {
  label: string;
  value: unknown;
}) {
  return (
    <div className="v2-source-row">
      <span>{label}</span>
      <strong>{String(value ?? "—")}</strong>
    </div>
  );
}

export function DataSources() {
  const [sources, setSources] =
    useState<SourcesResponse | null>(null);

  const [freshness, setFreshness] =
    useState<FreshnessResponse | null>(null);

  const [tools, setTools] =
    useState<ToolsResponse | null>(null);

  const [incoming, setIncoming] =
    useState<IncomingResponse | null>(null);

  const [loading, setLoading] = useState(true);
  const [incomingBusy, setIncomingBusy] =
    useState(false);

  const [error, setError] = useState("");
  const [incomingError, setIncomingError] =
    useState("");

  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
  let active = true;

  async function load() {
    setLoading(true);
    setError("");

    const failures: string[] = [];

    try {
      try {
        const result =
          await managedRequest<SourcesResponse>(
            "sources"
          );

        if (active) {
          setSources(result);
        }
      } catch (err) {
        failures.push(
          `Sources: ${errorMessage(err)}`
        );
      }

      if (!active) return;

      try {
        const result =
          await managedRequest<FreshnessResponse>(
            "freshness"
          );

        if (active) {
          setFreshness(result);
        }
      } catch (err) {
        failures.push(
          `Freshness: ${errorMessage(err)}`
        );
      }

      if (!active) return;

      try {
        const result =
          await managedRequest<ToolsResponse>(
            "tools"
          );

        if (active) {
          setTools(result);
        }
      } catch (err) {
        failures.push(
          `Tools: ${errorMessage(err)}`
        );
      }

      if (active && failures.length > 0) {
        setError(failures.join(" | "));
      }

    } finally {
      if (active) {
        setLoading(false);
      }
    }
  }

  void load();

  return () => {
    active = false;
  };

}, [refresh]);

  async function analyzeDemo(source: string) {
    setIncomingBusy(true);
    setIncomingError("");
    setIncoming(null);

    try {
      const result = await api<IncomingResponse>(
        "incoming",
        {
          source,
          data_kind: "demo",
        }
      );

      setIncoming(result);
    } catch (err) {
      setIncomingError(errorMessage(err));
    } finally {
      setIncomingBusy(false);
    }
  }

  function refreshSources() {
  invalidateRequestCache("sources");
  invalidateRequestCache("freshness");
  invalidateRequestCache("tools");

  setRefresh(value => value + 1);
}

if (
  loading &&
  (!sources || !freshness || !tools)
) {
  return (
    <Loading
      variant="sources"
      text="Connecting to analytical data sources"
    />
  );
}

  if (!sources || !freshness || !tools) {
    return (
      <ErrorState
        message={error || "Data sources unavailable"}
        retry={refreshSources}
      />
    );
  }

  const business = freshness.business_data;
  const reviews = freshness.customer_intelligence;

  return (
    <div className="v2-content">
      <Heading
        title="Data sources"
        description="Understand data provenance, freshness, coverage and available intelligence capabilities."
        action={
          <button
  className="v2-button"
  onClick={refreshSources}
  disabled={loading}
>
  <RefreshCw
    size={15}
    className={loading ? "studio-spin" : ""}
  />

  {loading ? "Refreshing..." : "Refresh"}
</button>
        }
      />

      {error && (
  <div
    className="v2-notice"
    role="status"
  >
    Some information could not be refreshed.
    Previously loaded data is retained where available.

    <details>
      <summary>Technical details</summary>
      <p>{error}</p>
    </details>
  </div>
)}

<PartialNotice status={sources.status} />

      <div className="v2-notice">
        Historical transactions, demonstration feeds
        and external weather data are separate sources.
        Continuous business ingestion is not verified.
      </div>

      <div className="v2-kpi-grid">
        <KPI
          label="Business data sources"
          value={sources.source_count}
        />

        <KPI
          label="Historical orders"
          value={number(business.total_orders)}
        />

        <KPI
          label="Historical data age"
          value={`${business.age_days} days`}
          note={`Latest event: ${business.latest_date}`}
        />

        <KPI
          label="Intelligence tools"
          value={tools.total_tools}
        />
      </div>

      <Panel title="Business data sources">
        <div className="v2-source-grid">
          {sources.sources.map(source => (
            <article
              className="v2-source-card"
              key={`${source.source_id}-${source.type}`}
            >
              <div className="v2-source-header">
                <div className="v2-source-icon">
                  <Database size={20} />
                </div>

                <div>
                  <h3>{readable(source.source_id)}</h3>

                  <span
                    className={`v2-badge ${
                      source.type === "demo"
                        ? "warning"
                        : "historical"
                    }`}
                  >
                    {readable(source.type)}
                  </span>
                </div>
              </div>

              <div className="v2-source-details">
                <SourceRow
                  label="Warehouse"
                  value={source.warehouse}
                />

                <SourceRow
                  label="Total orders"
                  value={number(source.total_orders)}
                />

                <SourceRow
                  label="Earliest event"
                  value={source.earliest_date}
                />

                <SourceRow
                  label="Latest event"
                  value={source.latest_date}
                />

                <SourceRow
                  label="Continuous ingestion"
                  value={
                    source.continuous_ingestion_verified
                      ? "Verified"
                      : "Not verified"
                  }
                />

                <SourceRow
                  label="Query tool"
                  value={source.query_tool}
                />
              </div>

              {source.type === "demo" && (
                <div className="v2-alert-actions">
                  <button
                    className="v2-primary-button"
                    disabled={incomingBusy}
                    onClick={() =>
                      void analyzeDemo(source.source_id)
                    }
                  >
                    Analyse demo feed
                    <ArrowRight size={15} />
                  </button>
                </div>
              )}
            </article>
          ))}
        </div>
      </Panel>

      {incomingBusy && (
        <Loading text="Analysing incoming demo data..." />
      )}

      {incomingError && (
        <ErrorState message={incomingError} />
      )}

      {incoming && (
        <Panel
          title="Incoming feed analytics"
          subtitle={`${incoming.source} · Demonstration data`}
        >
          <div className="v2-notice">
            These records are synthetic demonstration
            transactions, not actual Zomato orders.
          </div>

          <div className="v2-kpi-grid">
            <KPI
              label="Total orders"
              value={number(
                incoming.metrics.total_orders
              )}
            />

            <KPI
              label="Delivered revenue"
              value={currency(
                incoming.metrics.revenue
              )}
            />

            <KPI
              label="Average order value"
              value={currency(incoming.metrics.aov)}
            />

            <KPI
              label="Cancellation rate"
              value={`${number(
                incoming.metrics.cancellation_rate_pct,
                2
              )}%`}
            />
          </div>

          <ResponsiveContainer
            width="100%"
            height={280}
          >
            <BarChart
              data={incoming.city_breakdown.map(row => ({
                ...row,
                revenue: Number(row.revenue),
              }))}
            >
              <CartesianGrid
                stroke="var(--line)"
                strokeDasharray="3 3"
                vertical={false}
              />

              <XAxis
                dataKey="city"
                tick={{ fontSize: 11 }}
              />

              <YAxis tick={{ fontSize: 11 }} />

              <Tooltip
                contentStyle={tooltipStyle}
                formatter={value => currency(value)}
              />

              <Bar
                dataKey="revenue"
                name="Demo revenue"
                fill="#e23744"
                radius={[5, 5, 0, 0]}
                isAnimationActive={false}
              />
            </BarChart>
          </ResponsiveContainer>

          <DataGrid rows={incoming.city_breakdown} />

          <Limitations items={incoming.limitations} />
        </Panel>
      )}

      <Panel
        title="External intelligence"
        subtitle="Weather information retrieved on demand"
      >
        <div className="v2-source-grid">
          {sources.external_sources.map(source => (
            <article
              className="v2-source-card"
              key={source.source_id}
            >
              <div className="v2-source-header">
                <div className="v2-source-icon">
                  <CloudSun size={22} />
                </div>

                <div>
                  <h3>{readable(source.source_id)}</h3>

                  <span className="v2-badge info">
                    {readable(source.type)}
                  </span>
                </div>
              </div>

              <div className="v2-source-details">
                <SourceRow
                  label="Retrieval"
                  value={readable(source.retrieval)}
                />

                <SourceRow
                  label="Intelligence tool"
                  value={source.query_tool}
                />

                <SourceRow
                  label="Availability"
                  value="Configured; not health-checked"
                />
              </div>
            </article>
          ))}
        </div>
      </Panel>

      <Panel title="Customer intelligence coverage">
        <div className="v2-kpi-grid">
          <KPI
            label="Total reviews"
            value={number(reviews.total_reviews)}
          />

          <KPI
            label="LLM-enriched reviews"
            value={number(
              reviews.enriched_review_records
            )}
          />

          <KPI
            label="Enrichment coverage"
            value={`${number(
              reviews.enrichment_coverage_pct,
              4
            )}%`}
          />

          <KPI
            label="Review dates"
            value={
              reviews.review_date_available
                ? "Available"
                : "Unavailable"
            }
          />
        </div>

        <div className="v2-progress">
          <div
            style={{
              width: `${Math.min(
                100,
                Math.max(
                  0,
                  reviews.enrichment_coverage_pct
                )
              )}%`,
            }}
          />
        </div>

        <p className="v2-muted">
          Semantic retrieval and LLM enrichment are
          different processes. Low enrichment coverage
          does not represent the semantic search index
          coverage.
        </p>
      </Panel>

      <Panel
        title="Intelligence tool catalogue"
        subtitle={`${tools.total_tools} registered analytical capabilities`}
      >
        <div className="v2-tool-list">
          {tools.tools.map(tool => (
            <div
              className="v2-tool-card"
              key={tool.function.name}
            >
              <div className="v2-alert-actions">
                <Layers size={15} />
                <h3>{tool.function.name}</h3>
              </div>

              <p>{tool.function.description}</p>

              <details className="v2-evidence">
                <summary>Tool parameters</summary>

                <pre>
                  {JSON.stringify(
                    tool.function.parameters,
                    null,
                    2
                  )}
                </pre>
              </details>
            </div>
          ))}
        </div>
      </Panel>

      <p className="v2-muted">
        Last checked:{" "}
        {new Date(freshness.checked_at).toLocaleString()}
      </p>

      <Limitations items={sources.limitations} />
      <Limitations items={freshness.limitations} />
    </div>
  );
}
