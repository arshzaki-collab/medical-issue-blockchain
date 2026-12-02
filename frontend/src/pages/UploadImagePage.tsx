import React, { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { FileImage, UploadCloud } from "lucide-react";
import { imagesApi, patientsApi } from "../services/api";
import type { Patient } from "../types";

export const UploadImagePage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [patients, setPatients] = useState<Patient[]>([]);
  const [patientId, setPatientId] = useState(searchParams.get("patientId") || "");
  const [modality, setModality] = useState("chest_xray");
  const [scanDate, setScanDate] = useState(new Date().toISOString().slice(0, 10));
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    patientsApi.list().then((list) => {
      setPatients(list);
      if (!patientId && list.length > 0) {
        setPatientId(list[0].id);
      }
    });
  }, []);

  const handleFileChange = (selected: File | null) => {
    setError(null);
    if (!selected) {
      setFile(null);
      setPreviewUrl(null);
      return;
    }
    const ext = selected.name.split(".").pop()?.toLowerCase() || "";
    if (!["png", "jpg", "jpeg"].includes(ext)) {
      setError("Invalid file format. Only PNG, JPG, and JPEG medical scans are allowed.");
      return;
    }
    if (selected.size > 10 * 1024 * 1024) {
      setError("File exceeds maximum 10 MB limit.");
      return;
    }
    setFile(selected);
    setPreviewUrl(URL.createObjectURL(selected));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!patientId || !file) {
      setError("Please select a patient and a chest X-ray image file.");
      return;
    }
    setError(null);
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("patient_id", patientId);
      formData.append("modality", modality);
      formData.append("body_part", "Chest");
      formData.append("scan_date", scanDate);
      formData.append("file", file);

      const uploaded = await imagesApi.upload(formData);
      navigate(`/analysis?imageId=${uploaded.id}`);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Upload failed. Ensure the image is valid.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          Upload Medical Image
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Validated PNG/JPG/JPEG chest radiographs are sanitized, SHA-256 hashed, and stored securely.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="card p-6 space-y-5">
        {error && (
          <div className="p-3 rounded-lg bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="sm:col-span-2">
            <label className="block text-sm font-medium mb-1">Patient</label>
            <select
              required
              value={patientId}
              onChange={(e) => setPatientId(e.target.value)}
              className="input-field"
            >
              <option value="">Select patient...</option>
              {patients.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.pseudo_id} — {p.full_name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Scan Date</label>
            <input
              type="date"
              required
              value={scanDate}
              onChange={(e) => setScanDate(e.target.value)}
              className="input-field"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">Imaging Modality</label>
          <select
            value={modality}
            onChange={(e) => setModality(e.target.value)}
            className="input-field"
          >
            <option value="chest_xray">Chest X-Ray (Pneumonia Screening — Active)</option>
            <option value="brain_mri" disabled>
              Brain MRI (Extensible Slot — Not Yet Trained)
            </option>
            <option value="skin_lesion" disabled>
              Skin Lesion (Extensible Slot — Not Yet Trained)
            </option>
          </select>
        </div>

        <label className="block border-2 border-dashed border-slate-300 dark:border-slate-700 rounded-xl p-6 text-center cursor-pointer hover:border-teal-500 transition">
          <input
            type="file"
            accept=".png,.jpg,.jpeg,image/png,image/jpeg"
            className="hidden"
            onChange={(e) => handleFileChange(e.target.files?.[0] || null)}
          />
          {previewUrl ? (
            <div className="space-y-3">
              <img
                src={previewUrl}
                alt="X-ray preview"
                className="max-h-64 mx-auto rounded-lg border border-slate-200 dark:border-slate-700"
              />
              <div className="text-xs text-slate-500 flex items-center justify-center gap-1.5">
                <FileImage className="w-4 h-4 text-teal-600" />
                {file?.name} ({((file?.size || 0) / 1024).toFixed(1)} KB)
              </div>
            </div>
          ) : (
            <div className="space-y-2 py-4">
              <UploadCloud className="w-10 h-10 mx-auto text-slate-400" />
              <div className="text-sm font-medium text-slate-700 dark:text-slate-300">
                Click to select a Chest X-Ray image
              </div>
              <div className="text-xs text-slate-500">PNG, JPG, or JPEG up to 10 MB</div>
            </div>
          )}
        </label>

        <div className="flex justify-end">
          <button type="submit" disabled={uploading || !file} className="btn-primary">
            {uploading ? "Validating & Uploading..." : "Upload & Continue to AI Analysis"}
          </button>
        </div>
      </form>
    </div>
  );
};
