import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Brain, CheckCircle2, FileCheck2, ShieldCheck, Sparkles } from "lucide-react";
import { aiApi, imagesApi, patientsApi, recordsApi } from "../services/api";
import type {
  AIAnalysis,
  AIModelInfo,
  MedicalImage,
  MedicalRecord,
  Patient,
} from "../types";
import { AuthImage } from "../components/AuthImage";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import { StatusBadge } from "../components/StatusBadge";

export const AIAnalysisPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialImageId = searchParams.get("imageId") || "";

  const [patients, setPatients] = useState<Patient[]>([]);
  const [images, setImages] = useState<MedicalImage[]>([]);
  const [models, setModels] = useState<AIModelInfo[]>([]);

  const [selectedImageId, setSelectedImageId] = useState(initialImageId);
  const [architecture, setArchitecture] = useState("efficientnet_b0");

  const [running, setRunning] = useState(false);
  const [analysis, setAnalysis] = useState<AIAnalysis | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Clinician review & EHR save form
  const [reviewStatus, setReviewStatus] = useState("CONFIRMED");
  const [doctorDiagnosis, setDoctorDiagnosis] = useState("");
  const [doctorNotes, setDoctorNotes] = useState("");
  const [anchorOnChain, setAnchorOnChain] = useState(true);
  const [savingRecord, setSavingRecord] = useState(false);
  const [savedRecord, setSavedRecord] = useState<MedicalRecord | null>(null);

  useEffect(() => {
    Promise.all([patientsApi.list(), imagesApi.list(), aiApi.models()]).then(
      ([pts, imgs, mdls]) => {
        setPatients(pts);
        setImages(imgs);
        setModels(mdls);
        if (!initialImageId && imgs.length > 0) {
          setSelectedImageId(imgs[0].id);
        }
      }
    );
  }, [initialImageId]);

  const selectedImage = images.find((i) => i.id === selectedImageId) || null;
  const selectedPatient = selectedImage
    ? patients.find((p) => p.id === selectedImage.patient_id) || null
    : null;
  const activeChestModels = models.filter((m) => m.modality === "chest_xray");
  const chosenModel = activeChestModels.find((m) => m.architecture === architecture);

  const handleRunInference = async () => {
    if (!selectedImageId) return;
    setError(null);
    setRunning(true);
    setSavedRecord(null);
    try {
      const res = await aiApi.analyze({
        image_id: selectedImageId,
        architecture,
        modality: "chest_xray",
      });
      setAnalysis(res);
      setDoctorDiagnosis(res.predicted_class);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail || "AI inference failed. Verify model checkpoint status."
      );
    } finally {
      setRunning(false);
    }
  };

  const handleSaveRecord = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!analysis) return;
    setSavingRecord(true);
    setError(null);
    try {
      const rec = await recordsApi.create({
        analysis_id: analysis.id,
        doctor_review_status: reviewStatus,
        doctor_diagnosis: doctorDiagnosis,
        doctor_notes: doctorNotes,
        anchor_to_blockchain: anchorOnChain,
      });
      setSavedRecord(rec);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to save confirmed medical record.");
    } finally {
      setSavingRecord(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          AI Screening & Clinician Review Workspace
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Execute deep learning inference, inspect Grad-CAM heatmaps, review findings, and anchor
          verified records to the Ethereum EHR ledger.
        </p>
      </div>

      <DisclaimerBanner />

      {error && (
        <div className="p-3.5 rounded-lg bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left column: Scan & Model Selection */}
        <div className="lg:col-span-5 space-y-5">
          <div className="card p-5 space-y-4">
            <h2 className="font-semibold">1. Select Scan & Architecture</h2>

            <div>
              <label className="block text-sm font-medium mb-1">Uploaded Medical Scan</label>
              <select
                value={selectedImageId}
                onChange={(e) => {
                  setSelectedImageId(e.target.value);
                  setAnalysis(null);
                  setSavedRecord(null);
                }}
                className="input-field"
              >
                <option value="">Choose an uploaded scan...</option>
                {images.map((img) => {
                  const pt = patients.find((p) => p.id === img.patient_id);
                  return (
                    <option key={img.id} value={img.id}>
                      {pt ? `${pt.pseudo_id} — ` : ""}
                      {img.original_filename} ({img.scan_date})
                    </option>
                  );
                })}
              </select>
              {images.length === 0 && (
                <p className="text-xs text-slate-500 mt-1">
                  No scans uploaded yet.{" "}
                  <Link to="/upload" className="text-teal-600 hover:underline">
                    Upload a chest X-ray first
                  </Link>
                  .
                </p>
              )}
            </div>

            {selectedPatient && selectedImage && (
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 text-xs space-y-1">
                <div>
                  <span className="font-semibold">Patient:</span> {selectedPatient.pseudo_id} (
                  {selectedPatient.full_name})
                </div>
                <div>
                  <span className="font-semibold">Dimensions:</span> {selectedImage.width}×
                  {selectedImage.height}px • {selectedImage.mime_type}
                </div>
                <div className="font-mono truncate">
                  <span className="font-semibold font-sans">SHA-256:</span>{" "}
                  {selectedImage.sha256_hash}
                </div>
              </div>
            )}

            <div>
              <label className="block text-sm font-medium mb-1">Deep Learning Model</label>
              <div className="grid grid-cols-1 gap-2">
                {activeChestModels.map((m) => (
                  <button
                    key={m.architecture}
                    type="button"
                    onClick={() => setArchitecture(m.architecture)}
                    className={`p-3 rounded-lg border text-left transition ${
                      architecture === m.architecture
                        ? "border-teal-600 bg-teal-50/70 dark:bg-teal-950/40"
                        : "border-slate-200 dark:border-slate-700"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-sm uppercase">{m.architecture}</span>
                      <StatusBadge status={m.status} />
                    </div>
                    <div className="text-xs text-slate-500 mt-1">
                      Version: {m.model_version}
                      {m.test_metrics
                        ? ` • Acc ${(m.test_metrics.accuracy * 100).toFixed(1)}% • AUC ${(
                            m.test_metrics.roc_auc * 100
                          ).toFixed(1)}%`
                        : " • Model weights not trained"}
                    </div>
                  </button>
                ))}
              </div>
            </div>

            <button
              onClick={handleRunInference}
              disabled={!selectedImageId || running || (chosenModel && !chosenModel.active)}
              className="btn-primary w-full py-2.5"
            >
              <Brain className="w-4 h-4" />
              {running
                ? "Running Model & Grad-CAM..."
                : chosenModel && !chosenModel.active
                ? "Model Not Ready (Train First)"
                : "Run Deep Learning Analysis"}
            </button>
          </div>

          {selectedImage && (
            <div className="card p-4 space-y-2">
              <div className="text-xs font-semibold text-slate-500 uppercase">
                Selected Chest Radiograph
              </div>
              <AuthImage
                apiPath={`/images/${selectedImage.id}/file`}
                alt={selectedImage.original_filename}
                className="w-full max-h-72 object-contain rounded-lg bg-black"
              />
            </div>
          )}
        </div>

        {/* Right column: Prediction, Grad-CAM & Clinician Review */}
        <div className="lg:col-span-7 space-y-5">
          {!analysis ? (
            <div className="card p-10 text-center space-y-3">
              <Sparkles className="w-10 h-10 mx-auto text-teal-600 opacity-70" />
              <div className="font-semibold text-slate-800 dark:text-slate-200">
                Ready for AI Decision-Support Inference
              </div>
              <p className="text-sm text-slate-500 max-w-md mx-auto">
                Select a chest X-ray and trained model architecture on the left, then click{" "}
                <b>Run Deep Learning Analysis</b> to generate class probabilities and Grad-CAM
                explainability heatmaps.
              </p>
            </div>
          ) : (
            <>
              <div className="card p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="text-xs text-slate-500 uppercase font-semibold">
                      2. AI Screening Output (Not a Final Diagnosis)
                    </div>
                    <div className="flex items-center gap-3 mt-1">
                      <StatusBadge status={analysis.predicted_class} />
                      <span className="text-2xl font-bold text-slate-900 dark:text-white">
                        {(analysis.confidence * 100).toFixed(2)}% confidence
                      </span>
                    </div>
                  </div>
                  <Link
                    to={`/analysis/${analysis.id}/explainability`}
                    className="btn-secondary text-xs"
                  >
                    Full Grad-CAM View →
                  </Link>
                </div>

                <div className="grid grid-cols-2 gap-3 text-xs">
                  {Object.entries(analysis.probabilities_json).map(([cls, prob]) => (
                    <div
                      key={cls}
                      className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/70 space-y-1.5"
                    >
                      <div className="flex justify-between font-medium">
                        <span>{cls}</span>
                        <span>{(prob * 100).toFixed(2)}%</span>
                      </div>
                      <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                        <div
                          className={`h-full ${
                            cls === "Pneumonia" ? "bg-rose-500" : "bg-teal-500"
                          }`}
                          style={{ width: `${Math.round(prob * 100)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>

                <div className="grid grid-cols-3 gap-3 pt-2">
                  <div>
                    <div className="text-[11px] text-slate-500 mb-1">Original (224px)</div>
                    <AuthImage
                      apiPath={`/ai/analyses/${analysis.id}/gradcam/original`}
                      alt="Original"
                      className="w-full rounded-lg border border-slate-200 dark:border-slate-700"
                    />
                  </div>
                  <div>
                    <div className="text-[11px] text-slate-500 mb-1">Grad-CAM Heatmap</div>
                    <AuthImage
                      apiPath={`/ai/analyses/${analysis.id}/gradcam/heatmap`}
                      alt="Grad-CAM Heatmap"
                      className="w-full rounded-lg border border-slate-200 dark:border-slate-700"
                    />
                  </div>
                  <div>
                    <div className="text-[11px] text-slate-500 mb-1">Overlaid Explanation</div>
                    <AuthImage
                      apiPath={`/ai/analyses/${analysis.id}/gradcam/overlay`}
                      alt="Grad-CAM Overlay"
                      className="w-full rounded-lg border border-slate-200 dark:border-slate-700"
                    />
                  </div>
                </div>
                <p className="text-[11px] text-slate-500">
                  Grad-CAM highlights spatial regions influencing the {analysis.model_version} logit
                  ({analysis.inference_time_ms} ms). Heatmaps are model explanations, not clinical
                  proof of disease.
                </p>
              </div>

              {!savedRecord ? (
                <form onSubmit={handleSaveRecord} className="card p-5 space-y-4">
                  <h2 className="font-semibold flex items-center gap-2">
                    <FileCheck2 className="w-4 h-4 text-teal-600" />
                    3. Mandatory Clinician Review & EHR Save
                  </h2>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm font-medium mb-1">Review Decision</label>
                      <select
                        value={reviewStatus}
                        onChange={(e) => setReviewStatus(e.target.value)}
                        className="input-field"
                      >
                        <option value="CONFIRMED">Confirm AI Screening</option>
                        <option value="OVERRIDDEN">Override AI Prediction</option>
                        <option value="NEEDS_FOLLOWUP">Needs Clinical Follow-Up</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-sm font-medium mb-1">
                        Clinician Assessment Label
                      </label>
                      <input
                        type="text"
                        required
                        value={doctorDiagnosis}
                        onChange={(e) => setDoctorDiagnosis(e.target.value)}
                        className="input-field"
                        placeholder="e.g., Normal / Suspected Pneumonia"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-sm font-medium mb-1">Clinician Notes</label>
                    <textarea
                      rows={3}
                      value={doctorNotes}
                      onChange={(e) => setDoctorNotes(e.target.value)}
                      className="input-field"
                      placeholder="Document radiological findings and follow-up plan..."
                    />
                  </div>

                  <label className="flex items-center gap-2.5 text-sm cursor-pointer">
                    <input
                      type="checkbox"
                      checked={anchorOnChain}
                      onChange={(e) => setAnchorOnChain(e.target.checked)}
                      className="rounded border-slate-300 text-teal-600 focus:ring-teal-500"
                    />
                    <span>
                      Anchor canonical SHA-256 record hash to local Ethereum blockchain upon save
                    </span>
                  </label>

                  <button type="submit" disabled={savingRecord} className="btn-primary w-full py-2.5">
                    <ShieldCheck className="w-4 h-4" />
                    {savingRecord
                      ? "Saving EHR & Anchoring on Blockchain..."
                      : "Confirm Review & Save EHR Record"}
                  </button>
                </form>
              ) : (
                <div className="card p-5 border-emerald-300 dark:border-emerald-800 bg-emerald-50/40 dark:bg-emerald-950/20 space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 font-semibold text-emerald-700 dark:text-emerald-300">
                      <CheckCircle2 className="w-5 h-5" />
                      EHR Record Saved ({savedRecord.record_code})
                    </div>
                    <StatusBadge status={savedRecord.blockchain_verification_status} />
                  </div>
                  <div className="text-xs font-mono space-y-1 text-slate-600 dark:text-slate-300 break-all">
                    <div>Record SHA-256: {savedRecord.record_hash}</div>
                    {savedRecord.blockchain_tx_hash && (
                      <div>Blockchain Tx: {savedRecord.blockchain_tx_hash}</div>
                    )}
                  </div>
                  <div className="flex flex-wrap gap-2 pt-1">
                    <Link to={`/records/${savedRecord.id}/report`} className="btn-primary text-xs">
                      Open Diagnostic Report & PDF
                    </Link>
                    <Link
                      to={`/blockchain/verify?recordId=${savedRecord.id}`}
                      className="btn-secondary text-xs"
                    >
                      Verify on Blockchain
                    </Link>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};
