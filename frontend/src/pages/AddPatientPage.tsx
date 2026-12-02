import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { patientsApi } from "../services/api";

export const AddPatientPage: React.FC = () => {
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [sex, setSex] = useState("Female");
  const [bloodGroup, setBloodGroup] = useState("O+");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [clinicalNotes, setClinicalNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const created = await patientsApi.create({
        full_name: fullName,
        sex,
        blood_group: bloodGroup || undefined,
        date_of_birth: dateOfBirth || undefined,
        contact_phone: contactPhone || undefined,
        clinical_notes: clinicalNotes || undefined,
      });
      navigate(`/patients/${created.id}`);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to register synthetic patient.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <button onClick={() => navigate(-1)} className="btn-secondary">
        <ArrowLeft className="w-4 h-4" />
        Back
      </button>

      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          Register Synthetic Patient
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Never enter real patient-identifiable information (PHI) into this academic prototype.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="card p-6 space-y-4">
        {error && (
          <div className="p-3 rounded-lg bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm">
            {error}
          </div>
        )}

        <div>
          <label className="block text-sm font-medium mb-1">Full Name (Synthetic)</label>
          <input
            type="text"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="input-field"
            placeholder="Jordan Taylor (Synthetic)"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-sm font-medium mb-1">Sex</label>
            <select value={sex} onChange={(e) => setSex(e.target.value)} className="input-field">
              <option value="Female">Female</option>
              <option value="Male">Male</option>
              <option value="Other">Other</option>
              <option value="Unknown">Unknown</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Blood Group</label>
            <select
              value={bloodGroup}
              onChange={(e) => setBloodGroup(e.target.value)}
              className="input-field"
            >
              <option value="O+">O+</option>
              <option value="O-">O-</option>
              <option value="A+">A+</option>
              <option value="A-">A-</option>
              <option value="B+">B+</option>
              <option value="B-">B-</option>
              <option value="AB+">AB+</option>
              <option value="AB-">AB-</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Date of Birth</label>
            <input
              type="date"
              value={dateOfBirth}
              onChange={(e) => setDateOfBirth(e.target.value)}
              className="input-field"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">Synthetic Contact Phone</label>
          <input
            type="text"
            value={contactPhone}
            onChange={(e) => setContactPhone(e.target.value)}
            className="input-field"
            placeholder="+1-555-0199"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">Baseline Clinical Notes</label>
          <textarea
            rows={3}
            value={clinicalNotes}
            onChange={(e) => setClinicalNotes(e.target.value)}
            className="input-field"
            placeholder="Synthetic clinical background..."
          />
        </div>

        <div className="flex justify-end gap-2 pt-2">
          <button type="button" onClick={() => navigate("/patients")} className="btn-secondary">
            Cancel
          </button>
          <button type="submit" disabled={submitting} className="btn-primary">
            {submitting ? "Saving..." : "Create Patient"}
          </button>
        </div>
      </form>
    </div>
  );
};
