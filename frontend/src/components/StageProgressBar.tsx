import type { MissionStageName } from "../services/types";

interface StageMeta {
  id: MissionStageName;
  short: string;
  title: string;
  section: "overview" | "triage" | "detection" | "structural" | "planning" | "reports" | "settings";
}

const STAGES: StageMeta[] = [
  { id: "STAGE_1_MACRO_TRIAGE", short: "1. Triage", title: "Stage 1: Macro Triage", section: "triage" },
  { id: "STAGE_2_PRECHECK", short: "2. Pre-Check", title: "Stage 2: Structural Pre-Check", section: "structural" },
  { id: "STAGE_3_SENSOR_SURVEY", short: "3. Survey", title: "Stage 3: Sensor Survey", section: "detection" },
  { id: "STAGE_4_LOCALIZATION", short: "4. 3D Loc", title: "Stage 4: 3D Localization", section: "detection" },
  { id: "STAGE_5_VICTIM_REANALYSIS", short: "5. Re-Check", title: "Stage 5: Victim Re-Analysis", section: "structural" },
  { id: "STAGE_6_EXTRACTION_PLAN", short: "6. Extract", title: "Stage 6: Extraction Plan", section: "planning" },
  { id: "STAGE_7_MISSION_REPORT", short: "7. Report", title: "Stage 7: Mission Report", section: "reports" },
  { id: "STAGE_8_OUTCOME_FEEDBACK", short: "8. Outcome", title: "Stage 8: Outcome Feedback", section: "reports" },
];

interface StageProgressBarProps {
  completedStages: MissionStageName[];
  onNavigateStage?: (section: StageMeta["section"]) => void;
}

export function StageProgressBar({
  completedStages,
  onNavigateStage,
}: StageProgressBarProps) {
  const doneSet = new Set(completedStages);

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900/80 px-3 py-2">
      <div className="mb-1.5 flex items-center justify-between text-[11px] text-slate-400">
        <span className="font-semibold uppercase tracking-wider text-slate-300">
          8-Stage Mission Loop
        </span>
        <span className="font-mono">
          {completedStages.length}/8 stages recorded
        </span>
      </div>
      <div className="grid grid-cols-4 gap-1.5 sm:grid-cols-8">
        {STAGES.map((stage) => {
          const done = doneSet.has(stage.id);
          return (
            <button
              key={stage.id}
              type="button"
              title={stage.title}
              onClick={() => onNavigateStage?.(stage.section)}
              className={`rounded border px-2 py-1 text-left text-[11px] font-medium transition ${
                done
                  ? "border-emerald-500/50 bg-emerald-950/50 text-emerald-200 hover:bg-emerald-900/60"
                  : "border-slate-800 bg-slate-950/70 text-slate-400 hover:border-slate-700 hover:text-slate-200"
              }`}
            >
              <div className="truncate">{stage.short}</div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
