
"use client";

import {
  Sun,
  Moon,
  Cloud,
  CloudSun,
  CloudMoon,
  CloudRain,
  CloudDrizzle,
  CloudLightning,
  CloudSnow,
  CloudFog,
  Droplets,
  Wind,
  Thermometer,
  Umbrella,
  Sunrise,
  Sunset,
  MapPin,
  Clock,
  Info,
  Activity,
  CalendarDays,
} from "lucide-react";

import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ReferenceLine,
} from "recharts";

import type { Evidence } from "@/lib/v2-types";

type Data = Record<string, unknown>;

function obj(value: unknown): Data {
  return value &&
    typeof value === "object" &&
    !Array.isArray(value)
    ? (value as Data)
    : {};
}

function arr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function num(value: unknown): number | null {
  if (
    value === null ||
    value === undefined ||
    value === "" ||
    typeof value === "boolean"
  ) {
    return null;
  }

  const result = Number(value);

  return Number.isFinite(result) ? result : null;
}

function fmt(
  value: unknown,
  suffix = "",
  digits = 1
) {
  const n = num(value);

  if (n === null) return "\u2014";

  return (
    n.toLocaleString("en-IN", {
      maximumFractionDigits: digits,
    }) + suffix
  );
}

function signed(value: unknown, unit = "") {
  const n = num(value);

  if (n === null) return "\u2014";

  return `${n > 0 ? "+" : ""}${fmt(n, unit, 2)}`;
}

function dateLabel(value: unknown) {
  if (!value) return "\u2014";

  const date = new Date(`${String(value).slice(0, 10)}T12:00:00`);

  if (Number.isNaN(date.getTime())) {
    return String(value);
  }

  return date.toLocaleDateString("en-IN", {
    weekday: "short",
    day: "numeric",
    month: "short",
  });
}

function timestamp(value: unknown) {
  if (!value) return "Retrieval time unavailable";

  const date = new Date(String(value));

  if (Number.isNaN(date.getTime())) {
    return String(value);
  }

  return date.toLocaleString("en-IN", {
    timeZone: "Asia/Kolkata",
    dateStyle: "medium",
    timeStyle: "short",
  }) + " IST";
}

function timeLabel(value: unknown) {
  if (typeof value !== "string") return "\u2014";

  return value.includes("T")
    ? value.split("T")[1].slice(0, 5)
    : value;
}

function condition(code: unknown, isDay: unknown = 1) {
  const n = num(code);
  const night = num(isDay) === 0;

  if (n === null) {
    return { label: "Conditions unavailable", Icon: Cloud };
  }

  if (n === 0) {
    return {
      label: night ? "Clear night" : "Clear sky",
      Icon: night ? Moon : Sun,
    };
  }

  if (n === 1 || n === 2) {
    return {
      label: n === 1 ? "Mainly clear" : "Partly cloudy",
      Icon: night ? CloudMoon : CloudSun,
    };
  }

  if (n === 3) {
    return { label: "Overcast", Icon: Cloud };
  }

  if (n === 45 || n === 48) {
    return { label: "Fog", Icon: CloudFog };
  }

  if ([51, 53, 55, 56, 57].includes(n)) {
    return { label: "Drizzle", Icon: CloudDrizzle };
  }

  if ([61, 63, 65, 66, 67, 80, 81, 82].includes(n)) {
    return { label: "Rain", Icon: CloudRain };
  }

  if ([71, 73, 75, 77, 85, 86].includes(n)) {
    return { label: "Snow", Icon: CloudSnow };
  }

  if ([95, 96, 99].includes(n)) {
    return { label: "Thunderstorm", Icon: CloudLightning };
  }

  return { label: "Unknown conditions", Icon: Cloud };
}

function WeatherFooter({
  evidence,
  children,
}: {
  evidence: Evidence;
  children?: React.ReactNode;
}) {
  return (
    <footer className="wx-footer">
      <div>
        <Info size={13} />
        <span>
          Source: Open-Meteo
          {evidence.source_id
            ? ` | ${evidence.source_id}`
            : ""}
        </span>
      </div>

      {children && (
        <p>{children}</p>
      )}
    </footer>
  );
}

function WeatherHeader({
  title,
  subtitle,
}: {
  title: string;
  subtitle: string;
}) {
  return (
    <div className="wx-header">
      <div className="wx-header-icon">
        <CloudSun size={19} />
      </div>

      <div>
        <span className="wx-eyebrow">
          EXTERNAL INTELLIGENCE
        </span>
        <h3>{title}</h3>
        <p>{subtitle}</p>
      </div>
    </div>
  );
}

export default function WeatherResult({
  evidence,
}: {
  evidence: Evidence;
}) {
  const location = obj(evidence.location);
  const current = obj(evidence.current);
  const forecast = obj(evidence.forecast);
  const units = obj(evidence.current_units);
  const dailyUnits = obj(evidence.forecast_units);

  const weather = condition(
    current.weather_code,
    current.is_day
  );

  const WeatherIcon = weather.Icon;

  const dates = arr(forecast.time);

  const days = dates.map((date, index) => ({
    date: String(date),
    high: arr(forecast.temperature_2m_max)[index],
    low: arr(forecast.temperature_2m_min)[index],
    rain: arr(forecast.precipitation_probability_max)[index],
    rainfall: arr(forecast.precipitation_sum)[index],
    code: arr(forecast.weather_code)[index],
    sunrise: arr(forecast.sunrise)[index],
    sunset: arr(forecast.sunset)[index],
  }));

  const stats = [
    {
      label: "Feels like",
      value: fmt(
        current.apparent_temperature,
        String(units.apparent_temperature ?? "\u00b0C")
      ),
      Icon: Thermometer,
    },
    {
      label: "Humidity",
      value: fmt(current.relative_humidity_2m, "%", 0),
      Icon: Droplets,
    },
    {
      label: "Wind speed",
      value: fmt(
        current.wind_speed_10m,
        ` ${String(units.wind_speed_10m ?? "km/h")}`
      ),
      Icon: Wind,
    },
    {
      label: "Precipitation",
      value: fmt(current.precipitation, " mm"),
      Icon: Umbrella,
    },
  ];

  return (
    <section className="wx-card">
      <WeatherHeader
        title="Weather intelligence"
        subtitle="Current conditions and short-term outlook"
      />

      <div
        className={`wx-hero ${
          num(current.is_day) === 0 ? "wx-night" : ""
        }`}
      >
        <div className="wx-location">
          <MapPin size={14} />

          <span>
            {[
              location.city,
              location.state,
              location.country,
            ]
              .filter(Boolean)
              .map(String)
              .join(", ") || "Location unavailable"}
          </span>
        </div>

        <div className="wx-current">
          <div>
            <span className="wx-current-label">
              CURRENT CONDITIONS
            </span>

            <div className="wx-temperature">
              {fmt(
                current.temperature_2m,
                String(units.temperature_2m ?? "\u00b0C")
              )}
            </div>

            <div className="wx-condition">
              {weather.label}
            </div>
          </div>

          <WeatherIcon
            className="wx-main-icon"
            size={86}
            strokeWidth={1.25}
          />
        </div>

        <div className="wx-stat-grid">
          {stats.map(({ label, value, Icon }) => (
            <div className="wx-stat" key={label}>
              <Icon size={17} />
              <span>{label}</span>
              <strong>{value}</strong>
            </div>
          ))}
        </div>

        <div className="wx-updated">
          <Clock size={12} />
          Retrieved {timestamp(evidence.retrieved_at)}
        </div>
      </div>

      {days.length > 0 && (
        <>
          <div className="wx-section-heading">
            <CalendarDays size={16} />
            <h4>{days.length}-day outlook</h4>
          </div>

          <div className="wx-forecast-grid">
            {days.map(day => {
              const DayIcon = condition(day.code).Icon;
              const rain = num(day.rain);

              return (
                <div className="wx-day" key={day.date}>
                  <span className="wx-day-label">
                    {dateLabel(day.date)}
                  </span>

                  <DayIcon
                    size={36}
                    strokeWidth={1.5}
                    className="wx-day-icon"
                  />

                  <span className="wx-day-condition">
                    {condition(day.code).label}
                  </span>

                  <div className="wx-day-temp">
                    <strong>{fmt(day.high, "\u00b0")}</strong>
                    <span>{fmt(day.low, "\u00b0")}</span>
                  </div>

                  <div className="wx-rain-label">
                    <Droplets size={13} />
                    <span>Rain chance</span>
                    <strong>{fmt(day.rain, "%", 0)}</strong>
                  </div>

                  <div className="wx-progress">
                    <div
                      style={{
                        width: `${Math.max(
                          0,
                          Math.min(100, rain ?? 0)
                        )}%`,
                      }}
                    />
                  </div>

                  <small>
                    {fmt(
                      day.rainfall,
                      ` ${String(
                        dailyUnits.precipitation_sum ?? "mm"
                      )}`
                    )} precipitation
                  </small>
                </div>
              );
            })}
          </div>

          {(days[0].sunrise || days[0].sunset) && (
            <div className="wx-sun-times">
              <div>
                <Sunrise size={23} />
                <span>Sunrise</span>
                <strong>{timeLabel(days[0].sunrise)}</strong>
              </div>

              <div>
                <Sunset size={23} />
                <span>Sunset</span>
                <strong>{timeLabel(days[0].sunset)}</strong>
              </div>
            </div>
          )}
        </>
      )}

      <WeatherFooter evidence={evidence}>
        Forecasts are time-sensitive. Conditions may vary
        across individual delivery locations.
      </WeatherFooter>
    </section>
  );
}

const HISTORICAL_FIELDS = [
  {
    key: "temperature_2m_max",
    label: "Maximum temperature",
    unit: "\u00b0C",
    Icon: Thermometer,
  },
  {
    key: "temperature_2m_min",
    label: "Minimum temperature",
    unit: "\u00b0C",
    Icon: Thermometer,
  },
  {
    key: "precipitation_sum",
    label: "Precipitation",
    unit: " mm",
    Icon: Droplets,
  },
  {
    key: "wind_speed_10m_max",
    label: "Maximum wind speed",
    unit: " km/h",
    Icon: Wind,
  },
];

export function HistoricalWeatherResult({
  evidence,
}: {
  evidence: Evidence;
}) {
  const location = obj(evidence.location);
  const event = obj(evidence.event_weather);
  const units = obj(evidence.units);

  const comparisons = arr(evidence.comparison).map(obj);

  const rows = arr(evidence.historical_weather).map(value => {
    const row = obj(value);

    return {
      date: String(row.date ?? ""),
      maximum: num(row.temperature_2m_max),
      minimum: num(row.temperature_2m_min),
      precipitation: num(row.precipitation_sum),
    };
  });

  const eventDate = String(evidence.event_date ?? "");

  return (
    <section className="wx-card">
      <WeatherHeader
        title="Historical weather analysis"
        subtitle={`${String(location.city ?? "City")} | ${dateLabel(
          eventDate
        )}`}
      />

      <div className="wx-historical-grid">
        {HISTORICAL_FIELDS.map(field => {
          const comparison = comparisons.find(
            item => item.metric === field.key
          );

          const unit = units[field.key]
            ? ` ${String(units[field.key])}`
            : field.unit;

          return (
            <div className="wx-historical-stat" key={field.key}>
              <field.Icon size={18} />

              <span>{field.label}</span>

              <strong>
                {fmt(event[field.key], unit)}
              </strong>

              <small>
                Baseline:{" "}
                {fmt(comparison?.previous_days_average, unit)}
              </small>

              <div className="wx-delta">
                {signed(comparison?.absolute_change, unit)}
                {" vs baseline"}
              </div>
            </div>
          );
        })}
      </div>

      {rows.length > 0 && (
        <>
          <div className="wx-section-heading">
            <Thermometer size={16} />
            <h4>Temperature history</h4>
          </div>

          <div className="wx-chart">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={rows}>
                <CartesianGrid
                  strokeDasharray="3 3"
                  vertical={false}
                  stroke="var(--wx-line)"
                />

                <XAxis
                  dataKey="date"
                  tickFormatter={value => String(value).slice(5)}
                  fontSize={10}
                />

                <YAxis
                  unit={String(units.temperature_2m_max ?? "\u00b0C")}
                  fontSize={10}
                  width={45}
                  domain={["auto", "auto"]}
                />

                <Tooltip />
                <Legend />

                <ReferenceLine
                  x={eventDate}
                  stroke="#635bff"
                  strokeDasharray="4 4"
                  label="Event"
                />

                <Line
                  dataKey="maximum"
                  name="Maximum"
                  stroke="#f59e0b"
                  strokeWidth={2.5}
                  dot={{ r: 3 }}
                  connectNulls={false}
                />

                <Line
                  dataKey="minimum"
                  name="Minimum"
                  stroke="#3b82f6"
                  strokeWidth={2.5}
                  dot={{ r: 3 }}
                  connectNulls={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div className="wx-section-heading">
            <Droplets size={16} />
            <h4>Daily precipitation</h4>
          </div>

          <div className="wx-chart wx-chart-small">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={rows}>
                <CartesianGrid
                  strokeDasharray="3 3"
                  vertical={false}
                  stroke="var(--wx-line)"
                />

                <XAxis
                  dataKey="date"
                  tickFormatter={value => String(value).slice(5)}
                  fontSize={10}
                />

                <YAxis unit=" mm" fontSize={10} width={45} />
                <Tooltip />

                <ReferenceLine
                  x={eventDate}
                  stroke="#635bff"
                  strokeDasharray="4 4"
                />

                <Bar
                  dataKey="precipitation"
                  name="Precipitation (mm)"
                  fill="#60a5fa"
                  radius={[4, 4, 0, 0]}
                  maxBarSize={36}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </>
      )}

      <WeatherFooter evidence={evidence}>
        Comparison period: preceding{" "}
        {String(evidence.comparison_days ?? "\u2014")} days.
        Historical weather estimates provide context,
        not proof of business causation.
      </WeatherFooter>
    </section>
  );
}

export function BusinessWeatherResult({
  evidence,
}: {
  evidence: Evidence;
}) {
  const summary = obj(evidence.alert_summary);
  const cities = arr(evidence.results).map(obj);

  const levels = ["HIGH", "MODERATE", "LOW", "UNKNOWN"];

  return (
    <section className="wx-card">
      <WeatherHeader
        title="Weather exposure monitor"
        subtitle={`${String(
          evidence.cities_analyzed ?? cities.length
        )} top-revenue cities evaluated`}
      />

      <div className="wx-risk-summary">
        {levels.map(level => (
          <div
            className={`wx-risk-stat wx-risk-${level.toLowerCase()}`}
            key={level}
          >
            <span>{level}</span>
            <strong>{fmt(summary[level], "", 0)}</strong>
          </div>
        ))}
      </div>

      <div className="wx-section-heading">
        <Activity size={16} />
        <h4>City-level weather exposure</h4>
      </div>

      <div className="wx-business-list">
        {cities.map((city, index) => {
          const assessment = obj(city.assessment);
          const business = obj(city.business_metrics);
          const current = obj(city.current_weather);

          const rawLevel = String(
            assessment.weather_alert ?? "UNKNOWN"
          );

          const level = levels.includes(rawLevel)
            ? rawLevel
            : "UNKNOWN";

          const WeatherIcon = condition(
            current.weather_code,
            current.is_day
          ).Icon;

          const probability = num(assessment.rain_probability);

          return (
            <article
              className="wx-business-city"
              key={`${String(city.city)}-${index}`}
            >
              <div className="wx-business-city-header">
                <WeatherIcon size={28} />

                <div>
                  <h4>{String(city.city ?? "Unknown city")}</h4>
                  <small>
                    {dateLabel(assessment.forecast_date)}
                  </small>
                </div>

                <span
                  className={`wx-risk-pill wx-risk-${level.toLowerCase()}`}
                >
                  {level}
                </span>
              </div>

              <div className="wx-business-weather">
                <div>
                  <span>Rain probability</span>
                  <strong>
                    {fmt(assessment.rain_probability, "%", 0)}
                  </strong>
                </div>

                <div>
                  <span>Precipitation</span>
                  <strong>
                    {fmt(assessment.forecast_rainfall_mm, " mm")}
                  </strong>
                </div>

                <div>
                  <span>Temperature</span>
                  <strong>
                    {fmt(current.temperature_2m, "\u00b0C")}
                  </strong>
                </div>
              </div>

              <div className="wx-progress">
                <div
                  style={{
                    width: `${Math.max(
                      0,
                      Math.min(100, probability ?? 0)
                    )}%`,
                  }}
                />
              </div>

              <div className="wx-business-history">
                <span className="wx-eyebrow">
                  HISTORICAL BUSINESS CONTEXT
                </span>

                <div className="wx-business-metrics">
                  <div>
                    <span>Orders</span>
                    <strong>
                      {fmt(business.total_orders, "", 0)}
                    </strong>
                  </div>

                  <div>
                    <span>Cancellation rate</span>
                    <strong>
                      {fmt(business.cancellation_rate, "%", 2)}
                    </strong>
                  </div>

                  <div>
                    <span>Avg. delivery</span>
                    <strong>
                      {fmt(business.avg_delivery_minutes, " min")}
                    </strong>
                  </div>
                </div>
              </div>

              {typeof city.recommendation === "string" && (
                <div className="wx-recommendation">
                  <Info size={15} />
                  <span>{city.recommendation}</span>
                </div>
              )}
            </article>
          );
        })}
      </div>

      <WeatherFooter evidence={evidence}>
        Weather exposure levels use heuristic thresholds.
        Business metrics are historical and alerts do not
        predict actual delivery delays.
      </WeatherFooter>
    </section>
  );
}
