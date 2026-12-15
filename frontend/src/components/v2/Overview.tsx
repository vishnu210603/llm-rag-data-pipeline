"use client";

import { useEffect, useMemo, useState } from "react";

import {
  RefreshCw,
  Database,
  ArrowUpRight,
  ArrowDownRight,
  Download,
  Search,
  Activity,
  ShoppingBag,
  Wallet,
  Clock,
  Layers,
  Info,
} from "lucide-react";

import {
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

import { v2Api } from "@/lib/v2-api";

import type {
  V2Overview,
  DailyPerformance,
} from "@/lib/v2-types";

import {
  Loading,
  ErrorState,
  Limitations,
  currency,
  number,
} from "./Shared";

type TrendMetric =
  | "revenue"
  | "total_orders"
  | "cancellation_rate_pct";

type CitySort =
  | "revenue"
  | "total_orders"
  | "cancellation_rate_pct"
  | "city";

const METRIC_CONFIG = {
  revenue: {
    label: "Delivered revenue",
    color: "#635bff",
    format: currency,
  },
  total_orders: {
    label: "Total orders",
    color: "#0891b2",
    format: (v: unknown) => number(v),
  },
  cancellation_rate_pct: {
    label: "Cancellation rate",
    color: "#d97706",
    format: (v: unknown) =>
      v == null ? "—" : `${number(v, 2)}%`,
  },
};

function aggregate(
  rows: DailyPerformance[],
  metric: TrendMetric
): number | null {
  if (!rows.length) return null;

  if (metric === "cancellation_rate_pct") {
    const valid = rows.filter(
      r => r.cancellation_rate_pct != null
    );

    const orders = valid.reduce(
      (sum, r) => sum + Number(r.total_orders),
      0
    );

    if (!orders || valid.length !== rows.length) {
      return null;
    }

    return valid.reduce(
      (sum, r) =>
        sum +
        Number(r.cancellation_rate_pct) *
          Number(r.total_orders),
      0
    ) / orders;
  }

  return rows.reduce(
    (sum, r) => sum + Number(r[metric]),
    0
  );
}

function shiftDate(date: string, days: number) {
  const d = new Date(`${date}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}

function formatDate(date: string) {
  return new Date(
    `${date}T00:00:00Z`
  ).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

function csvCell(value: unknown) {
  let text = String(value ?? "");

  if (/^[\s]*[=+\-@]/.test(text)) {
    text = "'" + text;
  }

  return `"${text.replaceAll('"', '""')}"`;
}

function exportCSV(
  rows: Record<string, unknown>[],
  filename: string
) {
  if (!rows.length) return;

  const columns = Object.keys(rows[0]);

  const csv = [
    columns.map(csvCell).join(","),
    ...rows.map(row =>
      columns.map(key => csvCell(row[key])).join(",")
    ),
  ].join("\n");

  const blob = new Blob(
    ["\uFEFF", csv],
    { type: "text/csv;charset=utf-8;" }
  );

  const url = URL.createObjectURL(blob);

  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;

  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();

  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export default function Overview() {
  const [data, setData] =
    useState<V2Overview | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);

  const [metric, setMetric] =
    useState<TrendMetric>("revenue");

  const [period, setPeriod] = useState(30);

  const [search, setSearch] = useState("");

  const [sortBy, setSortBy] =
    useState<CitySort>("revenue");

  const [ascending, setAscending] =
    useState(false);

  useEffect(() => {
    let active = true;

    async function load() {
      setLoading(true);
      setError("");

      try {
        const result = await v2Api.overview();

        if (result.status !== "success") {
          throw new Error(
            result.reason || "Overview unavailable"
          );
        }

        if (active) setData(result);
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load overview"
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    void load();

    return () => {
      active = false;
    };
  }, [refresh]);

  const allTrend = useMemo(
    () =>
      [...(data?.daily_trend ?? [])].sort(
        (a, b) =>
          a.order_date.localeCompare(b.order_date)
      ),
    [data]
  );

  const latest =
    allTrend[allTrend.length - 1]?.order_date;

  const start = latest
    ? shiftDate(latest, -(period - 1))
    : "";

  const previousStart = start
    ? shiftDate(start, -period)
    : "";

  const currentRows = allTrend.filter(
    row =>
      row.order_date >= start &&
      row.order_date <= latest
  );

  const previousRows = allTrend.filter(
    row =>
      row.order_date >= previousStart &&
      row.order_date < start
  );

  const currentValue = aggregate(
    currentRows,
    metric
  );

  const previousValue = aggregate(
    previousRows,
    metric
  );

  const comparisonAvailable =
    currentRows.length === period &&
    previousRows.length === period &&
    currentValue !== null &&
    previousValue !== null &&
    previousValue !== 0;

  const change =
    comparisonAvailable &&
    currentValue !== null &&
    previousValue !== null
      ? metric === "cancellation_rate_pct"
        ? currentValue - previousValue
        : (
            (currentValue - previousValue) /
            previousValue
          ) * 100
      : null;

  const config = METRIC_CONFIG[metric];

  const cities = useMemo(() => {
    const rows = (data?.top_cities ?? [])
      .filter(city =>
        city.city
          .toLowerCase()
          .includes(search.trim().toLowerCase())
      );

    return [...rows].sort((a, b) => {
      const av = a[sortBy];
      const bv = b[sortBy];

      if (av == null) return bv == null ? 0 : 1;
      if (bv == null) return -1;

      const result =
        sortBy === "city"
          ? String(av).localeCompare(String(bv))
          : Number(av) - Number(bv);

      return ascending ? result : -result;
    });
  }, [data, search, sortBy, ascending]);

  function sort(column: CitySort) {
    if (sortBy === column) {
      setAscending(value => !value);
    } else {
      setSortBy(column);
      setAscending(column === "city");
    }
  }

  function sortIndicator(column: CitySort) {
    return sortBy === column
      ? ascending ? " ↑" : " ↓"
      : "";
  }

  if (loading) {
    return <Loading text="Loading business overview..." />;
  }

  if (error || !data) {
    return (
      <ErrorState
        message={error || "Overview unavailable"}
        retry={() => setRefresh(n => n + 1)}
      />
    );
  }

  const m = data.metrics;

  const rankedCities = [...data.top_cities].sort(
    (a, b) => Number(b.revenue) - Number(a.revenue)
  );

  const topRevenue = rankedCities.reduce(
    (sum, row) => sum + Number(row.revenue),
    0
  );

  const totalRevenue = Number(m.revenue);

  const contribution = totalRevenue > 0
    ? topRevenue / totalRevenue * 100
    : null;

  const deliveryRate = m.total_orders > 0
    ? m.delivered_orders / m.total_orders * 100
    : null;

  const chartData = currentRows.map(row => ({
    date: row.order_date,
    value:
      row[metric] == null
        ? null
        : Number(row[metric]),
  }));

  const kpis = [
    {
      label: "Delivered revenue",
      value: currency(m.revenue),
      note: "Delivered orders only",
      icon: Wallet,
    },
    {
      label: "Total orders",
      value: number(m.total_orders),
      note: "All order statuses",
      icon: ShoppingBag,
    },
    {
      label: "Average order value",
      value: currency(m.aov),
      note: "Per delivered order",
      icon: Activity,
    },
    {
      label: "Cancellation rate",
      value: m.cancellation_rate_pct == null
        ? "—"
        : `${number(m.cancellation_rate_pct, 2)}%`,
      note: `${number(m.cancelled_orders)} cancelled`,
      icon: Info,
    },
  ];

  return (
    <div className="v2-content al-overview">

      <div className="al-page-heading">
        <div>
          <div className="al-eyebrow">
            ANALYTICS / OVERVIEW
          </div>

          <h1>Business overview</h1>

          <p>
            Explore performance, operational patterns
            and geographic revenue distribution.
          </p>
        </div>

        <button
          className="al-button"
          onClick={() => setRefresh(n => n + 1)}
        >
          <RefreshCw size={15} />
          Refresh data
        </button>
      </div>

      <div className="al-snapshot">
        <div className="al-snapshot-icon">
          <Database size={19} />
        </div>

        <div>
          <strong>Historical analytical workspace</strong>

          <p>
            {formatDate(m.earliest_date)}
            {" — "}
            {formatDate(m.latest_date)}
            {" · "}
            {number(m.total_orders)} order records
          </p>
        </div>

        <span className="al-tag">
          Fixed dataset
        </span>
      </div>

      <div className="al-section-label">
        <h2>Business performance</h2>
        <span>Entire historical dataset</span>
      </div>

      <div className="al-kpi-grid">
        {kpis.map(({ label, value, note, icon: Icon }) => (
          <article className="al-kpi" key={label}>
            <div className="al-kpi-header">
              <span>{label}</span>
              <Icon size={17} />
            </div>

            <strong>{value}</strong>

            <small>{note}</small>
          </article>
        ))}
      </div>

      <section className="al-panel">

        <div className="al-panel-header">
          <div>
            <h2>Performance explorer</h2>
            <p>
              Explore the latest available historical
              observations.
            </p>
          </div>

          <div className="al-segmented">
            {[7, 30, 60, 90].map(days => (
              <button
                key={days}
                aria-pressed={period === days}
                className={period === days ? "active" : ""}
                onClick={() => setPeriod(days)}
              >
                {days}D
              </button>
            ))}
          </div>
        </div>

        <div className="al-metric-tabs">
          {(Object.keys(METRIC_CONFIG) as TrendMetric[])
            .map(key => (
              <button
                key={key}
                aria-pressed={metric === key}
                className={metric === key ? "active" : ""}
                onClick={() => setMetric(key)}
              >
                {METRIC_CONFIG[key].label}
              </button>
            ))}
        </div>

        <div className="al-chart-summary">
          <div>
            <span>{config.label}</span>
            <strong>{config.format(currentValue)}</strong>

            <small>
              {start && latest
                ? `${formatDate(start)} — ${formatDate(latest)}`
                : "No observations"}
            </small>
          </div>

          {change !== null ? (
            <div className="al-comparison">
              <span
                className={
                  change === 0
                    ? "neutral"
                    : (
                        metric === "cancellation_rate_pct"
                          ? change < 0
                          : change > 0
                      )
                    ? "positive"
                    : "negative"
                }
              >
                {change > 0
                  ? <ArrowUpRight size={15} />
                  : change < 0
                  ? <ArrowDownRight size={15} />
                  : null}

                {change > 0 ? "+" : ""}
                {number(change, 2)}
                {metric === "cancellation_rate_pct"
                  ? " pp"
                  : "%"}
              </span>

              <small>vs. preceding {period} days</small>
            </div>
          ) : (
            <small className="al-muted">
              Comparable prior period unavailable
            </small>
          )}
        </div>

        <div className="al-chart">
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart
              data={chartData}
              margin={{
                top: 15,
                right: 15,
                bottom: 5,
                left: 5,
              }}
            >
              <defs>
                <linearGradient
                  id="alOverviewGradient"
                  x1="0"
                  y1="0"
                  x2="0"
                  y2="1"
                >
                  <stop
                    offset="0%"
                    stopColor={config.color}
                    stopOpacity={0.18}
                  />

                  <stop
                    offset="100%"
                    stopColor={config.color}
                    stopOpacity={0.01}
                  />
                </linearGradient>
              </defs>

              <CartesianGrid
                vertical={false}
                stroke="var(--al-border)"
                strokeDasharray="4 4"
              />

              <XAxis
                dataKey="date"
                tickFormatter={v => v.slice(5)}
                tick={{
                  fontSize: 11,
                  fill: "var(--al-muted)",
                }}
                axisLine={false}
                tickLine={false}
                minTickGap={35}
              />

              <YAxis
                width={75}
                tickFormatter={v => config.format(v)}
                tick={{
                  fontSize: 11,
                  fill: "var(--al-muted)",
                }}
                axisLine={false}
                tickLine={false}
              />

              <Tooltip
                contentStyle={{
                  background: "var(--al-surface)",
                  border: "1px solid var(--al-border)",
                  borderRadius: 10,
                  color: "var(--al-text)",
                }}
                labelFormatter={v => formatDate(String(v))}
                formatter={value => [
                  config.format(value),
                  config.label,
                ]}
              />

              <Area
                type="linear"
                dataKey="value"
                stroke={config.color}
                strokeWidth={2}
                fill="url(#alOverviewGradient)"
                connectNulls={false}
                isAnimationActive={false}
                activeDot={{ r: 5 }}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="al-panel-footer">
          <span>
            {currentRows.length} daily observations
            {" · "}
            Historical warehouse
          </span>

          <button
            className="al-text-button"
            onClick={() =>
              exportCSV(
                currentRows.map(row => ({ ...row })),
                `analytica-trend-${period}d.csv`
              )
            }
          >
            <Download size={14} />
            Export data
          </button>
        </div>
      </section>

      <div className="al-section-label">
        <h2>Operational intelligence</h2>
        <span>Lifetime metrics</span>
      </div>

      <div className="al-kpi-grid">
        {[
          {
            label: "Delivery success rate",
            value: deliveryRate == null
              ? "—"
              : `${number(deliveryRate, 2)}%`,
            note: `${number(m.delivered_orders)} delivered`,
            icon: Activity,
          },
          {
            label: "Average delivery time",
            value: m.avg_delivery_minutes == null
              ? "—"
              : `${number(m.avg_delivery_minutes, 2)} min`,
            note: "Delivered orders",
            icon: Clock,
          },
          {
            label: "Customer reviews",
            value: number(m.total_reviews),
            note: "Review corpus",
            icon: Layers,
          },
          {
            label: "Restaurants",
            value: number(m.total_restaurants),
            note: "Restaurant catalogue",
            icon: Database,
          },
        ].map(({ label, value, note, icon: Icon }) => (
          <article className="al-kpi" key={label}>
            <div className="al-kpi-header">
              <span>{label}</span>
              <Icon size={17} />
            </div>
            <strong>{value}</strong>
            <small>{note}</small>
          </article>
        ))}
      </div>

      <div className="al-geography">

        <section className="al-panel">
          <div className="al-panel-header">
            <div>
              <h2>Revenue concentration</h2>
              <p>Leading cities in the historical dataset</p>
            </div>
          </div>

          <div className="al-concentration">
            <strong>
              {contribution == null
                ? "—"
                : `${number(contribution, 1)}%`}
            </strong>

            <span>
              Revenue generated by the top{" "}
              {rankedCities.length} returned cities
            </span>
          </div>

          <div className="al-city-bars">
            {rankedCities.slice(0, 10).map(city => (
              <div className="al-city-bar" key={city.city}>
                <div>
                  <span>{city.city}</span>
                  <strong>{currency(city.revenue)}</strong>
                </div>

                <div className="al-bar-track">
                  <div
                    className="al-bar-fill"
                    style={{
                      width: `${
                        Number(rankedCities[0]?.revenue) > 0
                          ? Math.max(
                              0,
                              Math.min(
                                100,
                                Number(city.revenue) /
                                  Number(rankedCities[0].revenue) *
                                  100
                              )
                            )
                          : 0
                      }%`,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="al-panel">
          <div className="al-panel-header">
            <div>
              <h2>City performance</h2>
              <p>Compare the returned top cities</p>
            </div>

            <button
              className="al-button"
              disabled={!cities.length}
              onClick={() =>
                exportCSV(
                  cities.map(city => ({ ...city })),
                  "analytica-city-performance.csv"
                )
              }
            >
              <Download size={15} />
              CSV
            </button>
          </div>

          <div className="al-search">
            <Search size={16} />

            <input
              aria-label="Search top cities"
              placeholder="Search top cities..."
              value={search}
              onChange={e => setSearch(e.target.value)}
            />
          </div>

          <div className="al-table-wrap">
            <table className="al-table">
              <thead>
                <tr>
                  <th>
                    <button onClick={() => sort("city")}>
                      City{sortIndicator("city")}
                    </button>
                  </th>

                  <th>
                    <button onClick={() => sort("revenue")}>
                      Revenue{sortIndicator("revenue")}
                    </button>
                  </th>

                  <th>
                    <button onClick={() => sort("total_orders")}>
                      Orders{sortIndicator("total_orders")}
                    </button>
                  </th>

                  <th>
                    <button
                      onClick={() => sort("cancellation_rate_pct")}
                    >
                      Cancel %{sortIndicator("cancellation_rate_pct")}
                    </button>
                  </th>
                </tr>
              </thead>

              <tbody>
                {cities.map(city => (
                  <tr key={city.city}>
                    <td>{city.city}</td>
                    <td>{currency(city.revenue)}</td>
                    <td>{number(city.total_orders)}</td>
                    <td>
                      {city.cancellation_rate_pct == null
                        ? "—"
                        : `${number(city.cancellation_rate_pct, 2)}%`}
                    </td>
                  </tr>
                ))}

                {!cities.length && (
                  <tr>
                    <td colSpan={4}>
                      No matching cities.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <div className="al-panel-footer">
            <span>
              {cities.length} of {data.top_cities.length} cities
            </span>
          </div>
        </section>
      </div>

      <section className="al-methodology">
        <Info size={20} />

        <div>
          <h3>Understanding this workspace</h3>

          <p>
            Analytica Lab is an experimental intelligence
            environment built on a fixed historical
            food-delivery dataset. Metrics are computed
            from the analytical warehouse, not a live
            commercial transaction feed.
          </p>

          <p>
            Trend filters affect the performance explorer.
            Lifetime metrics and city rankings retain their
            original dataset scope. Cancellation rates
            across periods are weighted by order volume.
          </p>

          <Limitations items={data.limitations} />
        </div>
      </section>

      <div className="al-source-footer">
        <span>
          <Database size={14} />
          {data.database} · {data.source}
        </span>

        <span>
          Query time: {
            data.total_seconds == null
              ? "—"
              : `${number(data.total_seconds, 3)}s`
          }
        </span>
      </div>
    </div>
  );
}