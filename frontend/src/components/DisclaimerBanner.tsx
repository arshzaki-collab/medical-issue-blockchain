import React from "react";
import { AlertTriangle } from "lucide-react";

export const DisclaimerBanner: React.FC<{ compact?: boolean }> = ({ compact = false }) => (
  <div
    className={`rounded-xl border border-amber-300/80 dark:border-amber-700/60 bg-amber-50/90 dark:bg-amber-950/30 text-amber-900 dark:text-amber-200 ${
      compact ? "px-3.5 py-2.5 text-xs" : "p-4 text-sm"
    } flex items-start gap-3`}
  >
    <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-600 dark:text-amber-400" />
    <div>
      <span className="font-semibold">Academic Research Prototype Notice:</span> Predictions and
      Grad-CAM heatmaps are AI decision-support explanations, not clinically validated medical
      diagnoses. Clinician review is required before saving any EHR record.
    </div>
  </div>
);
