import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { FileText, ScanLine, ShieldCheck, Upload } from "lucide-react";
import { patientsApi } from "../services/api";
import type { AIAnalysis, MedicalImage, MedicalRecord, Patient } from "../types";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

export const PatientDetailsPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const [patient, setPatient] = useState<Patient | null>(null);
  const [images, setImages] = useState<MedicalImage[]>([]);
  const [analyses, setAnalyses] = useState<AIAnalysis[]>([]);
  const [records, setRecords] = useState<MedicalRecord[]>([]);
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    patientsApi.history(id).then((res) => {
      setPatient(res.patient);
      setNotes(res.patient.clinical_notes || "");
      setImages(res.images);
      setAnalyses(res.analyses);
      setRecords(res.records);
    });
  }, [id]);

  const saveNotes = async () => {
    if (!id) return;
    setSaving(true);
    setSavedMsg(null);
    try {
      const updated = await patientsApi.update(id, { clinical_notes: notes });
      setPatient(updated);
      setSavedMsg("Clinical notes updated.");
    } finally {
      setSaving(false);
    }
  };

  if (!patient) {
    return <div className="p-8 text-sm text-slate-500">Loading patient history...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="text-xs font-mono font-semibold text-teal-600 dark:text-teal-400">
            {patient.pseudo_id}
          </div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{patient.full_name}</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Sex: {patient.sex} • Blood Group: {patient.blood_group || "N/A"} • DOB:{" "}
            {patient.date_of_birth || "N/A"}
          </p>
        </div>
        {user && user.role !== "PATIENT" && (
          <Link to={`/upload?patientId=${patient.id}`} className="btn-primary">
            <Upload className="w-4 h-4" />
            Upload Chest X-Ray
          </Link>
        )}
      </div>

      <div className="card p-5 space-y-3">
        <h2 className="font-semibold">Clinical Background Notes</h2>
        <textarea
          rows={3}
          value={notes}
          disabled={user?.role === "PATIENT"}
          onChange={(e) => setNotes(e.target.value)}
          className="input-field"
        />
        {user && user.role !== "PATIENT" && (
          <div className="flex items-center justify-between">
            <span className="text-xs text-emerald-600">{savedMsg}</span>
            <button onClick={saveNotes} disabled={saving} className="btn-secondary">
              {saving ? "Saving..." : "Update Notes"}
            </button>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5 space-y-4">
          <h2 className="font-semibold flex items-center gap-2">
            <ScanLine className="w-4 h-4 text-teal-600" />
            Uploaded Medical Scans ({images.length})
          </h2>
          {images.length === 0 ? (
            <p className="text-sm text-slate-500">No scans uploaded for this patient yet.</p>
          ) : (
            <div className="space-y-2.5">
              {images.map((img) => (
                <div
                  key={img.id}
                  className="p-3 rounded-lg border border-slate-200 dark:border-slate-800 flex items-center justify-between"
                >
                  <div>
                    <div className="text-sm font-medium">{img.original_filename}</div>
                    <div className="text-xs text-slate-500">
                      {img.modality} • {img.width}×{img.height}px • {img.scan_date}
                    </div>
                  </div>
                  {user && user.role !== "PATIENT" && (
                    <Link
                      to={`/analysis?imageId=${img.id}`}
                      className="text-xs font-medium text-teal-600 hover:underline"
                    >
                      Run AI Analysis →
                    </Link>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card p-5 space-y-4">
          <h2 className="font-semibold flex items-center gap-2">
            <FileText className="w-4 h-4 text-teal-600" />
            Confirmed EHR History Timeline ({records.length})
          </h2>
          {records.length === 0 ? (
            <p className="text-sm text-slate-500">No clinician-confirmed EHR records yet.</p>
          ) : (
            <div className="space-y-3">
              {records.map((rec) => (
                <div
                  key={rec.id}
                  className="p-3.5 rounded-lg border border-slate-200 dark:border-slate-800 space-y-2"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs font-semibold text-teal-700 dark:text-teal-300">
                      {rec.record_code}
                    </span>
                    <StatusBadge status={rec.blockchain_verification_status} />
                  </div>
                  <div className="text-sm font-medium">
                    Clinician Assessment: {rec.doctor_diagnosis}
                  </div>
                  <div className="text-xs text-slate-500">
                    AI Screening: {rec.ai_prediction} ({(rec.confidence_score * 100).toFixed(1)}%) •{" "}
                    {rec.model_version}
                  </div>
                  <div className="flex gap-3 text-xs font-medium pt-1">
                    <Link to={`/records/${rec.id}/report`} className="text-teal-600 hover:underline">
                      View Report & PDF
                    </Link>
                    <Link
                      to={`/blockchain/verify?recordId=${rec.id}`}
                      className="text-indigo-600 hover:underline flex items-center gap-1"
                    >
                      <ShieldCheck className="w-3.5 h-3.5" />
                      Verify Hash
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {analyses.length > 0 && (
        <div className="card p-5 space-y-3">
          <h2 className="font-semibold">AI Screening Runs ({analyses.length})</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {analyses.map((a) => (
              <div
                key={a.id}
                className="p-3 rounded-lg border border-slate-200 dark:border-slate-800 flex items-center justify-between"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <StatusBadge status={a.predicted_class} />
                    <span className="text-sm font-semibold">
                      {(a.confidence * 100).toFixed(2)}%
                    </span>
                  </div>
                  <div className="text-xs text-slate-500 mt-1">
                    {a.model_version} • {new Date(a.created_at).toLocaleString()}
                  </div>
                </div>
                <Link
                  to={`/analysis/${a.id}/explainability`}
                  className="text-xs font-medium text-teal-600 hover:underline"
                >
                  Grad-CAM →
                </Link>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
