import { useEffect, useState } from "react";
import { Download, FileText, MessageSquare, Send } from "lucide-react";

import { StatusBadge } from "../components/StatusBadge";
import { ApiError, rescueApi } from "../services/api";
import type {
  AssistantQueryResponse,
  MissionReportResponse,
  MissionResponse,
} from "../services/types";

interface ReportsPageProps {
  mission: MissionResponse | null;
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

export function ReportsPage({ mission }: ReportsPageProps) {
  const [report, setReport] = useState<MissionReportResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [qaError, setQaError] = useState<string | null>(null);
  const [qaResult, setQaResult] = useState<AssistantQueryResponse | null>(null);

  useEffect(() => {
    setQaResult(null);
    setQaError(null);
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
        Select or create a mission in <strong>Overview & Missions</strong> to query the Advisory Assistant and generate a local Mission Report.
      </div>
    );
  }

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
    </div>
  );
}
