import type { ReactNode } from "react";
import {
  Activity,
  Box,
  Compass,
  FileText,
  Flame,
  LayoutDashboard,
  Radio,
  Settings as SettingsIcon,
} from "lucide-react";

export type NavSection =
  | "overview"
  | "triage"
  | "detection"
  | "structural"
  | "planning"
  | "reports"
  | "settings";

interface NavItem {
  id: NavSection;
  label: string;
  shortLabel: string;
  icon: typeof LayoutDashboard;
}

const NAV_ITEMS: NavItem[] = [
  { id: "overview", label: "Overview & Missions", shortLabel: "Overview", icon: LayoutDashboard },
  { id: "triage", label: "1. Macro Triage", shortLabel: "Triage", icon: Flame },
  { id: "detection", label: "3-4. Life Detection", shortLabel: "Detect", icon: Activity },
  { id: "structural", label: "2 & 5. Structural 3D", shortLabel: "Struct", icon: Box },
  { id: "planning", label: "6. Extraction Plan", shortLabel: "Plan", icon: Compass },
  { id: "reports", label: "7-8. Report & Outcomes", shortLabel: "Reports", icon: FileText },
  { id: "settings", label: "System & Settings", shortLabel: "Config", icon: SettingsIcon },
];

interface LayoutProps {
  activeSection: NavSection;
  onSelectSection: (section: NavSection) => void;
  activeMissionId: string | null;
  topBanner: ReactNode;
  children: ReactNode;
}

export function Layout({
  activeSection,
  onSelectSection,
  activeMissionId,
  topBanner,
  children,
}: LayoutProps) {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col md:flex-row">
      {/* Desktop Tactical Sidebar */}
      <aside className="hidden md:flex md:w-64 md:flex-col md:border-r md:border-slate-800 md:bg-slate-900/70">
        <div className="border-b border-slate-800 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <Radio className="h-5 w-5 text-sky-400" />
            <div>
              <h1 className="text-sm font-bold tracking-wider text-slate-100">
                SUB-SURFACE
              </h1>
              <p className="text-[11px] uppercase tracking-widest text-slate-400">
                Central Rescue OS • PC 1
              </p>
            </div>
          </div>
          <div className="mt-3 rounded border border-slate-800 bg-slate-950/70 px-2.5 py-1.5 text-xs">
            <span className="text-slate-400">Active Mission: </span>
            <span className="font-mono font-semibold text-sky-300">
              {activeMissionId ?? "NONE SELECTED"}
            </span>
          </div>
        </div>

        <nav className="flex-1 space-y-1 p-3" aria-label="Primary tactical navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeSection === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onSelectSection(item.id)}
                className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium transition ${
                  active
                    ? "border border-sky-500/40 bg-sky-950/60 text-sky-200"
                    : "border border-transparent text-slate-300 hover:bg-slate-800/70 hover:text-white"
                }`}
              >
                <Icon className={`h-4 w-4 shrink-0 ${active ? "text-sky-400" : "text-slate-400"}`} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="border-t border-slate-800 px-4 py-3 text-[11px] text-slate-400">
          Offline LAN Mode • Zero Cloud Dependency
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex flex-1 flex-col min-w-0">
        {/* Mobile Header */}
        <header className="flex items-center justify-between border-b border-slate-800 bg-slate-900/90 px-4 py-3 md:hidden">
          <div className="flex items-center gap-2">
            <Radio className="h-5 w-5 text-sky-400" />
            <span className="text-sm font-bold tracking-wider">SUB-SURFACE</span>
          </div>
          <span className="rounded border border-slate-700 bg-slate-950 px-2 py-0.5 font-mono text-xs text-sky-300">
            {activeMissionId ?? "NO MISSION"}
          </span>
        </header>

        <main className="flex-1 space-y-4 p-4 pb-24 md:p-6 md:pb-6">
          {topBanner}
          {children}
        </main>

        {/* Mobile Bottom Navigation */}
        <nav
          className="fixed inset-x-0 bottom-0 z-20 flex overflow-x-auto border-t border-slate-800 bg-slate-900/95 backdrop-blur md:hidden"
          aria-label="Mobile tactical navigation"
        >
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeSection === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onSelectSection(item.id)}
                className={`flex min-w-[64px] flex-1 flex-col items-center justify-center gap-1 py-2 text-[11px] font-medium ${
                  active ? "text-sky-300" : "text-slate-400"
                }`}
              >
                <Icon className="h-4 w-4" />
                <span>{item.shortLabel}</span>
              </button>
            );
          })}
        </nav>
      </div>
    </div>
  );
}
