import React, { useEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";
import { aiApi, blockchainApi } from "../services/api";
import type { AIModelInfo, BlockchainStatus } from "../types";
import { StatusBadge } from "../components/StatusBadge";
import { useTheme } from "../context/ThemeContext";

export const SettingsPage: React.FC = () => {
  const { theme, toggleTheme } = useTheme();
  const [models, setModels] = useState<AIModelInfo[]>([]);
  const [evaluations, setEvaluations] = useState<any>(null);
  const [bcStatus, setBcStatus] = useState<BlockchainStatus | null>(null);

  useEffect(() => {
    Promise.all([aiApi.models(), aiApi.evaluations(), blockchainApi.status()]).then(
      ([mdls, ev, bc]) => {
        setModels(mdls);
        setEvaluations(ev);
        setBcStatus(bc);
      }
    );
  }, []);

  const evalEntries = Object.values(evaluations?.models || {}) as any[];

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          System Settings, AI Model Registry & Evaluations
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Inspect trained deep learning checkpoints, test-set evaluation metrics, and node status
        </p>
      </div>

      <div className="card p-5 flex items-center justify-between">
        <div>
          <div className="font-semibold">Interface Appearance</div>
          <div className="text-sm text-slate-500">
            Currently using {theme === "light" ? "Light Mode" : "Dark Mode"}
          </div>
        </div>
        <button onClick={toggleTheme} className="btn-secondary">
          {theme === "light" ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}
          Switch to {theme === "light" ? "Dark" : "Light"} Mode
        </button>
      </div>

      <div className="card p-5 space-y-4">
        <h2 className="font-semibold">AI Model Registry & Extensible Modalities</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 dark:bg-slate-800/70 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-3 py-2.5">Modality</th>
                <th className="px-3 py-2.5">Architecture</th>
                <th className="px-3 py-2.5">Version</th>
                <th className="px-3 py-2.5">Status</th>
                <th className="px-3 py-2.5">Test Accuracy / AUC</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {models.map((m, idx) => (
                <tr key={`${m.modality}-${m.architecture}-${idx}`}>
                  <td className="px-3 py-2.5 font-medium">{m.modality_name}</td>
                  <td className="px-3 py-2.5 font-mono text-xs">{m.architecture}</td>
                  <td className="px-3 py-2.5 font-mono text-xs">{m.model_version}</td>
                  <td className="px-3 py-2.5">
                    <StatusBadge status={m.status} />
                  </td>
                  <td className="px-3 py-2.5 text-xs">
                    {m.test_metrics
                      ? `${(m.test_metrics.accuracy * 100).toFixed(2)}% / ${(
                          m.test_metrics.roc_auc * 100
                        ).toFixed(2)}%`
                      : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {evalEntries.length > 0 && (
        <div className="card p-5 space-y-4">
          <h2 className="font-semibold">Real Test-Set Model Comparison (ResNet50 vs EfficientNet-B0)</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {evalEntries.map((ev) => (
              <div
                key={ev.architecture}
                className="p-4 rounded-lg border border-slate-200 dark:border-slate-800 space-y-2"
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold uppercase">{ev.architecture}</span>
                  <span className="text-xs font-mono text-slate-500">{ev.model_version}</span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div>Accuracy: {(ev.metrics.accuracy * 100).toFixed(2)}%</div>
                  <div>ROC-AUC: {(ev.metrics.roc_auc * 100).toFixed(2)}%</div>
                  <div>Precision: {(ev.metrics.precision * 100).toFixed(2)}%</div>
                  <div>Recall: {(ev.metrics.recall * 100).toFixed(2)}%</div>
                  <div>F1-Score: {(ev.metrics.f1_score * 100).toFixed(2)}%</div>
                  <div>Sensitivity: {(ev.metrics.sensitivity * 100).toFixed(2)}%</div>
                  <div>Specificity: {(ev.metrics.specificity * 100).toFixed(2)}%</div>
                  <div>Test N: {ev.metrics.support?.total}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {bcStatus && (
        <div className="card p-5 space-y-2 text-xs">
          <h2 className="font-semibold text-sm">Blockchain Infrastructure</h2>
          <div>RPC Endpoint: {bcStatus.rpc_url}</div>
          <div>Chain ID: {bcStatus.chain_id}</div>
          <div className="font-mono">Contract: {bcStatus.contract_address || "Not deployed"}</div>
          <div>Signer Authorized: {bcStatus.signer_authorized ? "Yes" : "No"}</div>
        </div>
      )}
    </div>
  );
};
