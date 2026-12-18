import { ShieldAlert } from "lucide-react";

export function SafetyDisclaimer() {
  return (
    <div className="flex items-start gap-2.5 rounded-lg border border-amber-500/40 bg-amber-950/30 px-4 py-2.5 text-xs text-amber-100">
      <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
      <p className="leading-relaxed">
        <strong className="font-semibold text-amber-200">OPERATIONAL SAFETY NOTICE:</strong>{" "}
        SUB-SURFACE is an offline decision-support prototype. Missing or unavailable sensor/structural data is never treated as SAFE, and simulation checks (including GREEN classifications) do not authorize physical rubble removal without qualified rescue engineering verification.
      </p>
    </div>
  );
}
