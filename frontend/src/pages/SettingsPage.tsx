import { useState } from "react";
import { RotateCcw, Settings as SettingsIcon } from "lucide-react";

import { StatusBadge } from "../components/StatusBadge";
import type { HealthResponse, SolverSettings } from "../services/types";

export const DEFAULT_SOLVER_SETTINGS: SolverSettings = {
  density_kg_m3: 2400.0,
  contact_stiffness_n_m: 1_000_000.0,
  gravity_m_s2: 9.81,
  load_kg: 200.0,
};

interface SettingsPageProps {
  health: HealthResponse | null;
  solverSettings: SolverSettings;
  onUpdateSolverSettings: (next: SolverSettings) => void;
}

export function SettingsPage({
  health,
  solverSettings,
  onUpdateSolverSettings,
}: SettingsPageProps) {
  const [density, setDensity] = useState(String(solverSettings.density_kg_m3));
  const [stiffness, setStiffness] = useState(String(solverSettings.contact_stiffness_n_m));
  const [gravity, setGravity] = useState(String(solverSettings.gravity_m_s2));
  const [loadKg, setLoadKg] = useState(String(solverSettings.load_kg));
  const [savedNotice, setSavedNotice] = useState(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    const next: SolverSettings = {
      density_kg_m3: Math.max(100, Number(density) || 2400),
      contact_stiffness_n_m: Math.max(1000, Number(stiffness) || 1_000_000),
      gravity_m_s2: Math.max(0.1, Number(gravity) || 9.81),
      load_kg: Math.max(10, Number(loadKg) || 200),
    };
    onUpdateSolverSettings(next);
    setSavedNotice(true);
    window.setTimeout(() => setSavedNotice(false), 2500);
  };

  const handleReset = () => {
    setDensity(String(DEFAULT_SOLVER_SETTINGS.density_kg_m3));
    setStiffness(String(DEFAULT_SOLVER_SETTINGS.contact_stiffness_n_m));
    setGravity(String(DEFAULT_SOLVER_SETTINGS.gravity_m_s2));
    setLoadKg(String(DEFAULT_SOLVER_SETTINGS.load_kg));
    onUpdateSolverSettings(DEFAULT_SOLVER_SETTINGS);
  };

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <SettingsIcon className="h-5 w-5 text-sky-400" />
            <h2 className="text-base font-semibold text-slate-100">
              Structural Solver Parameters (PC 1 Local)
            </h2>
          </div>
          {savedNotice && <StatusBadge tone="GREEN" label="SAVED" />}
        </div>

        <form onSubmit={handleSave} className="space-y-3 text-xs">
          <div>
            <label className="block text-slate-300 mb-1">
              Concrete Density (kg/m³)
            </label>
            <input
              type="number"
              min="100"
              step="50"
              value={density}
              onChange={(e) => setDensity(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-slate-100"
            />
          </div>

          <div>
            <label className="block text-slate-300 mb-1">
              Spring Contact Stiffness (N/m)
            </label>
            <input
              type="number"
              min="1000"
              step="50000"
              value={stiffness}
              onChange={(e) => setStiffness(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-slate-100"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-slate-300 mb-1">Gravity (m/s²)</label>
              <input
                type="number"
                min="0.1"
                step="0.01"
                value={gravity}
                onChange={(e) => setGravity(e.target.value)}
                className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-slate-100"
              />
            </div>

            <div>
              <label className="block text-slate-300 mb-1">
                Rescuer Load (kg)
              </label>
              <input
                type="number"
                min="10"
                step="10"
                value={loadKg}
                onChange={(e) => setLoadKg(e.target.value)}
                className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-slate-100"
              />
            </div>
          </div>

          <div className="flex flex-wrap gap-2 pt-1">
            <button
              type="submit"
              className="rounded bg-sky-600 px-4 py-2 text-xs font-semibold text-white hover:bg-sky-500"
            >
              Apply Solver Settings
            </button>
            <button
              type="button"
              onClick={handleReset}
              className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-800 px-3 py-2 text-xs text-slate-200 hover:bg-slate-700"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Reset Defaults
            </button>
          </div>
        </form>
      </section>

      <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-3 text-xs">
        <h3 className="text-base font-semibold text-slate-100">
          Local System & Service Diagnostics
        </h3>

        {health ? (
          <div className="space-y-2.5 text-slate-300">
            <div className="rounded border border-slate-800 bg-slate-950/70 p-3 space-y-1">
              <div>
                <strong>Service:</strong> {health.service} v{health.version}
              </div>
              <div>
                <strong>Offline Ready:</strong> {String(health.offline_ready)}
              </div>
              <div>
                <strong>SQLite Path:</strong>{" "}
                <span className="font-mono text-sky-300">{health.database.path}</span>
              </div>
            </div>

            <div className="rounded border border-slate-800 bg-slate-950/70 p-3 space-y-1">
              <div>
                <strong>Structural Engine:</strong> {health.engines.structural.mode} —{" "}
                {health.engines.structural.detail}
              </div>
              <div>
                <strong>Structural URL:</strong>{" "}
                <span className="font-mono">{health.engines.structural.url ?? "N/A"}</span>
              </div>
              <div>
                <strong>Life Detection (PC 2):</strong>{" "}
                {health.engines.life_detection.mode} —{" "}
                {health.engines.life_detection.detail}
              </div>
            </div>
          </div>
        ) : (
          <p className="text-amber-300">
            PC 1 backend health diagnostics unavailable while disconnected.
          </p>
        )}
      </section>
    </div>
  );
}
