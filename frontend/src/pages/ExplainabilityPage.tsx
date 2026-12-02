import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { aiApi } from "../services/api";
import type { AIAnalysis } from "../types";
import { AuthImage } from "../components/AuthImage";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import { StatusBadge } from "../components/StatusBadge";

export const ExplainabilityPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [analysis, setAnalysis] = useState<AIAnalysis | null>(null);

  useEffect(() => {
    if (!id) return;
    aiApi.getAnalysis(id).then(setAnalysis);
  }, [id]);

  if (!analysis) {
    return <div className="p-8 text-sm text-slate-500">Loading Grad-CAM visualization...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Explainable AI (Grad-CAM) Visualization
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Model: {analysis.model_version} • Inference time: {analysis.inference_time_ms} ms
          </p>
        </div>
        <div className="flex items-center gap-3">
          <StatusBadge status={analysis.predicted_class} />
          <span className="text-lg font-bold">{(analysis.confidence * 100).toFixed(2)}%</span>
        </div>
      </div>

      <DisclaimerBanner />

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="card p-4 space-y-2">
          <div className="text-sm font-semibold">1. Original Medical Image</div>
          <AuthImage
            apiPath={`/ai/analyses/${analysis.id}/gradcam/original`}
            alt="Original radiograph"
            className="w-full rounded-lg border border-slate-200 dark:border-slate-700"
          />
          <p className="text-xs text-slate-500">
            Preprocessed 224×224 input radiograph evaluated by {analysis.architecture}.
          </p>
        </div>

        <div className="card p-4 space-y-2">
          <div className="text-sm font-semibold">2. Grad-CAM Saliency Heatmap</div>
          <AuthImage
            apiPath={`/ai/analyses/${analysis.id}/gradcam/heatmap`}
            alt="Grad-CAM heatmap"
            className="w-full rounded-lg border border-slate-200 dark:border-slate-700"
          />
          <p className="text-xs text-slate-500">
            Gradient-weighted class activation map from the final convolutional block.
          </p>
        </div>

        <div className="card p-4 space-y-2">
          <div className="text-sm font-semibold">3. Overlaid Saliency Explanation</div>
          <AuthImage
            apiPath={`/ai/analyses/${analysis.id}/gradcam/overlay`}
            alt="Grad-CAM overlay"
            className="w-full rounded-lg border border-slate-200 dark:border-slate-700"
          />
          <p className="text-xs text-slate-500">
            Warmer colors indicate higher spatial attribution toward class "{analysis.predicted_class}
            ".
          </p>
        </div>
      </div>

      <div className="card p-5 space-y-3">
        <h2 className="font-semibold">Class Probability Breakdown</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {Object.entries(analysis.probabilities_json).map(([label, score]) => (
            <div key={label} className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/70">
              <div className="flex justify-between text-sm font-medium mb-1">
                <span>{label}</span>
                <span>{(score * 100).toFixed(2)}%</span>
              </div>
              <div className="h-2.5 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                <div
                  className={`h-full ${label === "Pneumonia" ? "bg-rose-500" : "bg-teal-500"}`}
                  style={{ width: `${Math.round(score * 100)}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
