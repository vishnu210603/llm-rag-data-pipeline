"use client";

import { useEffect, useState } from "react";
import { Sparkles } from "lucide-react";

interface IntelligenceLoaderProps {
  message?: string;
  showElapsed?: boolean;
}

export default function IntelligenceLoader({
  message = "Preparing your analysis",
  showElapsed = true,
}: IntelligenceLoaderProps) {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const startedAt = Date.now();

    const timer = setInterval(() => {
      setElapsed(
        Math.floor((Date.now() - startedAt) / 1000)
      );
    }, 1000);

    return () => clearInterval(timer);
  }, []);

  const detail =
    elapsed < 5
      ? "Working on your request..."
      : elapsed < 15
      ? "Analysis is in progress..."
      : elapsed < 30
      ? "Complex requests can take a little longer..."
      : "Still processing. Thank you for your patience.";

  return (
    <div
      className="al-intelligence-loader"
      role="status"
      aria-live="polite"
    >
      <div className="al-intelligence-orb">
        <Sparkles size={21} strokeWidth={1.8} />
      </div>

      <div className="al-intelligence-content">
        <div className="al-intelligence-title">
          <span className="al-shimmer-text">
            {message}
          </span>

          {showElapsed && (
            <span className="al-elapsed">
              {elapsed}s
            </span>
          )}
        </div>

        <p>{detail}</p>

        <div className="al-intelligence-wave">
          {Array.from({ length: 7 }).map((_, i) => (
            <span
              key={i}
              style={{
                animationDelay: `${i * 90}ms`,
              }}
            />
          ))}
        </div>
      </div>
    </div>
  );
}