
"use client";

import {
  useEffect,
  useState,
} from "react";

import { useSearchParams } from "next/navigation";

import {
  Database,
  LayoutDashboard,
  Sparkles,
  Activity,
  ChartNoAxesCombined,
  Search,
  Sun,
  Moon,
  Menu,
  ChevronRight,
  PanelLeft,
  CircleHelp,
} from "lucide-react";

import Overview from "./Overview";
import Analyst from "./Analyst";

import WorkspaceSidebar from "./WorkspaceSidebar";

import type {
  WorkspaceSection,
} from "./WorkspaceSidebar";

import WorkspaceTour from "./onboarding/WorkspaceTour";

import {
  BusinessHealth,
  ForecastStudio,
  Investigation,
  DataSources,
} from "./IntelligenceModules";

import type {
  InvestigationTarget,
} from "./IntelligenceModules";

import { v2Api } from "@/lib/v2-api";

const TOUR_STORAGE_KEY = "analytica-tour-v1";

const navigation = [
  {
    name: "Overview",
    icon: LayoutDashboard,
    group: "Workspace",
  },
  {
    name: "AI Analyst",
    icon: Sparkles,
    group: "Workspace",
  },
  {
    name: "Business Health",
    icon: Activity,
    group: "Intelligence",
  },
  {
    name: "Forecast Studio",
    icon: ChartNoAxesCombined,
    group: "Intelligence",
  },
  {
    name: "Investigations",
    icon: Search,
    group: "Intelligence",
  },
  {
    name: "Data Sources",
    icon: Database,
    group: "Infrastructure",
  },
] as const;

function isSection(
  value: string | null
): value is WorkspaceSection {
  return navigation.some(item => item.name === value);
}

export default function Workspace() {
  const params = useSearchParams();

  const requested = params.get("section");
  const requestedTour = params.get("tour");

  const [section, setSection] =
    useState<WorkspaceSection>(
      isSection(requested)
        ? requested
        : "Overview"
    );

  const [dark, setDark] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [mobile, setMobile] = useState(false);

  const [tourOpen, setTourOpen] = useState(false);

  const [connected, setConnected] =
    useState<boolean | null>(null);

  const [toolCount, setToolCount] =
    useState<number | null>(null);

  const [investigationTarget, setInvestigationTarget] =
    useState<InvestigationTarget | undefined>();

  const [investigationKey, setInvestigationKey] =
    useState(0);

  const current = navigation.find(
    item => item.name === section
  )!;

  useEffect(() => {
    if (isSection(requested)) {
      setSection(requested);
    }
  }, [requested]);

  useEffect(() => {
    try {
      setDark(
        localStorage.getItem("analytica-theme") === "dark"
      );
    } catch {
      // Continue without theme persistence.
    }
  }, []);

  /* FIRST-TIME PRODUCT TOUR */

  useEffect(() => {
    let shouldOpen = requestedTour === "1";

    try {
      const seen = localStorage.getItem(
        TOUR_STORAGE_KEY
      );

      if (!seen) {
        shouldOpen = true;
      }
    } catch {
      shouldOpen = true;
    }

    if (!shouldOpen) return;

    const timer = setTimeout(() => {
      setCollapsed(false);
      setMobile(false);
      setTourOpen(true);
    }, 650);

    return () => clearTimeout(timer);
  }, [requestedTour]);

  /* BACKEND CONNECTION STATUS */

  useEffect(() => {
    let active = true;

    async function check() {
      try {
        const result = await v2Api.health();

        if (active) {
          setConnected(result.database_connected);
          setToolCount(result.intelligence_tools);
        }
      } catch {
        if (active) {
          setConnected(false);
          setToolCount(null);
        }
      }
    }

    void check();

    const timer = setInterval(check, 60000);

    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  useEffect(() => {
    function close(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setMobile(false);
      }
    }

    window.addEventListener("keydown", close);

    return () => {
      window.removeEventListener("keydown", close);
    };
  }, []);

  function toggleTheme() {
    const next = !dark;

    setDark(next);

    try {
      localStorage.setItem(
        "analytica-theme",
        next ? "dark" : "light"
      );
    } catch {
      // Continue without persistence.
    }
  }

  function navigate(next: WorkspaceSection) {
    setSection(next);
    setMobile(false);

    const url = new URL(window.location.href);

    url.searchParams.set("section", next);

    window.history.replaceState(
      window.history.state,
      "",
      url.toString()
    );
  }

  function openInvestigation(
    target: InvestigationTarget
  ) {
    setInvestigationTarget(target);
    setInvestigationKey(value => value + 1);

    navigate("Investigations");
  }

  function startTour() {
    setCollapsed(false);
    setMobile(false);
    setTourOpen(true);
  }

  function dismissTour(completed: boolean) {
    setTourOpen(false);

    try {
      localStorage.setItem(
        TOUR_STORAGE_KEY,
        completed ? "completed" : "skipped"
      );
    } catch {
      // Continue without persistence.
    }

    const url = new URL(window.location.href);

    url.searchParams.delete("tour");

    window.history.replaceState(
      window.history.state,
      "",
      url.toString()
    );

    if (completed) {
      navigate("Overview");
    }
  }

  return (
    <>
      <div
        inert={tourOpen}
        className={[
          "shell",
          "v2-shell",
          "lab-workspace",
          dark ? "dark" : "",
          collapsed ? "lab-collapsed" : "",
          mobile ? "lab-mobile-open" : "",
        ].join(" ")}
      >
        {mobile && (
          <button
            className="lab-overlay"
            aria-label="Close navigation"
            onClick={() => setMobile(false)}
          />
        )}

        <WorkspaceSidebar
          section={section}
          collapsed={collapsed}
          connected={connected}
          toolCount={toolCount}
          onNavigate={navigate}
          onToggle={() =>
            setCollapsed(value => !value)
          }
          onCloseMobile={() => setMobile(false)}
        />

        <main className="lab-main">

          <header className="lab-header">
            <div className="lab-header-left">

              <button
                className="lab-icon-button"
                aria-label="Toggle navigation"
                onClick={() =>
                  window.innerWidth <= 800
                    ? setMobile(value => !value)
                    : setCollapsed(value => !value)
                }
              >
                {collapsed
                  ? <Menu size={19} />
                  : <PanelLeft size={19} />}
              </button>

              <span className="lab-header-divider" />

              <div className="lab-breadcrumb">
                <span>{current.group}</span>
                <ChevronRight size={13} />
                <strong>{section}</strong>
              </div>

            </div>

            <div className="lab-header-right">

              <div className="lab-snapshot-label">
                <Database size={13} />
                <span>Historical environment</span>
              </div>

              <button
                type="button"
                className="lab-tour-button"
                onClick={startTour}
                title="Restart workspace tutorial"
                aria-label="Start workspace tutorial"
              >
                <CircleHelp size={16} />
                <span>Quick tour</span>
              </button>

              <button
                className="lab-icon-button"
                onClick={toggleTheme}
                aria-label={
                  dark
                    ? "Use light theme"
                    : "Use dark theme"
                }
              >
                {dark
                  ? <Sun size={18} />
                  : <Moon size={18} />}
              </button>

            </div>
          </header>

          <div className="lab-module-container">

            <div
              className="lab-module lab-analyst-module"
              hidden={section !== "AI Analyst"}
            >
              <Analyst />
            </div>

            <div
              className="lab-module"
              hidden={section !== "Overview"}
            >
              <Overview />
            </div>

            <div
              className="lab-module"
              hidden={section !== "Business Health"}
            >
              <BusinessHealth
                onInvestigate={openInvestigation}
              />
            </div>

            <div
              className="lab-module"
              hidden={section !== "Forecast Studio"}
            >
              <ForecastStudio />
            </div>

            <div
              className="lab-module"
              hidden={section !== "Investigations"}
            >
              <Investigation
                key={investigationKey}
                initialTarget={investigationTarget}
              />
            </div>

            {section === "Data Sources" && (
              <div className="lab-module">
                <DataSources />
              </div>
            )}

          </div>
        </main>
      </div>

      {tourOpen && (
        <WorkspaceTour
          onNavigate={navigate}
          onClose={() => dismissTour(false)}
          onComplete={() => dismissTour(true)}
        />
      )}
    </>
  );
}