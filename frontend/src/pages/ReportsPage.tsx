import { useEffect, useState } from "react";
import { ClipboardCheck, Download, FileText, MessageSquare, Send, Trash2 } from "lucide-react";

import { StatusBadge } from "../components/StatusBadge";
import { ApiError, rescueApi } from "../services/api";
import type {
  AssistantQueryResponse,
  DetectionResultResponse,
  MissionReportResponse,
  MissionResponse,
  OutcomeCategory,
  OutcomeSummaryResponse,
} from "../services/types";

interface ReportsPageProps {
  mission: MissionResponse | null;
  detection: DetectionResultResponse | null;
  onOutcomeChanged?: () => Promise<void>;
}

const QUICK_PROMPTS = [
  "Summarize the mission",
  "What are the incomplete AMBER blocks?",
  "Explain the shoring FoS",
  "Check Life Detection status",
];

function downloadBlob(filename: string, content: string, mimeType: string) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export function ReportsPage({ mission, detection, onOutcomeChanged }: ReportsPageProps) {
  const [report, setReport] = useState<MissionReportResponse | null>(null);
  const [outcomes, setOutcomes] = useState<OutcomeSummaryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [qaError, setQaError] = useState<string | null>(null);
  const [qaResult, setQaResult] = useState<AssistantQueryResponse | null>(null);

  const [zoneId, setZoneId] = useState(detection?.zone_id ?? "ZONE_A");
  const [category, setCategory] = useState<OutcomeCategory>("PERSON_FOUND");
  const [peopleCount, setPeopleCount] = useState("1");
  const [distanceErr, setDistanceErr] = useState("0.42");
  const [outcomeNotes, setOutcomeNotes] = useState("");
  const [savingOutcome, setSavingOutcome] = useState(false);
  const [outcomeError, setOutcomeError] = useState<string | null>(null);

  useEffect(() => {
    setQaResult(null);
    setQaError(null);
    setOutcomeError(null);
    if (!mission) {
      setReport(null);
      setOutcomes(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    Promise.all([
      rescueApi.getMissionReport(mission.mission_id),
      rescueApi.getOutcomes(mission.mission_id),
    ])
      .then(([rep, out]) => {
        if (!cancelled) {
          setReport(rep);
          setOutcomes(out);
        }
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
        Select or create a mission in <strong>Overview & Missions</strong> to query the Advisory Assistant, inspect Stage 7 Mission Reports, and record Stage 8 simulated outcomes.
      </div>
    );
  }

  const handleRecordOutcome = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingOutcome(true);
    setOutcomeError(null);
    try {
      const updated = await rescueApi.recordOutcome(mission.mission_id, {
        zone_id: zoneId.trim() || undefined,
        detection_detected: category !== "MISSED_PERSON_FOUND",
        estimated_coordinates: detection?.coordinates ?? null,
        distance_error_m: distanceErr ? Number(distanceErr) : null,
        outcome_category: category,
        people_found_count: category === "NOBODY_THERE" ? 0 : Number(peopleCount) || 1,
        notes: outcomeNotes,
        data_source: "simulated",
      });
      setOutcomes(updated);
      setOutcomeNotes("");
      const refreshedReport = await rescueApi.getMissionReport(mission.mission_id);
      setReport(refreshedReport);
      await onOutcomeChanged?.();
    } catch (err) {
      setOutcomeError(
        err instanceof ApiError ? err.message : "Failed to record simulated outcome."
      );
    } finally {
      setSavingOutcome(false);
    }
  };

  const handleDeleteOutcome = async (entryId: number) => {
    setOutcomeError(null);
    try {
      const updated = await rescueApi.deleteOutcome(mission.mission_id, entryId);
      setOutcomes(updated);
      const refreshedReport = await rescueApi.getMissionReport(mission.mission_id);
      setReport(refreshedReport);
      await onOutcomeChanged?.();
    } catch (err) {
      setOutcomeError(
        err instanceof ApiError ? err.message : "Failed to delete outcome entry."
      );
    }
  };

  const handleAsk = async (promptText: string) => {
    const trimmed = promptText.trim();
    if (!trimmed) return;
    setAsking(true);
    setQaError(null);
    try {
      const res = await rescueApi.queryAssistant(mission.mission_id, trimmed);
      setQaResult(res);
    } catch (err) {
      setQaError(
        err instanceof ApiError ? err.message : "Advisory assistant query failed."
      );
    } finally {
      setAsking(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* Grounded Read-Only Advisory Q&A */}
      <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <MessageSquare className="h-5 w-5 text-sky-400" />
            <div>
              <h2 className="text-base font-semibold text-slate-100">
                Offline Advisory Assistant — {mission.mission_id}
              </h2>
              <p className="text-xs text-slate-400">
                Grounded strictly in stored SQLite records & local SOP docs (never invents safety values)
              </p>
            </div>
          </div>
          <StatusBadge tone="AMBER" label="ADVISORY ONLY" />
        </div>

        <div className="flex flex-wrap gap-2">
          {QUICK_PROMPTS.map((q) => (
            <button
              key={q}
              type="button"
              disabled={asking}
              onClick={() => {
                setQuestion(q);
                void handleAsk(q);
              }}
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-slate-300 hover:border-sky-500/60 hover:text-sky-200 disabled:opacity-50"
            >
              {q}
            </button>
          ))}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            void handleAsk(question);
          }}
          className="flex gap-2"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about a block (e.g., 'Why is B01 AMBER?'), shoring FoS, or mission summary..."
            className="flex-1 rounded border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100 placeholder:text-slate-500 focus:border-sky-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={asking || !question.trim()}
            className="inline-flex items-center gap-1.5 rounded bg-sky-600 px-3 py-2 text-xs font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
          >
            <Send className="h-3.5 w-3.5" />
            {asking ? "Checking..." : "Ask"}
          </button>
        </form>

        {qaError && (
          <div className="rounded border border-red-500/50 bg-red-950/50 p-3 text-xs text-red-200">
            {qaError}
          </div>
        )}

        {qaResult && (
          <div className="rounded-lg border border-slate-800 bg-slate-950/80 p-3.5 space-y-2 text-xs">
            <p className="text-slate-100 leading-relaxed">{qaResult.answer}</p>
            <p className="text-amber-300">{qaResult.advisory_notice}</p>
            {qaResult.citations.length > 0 && (
              <div className="border-t border-slate-800 pt-2 text-[11px] text-slate-400 space-y-1">
                <strong className="text-slate-300">Sources:</strong>
                {qaResult.citations.map((c, idx) => (
                  <div key={idx} className="font-mono">
                    [{c.source_type}] {c.reference}: {c.excerpt}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </section>

      {/* Markdown & JSON Report Export */}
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

      {/* Stage 8 Outcome Feedback & Simulated Evaluation Metrics */}
      <section className="rounded-lg border border-amber-500/40 bg-slate-900/70 p-4 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ClipboardCheck className="h-5 w-5 text-amber-400" />
            <div>
              <h2 className="text-base font-semibold text-slate-100">
                Stage 8: Post-Rescue Outcome Feedback — {mission.mission_id}
              </h2>
              <p className="text-xs text-amber-300">
                {outcomes?.simulated_notice ?? "SIMULATED DATA — Recorded at hackathon for evaluation; NOT real-world rescue validation."}
              </p>
            </div>
          </div>
          <StatusBadge tone="AMBER" label="SIMULATED DATA ONLY" />
        </div>

        <form onSubmit={(e) => void handleRecordOutcome(e)} className="grid gap-2 sm:grid-cols-6 items-end rounded border border-slate-800 bg-slate-950/60 p-3 text-xs">
          <div>
            <label className="block text-[11px] text-slate-400 mb-1">Zone ID</label>
            <input
              type="text"
              value={zoneId}
              onChange={(e) => setZoneId(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5 font-mono text-slate-100"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="block text-[11px] text-slate-400 mb-1">Outcome Category (Simulated)</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value as OutcomeCategory)}
              className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-slate-100"
            >
              <option value="PERSON_FOUND">Person Found (Correct Detection)</option>
              <option value="NOBODY_THERE">Nobody There (False Alarm)</option>
              <option value="MISSED_PERSON_FOUND">Person Found Where Nothing Detected (Missed)</option>
            </select>
          </div>
          <div>
            <label className="block text-[11px] text-slate-400 mb-1">Error Dist (m)</label>
            <input
              type="number"
              min="0"
              step="0.01"
              value={distanceErr}
              onChange={(e) => setDistanceErr(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5 font-mono text-slate-100"
            />
          </div>
          <div>
            <label className="block text-[11px] text-slate-400 mb-1">Rescued Count</label>
            <input
              type="number"
              min="0"
              value={category === "NOBODY_THERE" ? "0" : peopleCount}
              disabled={category === "NOBODY_THERE"}
              onChange={(e) => setPeopleCount(e.target.value)}
              className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5 font-mono text-slate-100 disabled:opacity-50"
            />
          </div>
          <button
            type="submit"
            disabled={savingOutcome}
            className="rounded bg-sky-600 px-3 py-1.5 font-semibold text-white hover:bg-sky-500 disabled:opacity-50"
          >
            {savingOutcome ? "Saving..." : "Log Outcome"}
          </button>
        </form>

        {outcomeError && (
          <div className="rounded border border-red-500/50 bg-red-950/50 p-2.5 text-xs text-red-200">
            {outcomeError}
          </div>
        )}

        {outcomes && (
          <>
            <div className="grid gap-2 sm:grid-cols-4 text-xs">
              <div className="rounded border border-slate-800 bg-slate-950/70 p-2.5">
                <div className="text-slate-400">People Rescued (Sim)</div>
                <div className="font-mono text-lg font-bold text-emerald-300">
                  {outcomes.metrics.people_rescued}
                </div>
              </div>
              <div className="rounded border border-slate-800 bg-slate-950/70 p-2.5">
                <div className="text-slate-400">Correct / Wrong / Missed</div>
                <div className="font-mono text-sm font-bold text-slate-100">
                  {outcomes.metrics.correct_detections} / {outcomes.metrics.wrong_detections} / {outcomes.metrics.missed_detections}
                </div>
                <div className="text-[11px] text-slate-400">
                  False Alarms: {outcomes.metrics.false_alarms}
                </div>
              </div>
              <div className="rounded border border-slate-800 bg-slate-950/70 p-2.5">
                <div className="text-slate-400">Precision / Recall (Sim)</div>
                <div className="font-mono text-sm font-bold text-sky-300">
                  {outcomes.metrics.precision !== null ? `${(outcomes.metrics.precision * 100).toFixed(1)}%` : "N/A"} /{" "}
                  {outcomes.metrics.recall !== null ? `${(outcomes.metrics.recall * 100).toFixed(1)}%` : "N/A"}
                </div>
              </div>
              <div className="rounded border border-slate-800 bg-slate-950/70 p-2.5">
                <div className="text-slate-400">Mean Loc Error (Sim)</div>
                <div className="font-mono text-lg font-bold text-slate-100">
                  {outcomes.metrics.mean_localization_error_m !== null
                    ? `${outcomes.metrics.mean_localization_error_m.toFixed(3)} m`
                    : "N/A"}
                </div>
              </div>
            </div>

            {outcomes.entries.length > 0 && (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-800 text-slate-400 uppercase">
                    <tr>
                      <th className="py-1.5 pr-3">Zone</th>
                      <th className="py-1.5 pr-3">Category (Simulated)</th>
                      <th className="py-1.5 pr-3">Rescued</th>
                      <th className="py-1.5 pr-3">Error (m)</th>
                      <th className="py-1.5 pr-3">Source</th>
                      <th className="py-1.5">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/80">
                    {outcomes.entries.map((e) => (
                      <tr key={e.id} className="text-slate-200">
                        <td className="py-1.5 pr-3 font-mono">{e.zone_id ?? "-"}</td>
                        <td className="py-1.5 pr-3 font-mono">{e.outcome_category}</td>
                        <td className="py-1.5 pr-3 font-mono">{e.people_found_count}</td>
                        <td className="py-1.5 pr-3 font-mono">
                          {e.distance_error_m !== null ? e.distance_error_m.toFixed(3) : "N/A"}
                        </td>
                        <td className="py-1.5 pr-3">
                          <StatusBadge tone="AMBER" label="SIMULATED" />
                        </td>
                        <td className="py-1.5">
                          <button
                            type="button"
                            onClick={() => void handleDeleteOutcome(e.id)}
                            title="Delete entry"
                            className="rounded border border-slate-700 p-1 text-slate-400 hover:border-red-500/60 hover:text-red-300"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </section>
    </div>
  );
}
