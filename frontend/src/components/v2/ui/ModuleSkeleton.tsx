"use client";

type SkeletonVariant =
  | "dashboard"
  | "sources"
  | "forecast"
  | "investigation"
  | "health"
  | "weather"
  | "generic";

interface ModuleSkeletonProps {
  variant?: SkeletonVariant;
  message?: string;
}

function Skeleton({
  width = "100%",
  height = 12,
}: {
  width?: string;
  height?: number;
}) {
  return (
    <div
      className="al-skeleton"
      style={{ width, height }}
    />
  );
}

export default function ModuleSkeleton({
  variant = "generic",
  message = "Preparing your data",
}: ModuleSkeletonProps) {
  const cards = variant === "weather" ? 3 : 4;

  return (
    <div
      className={`al-module-skeleton al-skeleton-${variant}`}
      role="status"
      aria-label={message}
      aria-busy="true"
    >
      <div className="al-skeleton-status">
        <span className="al-pulse-dot" />
        {message}
      </div>

      <div className="al-skeleton-heading">
        <Skeleton width="32%" height={24} />
        <Skeleton width="58%" height={10} />
      </div>

      <div className="al-skeleton-kpis">
        {Array.from({ length: cards }).map((_, i) => (
          <div className="al-skeleton-card" key={i}>
            <Skeleton width="48%" height={10} />
            <Skeleton width="72%" height={28} />
            <Skeleton width="35%" height={9} />
          </div>
        ))}
      </div>

      {variant !== "sources" && (
        <div className="al-skeleton-card">
          <Skeleton width="26%" height={15} />
          <Skeleton width="42%" height={9} />

          <div className="al-skeleton-chart">
            {Array.from({ length: 20 }).map((_, i) => (
              <div
                key={i}
                className="al-skeleton al-skeleton-bar"
                style={{
                  height: `${30 + ((i * 37) % 65)}%`,
                  animationDelay: `${i * 45}ms`,
                }}
              />
            ))}
          </div>
        </div>
      )}

      <div className="al-skeleton-card">
        <Skeleton width="24%" height={15} />

        {Array.from({ length: 5 }).map((_, i) => (
          <div className="al-skeleton-table-row" key={i}>
            <Skeleton width="30%" height={11} />
            <Skeleton width="18%" height={11} />
            <Skeleton width="20%" height={11} />
            <Skeleton width="12%" height={11} />
          </div>
        ))}
      </div>
    </div>
  );
}