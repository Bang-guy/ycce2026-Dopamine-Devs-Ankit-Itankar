import { useEffect, useState } from "react";
import { Download, FileText } from "lucide-react";

import { StatusBadge } from "../components/StatusBadge";
import { ApiError, rescueApi } from "../services/api";
import type { MissionReportResponse, MissionResponse } from "../services/types";

interface ReportsPageProps {
  mission: MissionResponse | null;
}

function downloadBlob(filename: string, content: string, mimeType: string) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export function ReportsPage({ mission }: ReportsPageProps) {
  const [report, setReport] = useState<MissionReportResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!mission) {
      setReport(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    rescueApi
      .getMissionReport(mission.mission_id)
      .then((res) => {
        if (!cancelled) setReport(res);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err instanceof ApiError ? err.message : "Failed to load mission report."
          );
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [mission]);

  if (!mission) {
    return (
      <div className="rounded-lg border border-amber-500/40 bg-slate-900/70 p-6 text-sm text-slate-300">
        Select or create a mission in <strong>Overview & Missions</strong> to generate a local Mission Report.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <FileText className="h-5 w-5 text-sky-400" />
            <div>
              <h2 className="text-base font-semibold text-slate-100">
                Local Mission & Evaluation Report — {mission.mission_id}
              </h2>
              <p className="text-xs text-slate-400">
                Compiled strictly from persisted SQLite records on PC 1 (zero external calls)
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge tone="BLUE" label="READ-ONLY AUDIT" />
            {report && (
              <>
                <button
                  type="button"
                  onClick={() =>
                    downloadBlob(
                      `${mission.mission_id}_report.md`,
                      report.markdown,
                      "text/markdown"
                    )
                  }
                  className="inline-flex items-center gap-1.5 rounded border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-semibold text-slate-100 hover:bg-slate-700"
                >
                  <Download className="h-3.5 w-3.5" />
                  Export .md
                </button>
                <button
                  type="button"
                  onClick={() =>
                    downloadBlob(
                      `${mission.mission_id}_report.json`,
                      JSON.stringify(report, null, 2),
                      "application/json"
                    )
                  }
                  className="inline-flex items-center gap-1.5 rounded border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-semibold text-slate-100 hover:bg-slate-700"
                >
                  <Download className="h-3.5 w-3.5" />
                  Export .json
                </button>
              </>
            )}
          </div>
        </div>

        {loading && <p className="text-xs text-slate-400">Compiling report from SQLite...</p>}
        {error && (
          <div className="rounded border border-red-500/50 bg-red-950/50 p-3 text-xs text-red-200">
            {error}
          </div>
        )}

        {report && (
          <pre className="max-h-[32rem] overflow-auto rounded-lg border border-slate-800 bg-slate-950 p-4 font-mono text-xs leading-relaxed text-slate-200 whitespace-pre-wrap">
            {report.markdown}
          </pre>
        )}
      </section>
    </div>
  );
}
