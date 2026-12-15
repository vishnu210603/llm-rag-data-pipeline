
"use client";

import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from "react";

import { createPortal } from "react-dom";

import {
  Sparkles,
  LayoutDashboard,
  Activity,
  ChartNoAxesCombined,
  Search,
  Database,
  ArrowRight,
  ArrowLeft,
  X,
  Check,
  Lightbulb,
} from "lucide-react";

import type {
  WorkspaceSection,
} from "../WorkspaceSidebar";

interface TourProps {
  onNavigate: (section: WorkspaceSection) => void;
  onClose: () => void;
  onComplete: () => void;
}

/* ==========================================
   TUTORIAL CONFIGURATION
   ========================================== */

const STEPS = [
  {
    icon: Sparkles,
    section: null,
    title: "Welcome to Analytica Lab",
    subtitle: "YOUR INTELLIGENCE WORKSPACE",
    description:
      "Explore an interactive environment where data engineering, statistical analytics and autonomous AI work together.",
    instructions: [
      "Explore 10 million historical food-delivery orders.",
      "Ask questions or use dedicated analytical tools.",
      "Inspect evidence before drawing conclusions.",
    ],
    tip:
      "This tutorial takes approximately two minutes.",
  },
  {
    icon: LayoutDashboard,
    section: "Overview",
    title: "Understand business performance",
    subtitle: "BUSINESS OVERVIEW",
    description:
      "Start with a comprehensive view of historical business performance.",
    instructions: [
      "Review revenue, orders and cancellation metrics.",
      "Change the historical observation period.",
      "Explore city-level performance and export results.",
    ],
    tip:
      "Historical metrics are calculated dynamically from the available dataset.",
  },
  {
    icon: Sparkles,
    section: "AI Analyst",
    title: "Meet your AI Analyst",
    subtitle: "AUTONOMOUS INTELLIGENCE",
    description:
      "Ask business questions in natural language. The analyst selects relevant tools and prepares evidence-backed findings.",
    instructions: [
      "Enter a question in the message composer.",
      "Inspect charts and structured analytical results.",
      "Review evidence, SQL and execution details.",
    ],
    tip:
      "Try asking: Which cities generate the highest delivered revenue?",
  },
  {
    icon: Activity,
    section: "Business Health",
    title: "Discover unusual patterns",
    subtitle: "PROACTIVE INTELLIGENCE",
    description:
      "Detect unusual historical changes in business performance using statistical anomaly detection.",
    instructions: [
      "Choose a city or analyse all cities.",
      "Configure the available observation settings.",
      "Run a scan and inspect the detected anomalies.",
    ],
    tip:
      "An anomaly indicates unusual behaviour, not necessarily a confirmed business problem.",
  },
  {
    icon: ChartNoAxesCombined,
    section: "Forecast Studio",
    title: "Explore future estimates",
    subtitle: "PREDICTIVE INTELLIGENCE",
    description:
      "Compare statistical forecasting models and evaluate how they perform against historical observations.",
    instructions: [
      "Select a business metric and city.",
      "Choose the forecast horizon.",
      "Inspect the forecast, uncertainty and model errors.",
    ],
    tip:
      "Forecasts extend beyond the historical snapshot, not necessarily beyond today's date.",
  },
  {
    icon: Search,
    section: "Investigations",
    title: "Investigate the evidence",
    subtitle: "DIAGNOSTIC INTELLIGENCE",
    description:
      "Explore historical performance deviations using comparable periods and supporting business evidence.",
    instructions: [
      "Select a metric, city and historical event date.",
      "Compare event-day performance with its baseline.",
      "Review contributing segments and limitations.",
    ],
    tip:
      "Try Bangalore cancellation performance on February 2, 2026.",
  },
  {
    icon: Database,
    section: "Data Sources",
    title: "Know where insights come from",
    subtitle: "DATA TRANSPARENCY",
    description:
      "Understand the datasets, connected sources and analytical capabilities available in the environment.",
    instructions: [
      "Inspect historical dataset coverage.",
      "Review freshness and available intelligence tools.",
      "Distinguish external weather and demo feeds from historical orders.",
    ],
    tip:
      "You are ready to explore. Restart this tutorial anytime from the workspace header.",
  },
] as const;

/* ==========================================
   VIEWPORT CONFIGURATION
   ========================================== */

const VIEWPORT_PADDING = 16;
const SPOTLIGHT_GAP = 20;
const MAX_CARD_WIDTH = 430;

interface Spotlight {
  top: number;
  left: number;
  width: number;
  height: number;
}

interface Viewport {
  width: number;
  height: number;
  left: number;
  top: number;
}

function getViewport(): Viewport {
  const visual = window.visualViewport;

  return {
    width: visual?.width ?? window.innerWidth,
    height: visual?.height ?? window.innerHeight,
    left: visual?.offsetLeft ?? 0,
    top: visual?.offsetTop ?? 0,
  };
}

/* ==========================================
   WORKSPACE TOUR
   ========================================== */

export default function WorkspaceTour({
  onNavigate,
  onClose,
  onComplete,
}: TourProps) {
  const [step, setStep] = useState(0);

  const [spotlight, setSpotlight] =
    useState<Spotlight | null>(null);

  const [viewport, setViewport] =
    useState<Viewport | null>(null);

  const cardRef = useRef<HTMLDivElement>(null);
  const bodyRef = useRef<HTMLDivElement>(null);

  const previousFocus =
    useRef<HTMLElement | null>(null);

  const current = STEPS[step];
  const Icon = current.icon;

  const finalStep =
    step === STEPS.length - 1;

  /* ==========================================
     FOCUS MANAGEMENT
     ========================================== */

  useEffect(() => {
    previousFocus.current =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;

    return () => {
      const target = previousFocus.current;

      requestAnimationFrame(() => {
        if (
          target?.isConnected &&
          !target.closest("[inert]")
        ) {
          target.focus();
        } else {
          document
            .querySelector<HTMLElement>(
              ".lab-tour-button"
            )
            ?.focus();
        }
      });
    };
  }, []);

  const ready = viewport !== null;

  useEffect(() => {
    if (!ready) return;

    cardRef.current?.focus({
      preventScroll: true,
    });

    if (bodyRef.current) {
      bodyRef.current.scrollTop = 0;
    }
  }, [step, ready]);

  /* ==========================================
     RESPONSIVE SPOTLIGHT MEASUREMENT
     ========================================== */

    useLayoutEffect(() => {
    let frame = 0;

    function measure() {
      const nextViewport = getViewport();

      setViewport(nextViewport);

      if (!current.section) {
        setSpotlight(null);
        return;
      }

      const target = Array.from(
        document.querySelectorAll<HTMLButtonElement>(
          ".als-nav-item"
        )
      ).find(
        element =>
          element.getAttribute("aria-label") ===
          current.section
      );

      if (!target) {
        setSpotlight(null);
        return;
      }

      const rect =
        target.getBoundingClientRect();

      const viewportRight =
        nextViewport.left + nextViewport.width;

      const viewportBottom =
        nextViewport.top + nextViewport.height;

      const visible =
        rect.width > 0 &&
        rect.height > 0 &&
        rect.left >= nextViewport.left &&
        rect.top >= nextViewport.top &&
        rect.right <= viewportRight &&
        rect.bottom <= viewportBottom;

      if (!visible) {
        setSpotlight(null);
        return;
      }

      const padding = 5;

      const left = Math.max(
        nextViewport.left,
        rect.left - padding
      );

      const top = Math.max(
        nextViewport.top,
        rect.top - padding
      );

      const right = Math.min(
        viewportRight,
        rect.right + padding
      );

      const bottom = Math.min(
        viewportBottom,
        rect.bottom + padding
      );

      setSpotlight({
        top,
        left,
        width: right - left,
        height: bottom - top,
      });
    }

    function scheduleMeasure() {
      cancelAnimationFrame(frame);

      frame = requestAnimationFrame(measure);
    }

    measure();

    // Recalculate after sidebar transitions.
    const timer = window.setTimeout(
      scheduleMeasure,
      350
    );

    window.addEventListener(
      "resize",
      scheduleMeasure
    );

    window.addEventListener(
      "scroll",
      scheduleMeasure,
      true
    );

    const visual = window.visualViewport;

    visual?.addEventListener(
      "resize",
      scheduleMeasure
    );

    visual?.addEventListener(
      "scroll",
      scheduleMeasure
    );

    const sidebar =
      document.querySelector(".als-sidebar");

    const observer =
      typeof ResizeObserver !== "undefined"
        ? new ResizeObserver(scheduleMeasure)
        : null;

    if (sidebar) {
      observer?.observe(sidebar);
    }

    return () => {
      cancelAnimationFrame(frame);
      clearTimeout(timer);

      window.removeEventListener(
        "resize",
        scheduleMeasure
      );

      window.removeEventListener(
        "scroll",
        scheduleMeasure,
        true
      );

      visual?.removeEventListener(
        "resize",
        scheduleMeasure
      );

      visual?.removeEventListener(
        "scroll",
        scheduleMeasure
      );

      observer?.disconnect();
    };
  }, [current.section]);

  /* ==========================================
     TUTORIAL NAVIGATION
     ========================================== */

  function goTo(index: number) {
  const next = STEPS[index];

  if (!next) return;

  // Preserve the existing spotlight until
  // the next target has been measured.

  if (next.section) {
    onNavigate(next.section);
  }

  setStep(index);
}

  function handleNext() {
    if (finalStep) {
      onComplete();
      return;
    }

    goTo(step + 1);
  }

  /* ==========================================
     SAFE VIEWPORT POSITIONING
     ========================================== */

  if (
    typeof document === "undefined" ||
    !viewport
  ) {
    return null;
  }

  const horizontalPadding = Math.min(
    VIEWPORT_PADDING,
    viewport.width / 4
  );

  const verticalPadding = Math.min(
    VIEWPORT_PADDING,
    viewport.height / 4
  );

  const cardWidth = Math.min(
    MAX_CARD_WIDTH,
    Math.max(
      1,
      viewport.width - horizontalPadding * 2
    )
  );

  const maxCardHeight = Math.max(
    1,
    viewport.height - verticalPadding * 2
  );

  const viewportRight =
    viewport.left + viewport.width;

  const availableRightSpace =
    spotlight
      ? viewportRight -
        (
          spotlight.left +
          spotlight.width +
          SPOTLIGHT_GAP
        ) -
        horizontalPadding
      : 0;

  const useSpotlight =
    spotlight !== null &&
    viewport.width > 800 &&
    viewport.height >= 650 &&
    availableRightSpace >= cardWidth;

  const cardLeft =
    useSpotlight && spotlight
      ? spotlight.left +
        spotlight.width +
        SPOTLIGHT_GAP
      : viewport.left +
        (viewport.width - cardWidth) / 2;

  const cardTop =
    viewport.top + viewport.height / 2;

  /* ==========================================
     RENDER
     ========================================== */

  return createPortal(
    <div className="alt-tour-root">

      {/* BACKDROP AND SPOTLIGHT */}

      {useSpotlight && spotlight ? (
        <>
          <div
            className="alt-spotlight"
            aria-hidden="true"
            style={{
              top: spotlight.top,
              left: spotlight.left,
              width: spotlight.width,
              height: spotlight.height,
            }}
          />

          <div
            className="alt-interaction-blocker"
            aria-hidden="true"
          />
        </>
      ) : (
        <div
          className="alt-backdrop"
          aria-hidden="true"
        />
      )}

      {/* TUTORIAL CARD */}

      <div
        ref={cardRef}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-labelledby="alt-tour-title"
        aria-describedby="alt-tour-description"
        className={[
          "alt-tour-card",
          useSpotlight
            ? "anchored"
            : "centered",
        ].join(" ")}
        style={{
          width: cardWidth,
          maxHeight: maxCardHeight,
          left: cardLeft,
          top: cardTop,
        }}
        onKeyDown={event => {
          if (event.key === "Escape") {
            event.preventDefault();
            event.stopPropagation();
            onClose();
            return;
          }

          if (event.key === "Tab") {
            const focusable =
              cardRef.current?.querySelectorAll<
                HTMLElement
              >(
                "button:not(:disabled), [tabindex='0']"
              );

            if (!focusable?.length) return;

            const first = focusable[0];

            const last =
              focusable[focusable.length - 1];

            const active =
              document.activeElement;

            if (
              event.shiftKey &&
              (
                active === first ||
                active === cardRef.current
              )
            ) {
              event.preventDefault();
              last.focus();
            } else if (
              !event.shiftKey &&
              active === last
            ) {
              event.preventDefault();
              first.focus();
            }
          }
        }}
      >

        {/* FIXED HEADER */}

        <div className="alt-tour-header">

          <div className="alt-header-row">

            <span className="alt-header-label">
              QUICK PRODUCT TOUR
            </span>

            <button
              type="button"
              className="alt-close"
              aria-label="Skip tutorial"
              title="Skip tutorial"
              onClick={onClose}
            >
              <X size={19} />
            </button>

          </div>

          <div
            className="alt-progress"
            role="progressbar"
            aria-label="Tutorial progress"
            aria-valuemin={0}
            aria-valuemax={STEPS.length}
            aria-valuenow={step + 1}
          >
            {STEPS.map((_, index) => (
              <span
                key={index}
                className={
                  index <= step
                    ? "complete"
                    : ""
                }
              />
            ))}
          </div>

          <div className="alt-step-counter">
            STEP {step + 1} OF {STEPS.length}
          </div>

        </div>

        {/* INDEPENDENTLY SCROLLABLE CONTENT */}

        <div
          ref={bodyRef}
          className="alt-tour-body"
          tabIndex={0}
          aria-label="Tutorial instructions"
        >

          <div className="alt-tour-icon">
            <Icon size={28} />
          </div>

          <div className="alt-tour-subtitle">
            {current.subtitle}
          </div>

          <h2 id="alt-tour-title">
            {current.title}
          </h2>

          <p
            id="alt-tour-description"
            className="alt-description"
          >
            {current.description}
          </p>

          <div className="alt-instructions">
            {current.instructions.map(item => (
              <div key={item}>
                <Check size={15} />
                <span>{item}</span>
              </div>
            ))}
          </div>

          <div className="alt-tip">
            <Lightbulb size={18} />
            <p>{current.tip}</p>
          </div>

        </div>

        {/* FIXED FOOTER */}

        <div className="alt-tour-footer">

          <button
            type="button"
            className="alt-secondary"
            onClick={() =>
              step === 0
                ? onClose()
                : goTo(step - 1)
            }
          >
            {step > 0 && (
              <ArrowLeft size={15} />
            )}

            {step === 0
              ? "Skip tour"
              : "Back"}
          </button>

          <button
            type="button"
            className="alt-primary"
            onClick={handleNext}
          >
            {finalStep
              ? "Get started"
              : step === 0
              ? "Start tour"
              : "Next"}

            {finalStep
              ? <Check size={16} />
              : <ArrowRight size={16} />}
          </button>

        </div>

      </div>
    </div>,
    document.body
  );
}
