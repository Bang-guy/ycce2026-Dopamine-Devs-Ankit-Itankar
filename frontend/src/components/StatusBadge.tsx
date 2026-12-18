import type { RiskTone } from "../services/types";

interface StatusBadgeProps {
  tone: RiskTone;
  label: string;
  pulse?: boolean;
}

const TONE_STYLES: Record<RiskTone, string> = {
  RED: "border-red-500/60 bg-red-950/70 text-red-200",
  AMBER: "border-amber-500/60 bg-amber-950/70 text-amber-200",
  GREEN: "border-emerald-500/60 bg-emerald-950/70 text-emerald-200",
  BLUE: "border-sky-500/60 bg-sky-950/70 text-sky-200",
};

const DOT_STYLES: Record<RiskTone, string> = {
  RED: "bg-red-400",
  AMBER: "bg-amber-400",
  GREEN: "bg-emerald-400",
  BLUE: "bg-sky-400",
};

export function StatusBadge({ tone, label, pulse = false }: StatusBadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 text-xs font-semibold tracking-wide uppercase ${TONE_STYLES[tone]}`}
    >
      <span
        className={`h-2 w-2 rounded-full ${DOT_STYLES[tone]} ${pulse ? "animate-pulse" : ""}`}
      />
      {label}
    </span>
  );
}
