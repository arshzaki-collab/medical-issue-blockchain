import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FileText, ShieldCheck } from "lucide-react";
import { recordsApi } from "../services/api";
import type { MedicalRecord } from "../types";
import { StatusBadge } from "../components/StatusBadge";

export const RecordsPage: React.FC = () => {
  const [records, setRecords] = useState<MedicalRecord[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    recordsApi
      .list()
      .then(setRecords)
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          Electronic Health Records
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Clinician-reviewed diagnostic records anchored with cryptographic SHA-256 proofs
        </p>
      </div>

      <div className="card overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading records...</div>
        ) : records.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            No confirmed EHR records saved yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 dark:bg-slate-800/70 text-xs uppercase text-slate-500 dark:text-slate-400">
                <tr>
                  <th className="px-4 py-3">Record Code</th>
                  <th className="px-4 py-3">Patient Pseudo ID</th>
                  <th className="px-4 py-3">AI Screening</th>
                  <th className="px-4 py-3">Clinician Diagnosis</th>
                  <th className="px-4 py-3">Blockchain Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {records.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-teal-700 dark:text-teal-300">
                      {r.record_code}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs">
                      {r.patient_pseudo_id || r.patient_id.slice(0, 8)}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={r.ai_prediction} />{" "}
                      <span className="text-xs text-slate-500 ml-1">
                        {(r.confidence_score * 100).toFixed(1)}%
                      </span>
                    </td>
                    <td className="px-4 py-3 font-medium">{r.doctor_diagnosis}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={r.blockchain_verification_status} />
                    </td>
                    <td className="px-4 py-3 text-right space-x-3">
                      <Link
                        to={`/records/${r.id}/report`}
                        className="inline-flex items-center gap-1 text-teal-600 hover:underline font-medium"
                      >
                        <FileText className="w-3.5 h-3.5" />
                        Report
                      </Link>
                      <Link
                        to={`/blockchain/verify?recordId=${r.id}`}
                        className="inline-flex items-center gap-1 text-indigo-600 hover:underline font-medium"
                      >
                        <ShieldCheck className="w-3.5 h-3.5" />
                        Verify
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
