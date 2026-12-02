import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Download, ShieldCheck } from "lucide-react";
import { recordsApi } from "../services/api";
import { AuthImage } from "../components/AuthImage";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import { StatusBadge } from "../components/StatusBadge";

export const DiagnosisReportPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [report, setReport] = useState<any>(null);
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    if (!id) return;
    recordsApi.reportJson(id).then(setReport);
  }, [id]);

  const handleExportPdf = async () => {
    if (!id || !report) return;
    setDownloading(true);
    try {
      await recordsApi.downloadReportPdf(id, report.record.record_code);
    } finally {
      setDownloading(false);
    }
  };

  if (!report) {
    return <div className="p-8 text-sm text-slate-500">Loading diagnostic report...</div>;
  }

  const { record, ai_findings, clinician_review, image } = report;

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-xs font-semibold text-teal-600 dark:text-teal-400">
            {record.record_code}
          </div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Structured Diagnostic Decision-Support Report
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Patient Pseudo ID: <span className="font-mono">{report.patient_pseudo_id}</span> • Scan
            Date: {image.scan_date}
          </p>
        </div>

        <div className="flex gap-2">
          <Link to={`/blockchain/verify?recordId=${record.id}`} className="btn-secondary">
            <ShieldCheck className="w-4 h-4" />
            Verify Integrity
          </Link>
          <button onClick={handleExportPdf} disabled={downloading} className="btn-primary">
            <Download className="w-4 h-4" />
            {downloading ? "Generating PDF..." : "Export PDF Report"}
          </button>
        </div>
      </div>

      <DisclaimerBanner />

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="card p-5 space-y-3">
          <div className="text-xs font-semibold uppercase text-slate-500">
            AI-Generated Findings (Decision Support Only)
          </div>
          <div className="flex items-center gap-3">
            <StatusBadge status={ai_findings.predicted_class} />
            <span className="text-xl font-bold">
              {(ai_findings.confidence * 100).toFixed(2)}% confidence
            </span>
          </div>
          <div className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
            <div>Architecture: {ai_findings.architecture}</div>
            <div>Model Version: {ai_findings.model_version}</div>
            <div>Inference Time: {ai_findings.inference_time_ms} ms</div>
          </div>
        </div>

        <div className="card p-5 space-y-3">
          <div className="text-xs font-semibold uppercase text-slate-500">
            Clinician-Confirmed Assessment
          </div>
          <div className="flex items-center gap-3">
            <StatusBadge status={clinician_review.status} />
            <span className="text-xl font-bold">{clinician_review.confirmed_assessment}</span>
          </div>
          <div className="text-sm text-slate-600 dark:text-slate-400 space-y-1">
            <div>Reviewing Clinician: {clinician_review.doctor_name}</div>
            <div>Notes: {clinician_review.notes || "No clinical notes recorded."}</div>
          </div>
        </div>
      </div>

      <div className="card p-5 space-y-3">
        <h2 className="font-semibold">Explainable AI (Grad-CAM) Artifacts</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <div className="text-xs text-slate-500 mb-1">Original Input</div>
            <AuthImage
              apiPath={`/ai/analyses/${ai_findings.analysis_id}/gradcam/original`}
              alt="Original"
              className="w-full rounded-lg border border-slate-200 dark:border-slate-700"
            />
          </div>
          <div>
            <div className="text-xs text-slate-500 mb-1">Grad-CAM Heatmap</div>
            <AuthImage
              apiPath={`/ai/analyses/${ai_findings.analysis_id}/gradcam/heatmap`}
              alt="Heatmap"
              className="w-full rounded-lg border border-slate-200 dark:border-slate-700"
            />
          </div>
          <div>
            <div className="text-xs text-slate-500 mb-1">Overlaid Explanation</div>
            <AuthImage
              apiPath={`/ai/analyses/${ai_findings.analysis_id}/gradcam/overlay`}
              alt="Overlay"
              className="w-full rounded-lg border border-slate-200 dark:border-slate-700"
            />
          </div>
        </div>
      </div>

      <div className="card p-5 space-y-2">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold">Blockchain Cryptographic Integrity Reference</h2>
          <StatusBadge status={record.blockchain_verification_status} />
        </div>
        <div className="text-xs font-mono space-y-1 text-slate-600 dark:text-slate-300 break-all">
          <div>Canonical Record SHA-256: {record.record_hash}</div>
          <div>Image SHA-256: {image.sha256_hash}</div>
          <div>Blockchain Tx Hash: {record.blockchain_tx_hash || "Not yet anchored on-chain"}</div>
        </div>
      </div>
    </div>
  );
};
