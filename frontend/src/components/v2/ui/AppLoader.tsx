"use client";

import { ChartNoAxesCombined } from "lucide-react";

interface AppLoaderProps {
  message?: string;
  fullscreen?: boolean;
}

export default function AppLoader({
  message = "Preparing your workspace",
  fullscreen = true,
}: AppLoaderProps) {
  return (
    <div
      className={`al-app-loader ${
        fullscreen ? "al-loader-fullscreen" : ""
      }`}
      role="status"
      aria-live="polite"
    >
      <div className="al-loader-glow" />

      <div className="al-loader-content">
        <div className="al-loader-logo-wrap">
          <div className="al-loader-orbit" />

          <div className="al-loader-logo">
            <ChartNoAxesCombined
              size={32}
              strokeWidth={1.8}
            />
          </div>
        </div>

        <div className="al-loader-brand">
          analytica<span>lab.</span>
        </div>

        <div className="al-loader-tagline">
          THE INTELLIGENCE SANDBOX
        </div>

        <div className="al-loader-progress">
          <span />
        </div>

        <div className="al-loader-message">
          {message}
          <span className="al-loading-dots">
            <i />
            <i />
            <i />
          </span>
        </div>
      </div>

      <div className="al-loader-footer">
        Data. Intelligence. Discovery.
      </div>
    </div>
  );
}