
"use client";

import Link from "next/link";

import {
  ChartNoAxesCombined,
  LayoutDashboard,
  Sparkles,
  Activity,
  Search,
  Database,
  BookOpen,
  GitFork,
  Layers,
  House,
  PanelLeftClose,
  PanelLeftOpen,
  X,
  ArrowUpRight,
} from "lucide-react";

export type WorkspaceSection =
  | "Overview"
  | "AI Analyst"
  | "Business Health"
  | "Forecast Studio"
  | "Investigations"
  | "Data Sources";

const groups = [
  {
    label: "Workspace",
    items: [
      {
        name: "Overview",
        icon: LayoutDashboard,
      },
      {
        name: "AI Analyst",
        icon: Sparkles,
      },
    ],
  },
  {
    label: "Intelligence",
    items: [
      {
        name: "Business Health",
        icon: Activity,
      },
      {
        name: "Forecast Studio",
        icon: ChartNoAxesCombined,
      },
      {
        name: "Investigations",
        icon: Search,
      },
    ],
  },
  {
    label: "Infrastructure",
    items: [
      {
        name: "Data Sources",
        icon: Database,
      },
    ],
  },
] as const;

interface SidebarProps {
  section: WorkspaceSection;
  collapsed: boolean;
  connected: boolean | null;
  toolCount: number | null;
  onNavigate: (section: WorkspaceSection) => void;
  onToggle: () => void;
  onCloseMobile: () => void;
}

export default function WorkspaceSidebar({
  section,
  collapsed,
  connected,
  toolCount,
  onNavigate,
  onToggle,
  onCloseMobile,
}: SidebarProps) {
  const status =
    connected === true
      ? "Engine connected"
      : connected === false
      ? "Engine unavailable"
      : "Connecting";

  return (
    <aside
      className="als-sidebar"
      aria-label="Workspace navigation"
    >
      <div className="als-brand-row">
        <Link
          href="/"
          className="als-brand"
          title="Analytica Lab"
        >
          <span className="als-logo">
            <ChartNoAxesCombined size={20} />
          </span>

          <span className="als-brand-text">
            <strong>
              analytica<span>lab.</span>
            </strong>
            <small>INTELLIGENCE SANDBOX</small>
          </span>
        </Link>

        <button
          className="als-mobile-close"
          onClick={onCloseMobile}
          aria-label="Close navigation"
        >
          <X size={18} />
        </button>
      </div>

      <div className="als-environment">
        <Database size={16} />

        <div className="als-environment-text">
          <strong>Food delivery</strong>
          <small>Historical dataset</small>
        </div>
      </div>

      <nav
        className="als-navigation"
        aria-label="Analytical modules"
      >
        {groups.map(group => (
          <div
            className="als-nav-group"
            key={group.label}
          >
            <div className="als-group-label">
              {group.label}
            </div>

            {group.items.map(({ name, icon: Icon }) => (
              <button
                key={name}
                title={name}
                aria-label={name}
                aria-current={
                  section === name ? "page" : undefined
                }
                className={`als-nav-item ${
                  section === name ? "active" : ""
                }`}
                onClick={() => onNavigate(name)}
              >
                <Icon size={17} strokeWidth={1.8} />
                <span>{name}</span>
              </button>
            ))}
          </div>
        ))}
      </nav>

      <div className="als-bottom">
        <div
          className="als-engine"
          title={`${status} | ${
            toolCount ?? "--"
          } analytical tools`}
        >
          <span
            className={`als-status-dot ${
              connected === true
                ? "online"
                : connected === false
                ? "offline"
                : "pending"
            }`}
          />

          <div className="als-engine-copy">
            <strong>{status}</strong>
            <small>
              {toolCount ?? "--"} analytical tools
            </small>
          </div>
        </div>

        <div className="als-resources">
          <Link href="/#guide" title="Documentation">
            <BookOpen size={16} />
            <span>Documentation</span>
            <ArrowUpRight
              size={12}
              className="als-external"
            />
          </Link>

          <a
            href="https://github.com/vishnu210603/llm-rag-data-pipeline"
            target="_blank"
            rel="noopener noreferrer"
            title="Source code"
          >
            <GitFork size={16} />
            <span>Source code</span>
            <ArrowUpRight
              size={12}
              className="als-external"
            />
          </a>

         
        </div>

        <div className="als-footer">
          <Link
            href="/"
            className="als-icon-button"
            title="Return to homepage"
            aria-label="Return to homepage"
          >
            <House size={17} />
          </Link>

          <span className="als-version">V2.0</span>

          <button
            className="als-icon-button als-collapse"
            title={
              collapsed
                ? "Expand sidebar"
                : "Collapse sidebar"
            }
            aria-label={
              collapsed
                ? "Expand sidebar"
                : "Collapse sidebar"
            }
            aria-expanded={!collapsed}
            onClick={onToggle}
          >
            {collapsed
              ? <PanelLeftOpen size={17} />
              : <PanelLeftClose size={17} />}
          </button>
        </div>
      </div>
    </aside>
  );
}
