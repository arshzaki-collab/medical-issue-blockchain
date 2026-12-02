import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Search, User } from "lucide-react";
import { patientsApi } from "../services/api";
import type { Patient } from "../types";
import { useAuth } from "../context/AuthContext";

export const PatientsPage: React.FC = () => {
  const { user } = useAuth();
  const [patients, setPatients] = useState<Patient[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  const load = (q?: string) => {
    setLoading(true);
    patientsApi
      .list(q)
      .then(setPatients)
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Patient Registry
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Synthetic patient records with pseudonymous blockchain identifiers
          </p>
        </div>
        {user && user.role !== "PATIENT" && (
          <Link to="/patients/new" className="btn-primary">
            <Plus className="w-4 h-4" />
            Add Synthetic Patient
          </Link>
        )}
      </div>

      <div className="card p-4">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            load(search);
          }}
          className="flex gap-2"
        >
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by full name or pseudonymous ID (PAT-SYNTH-...)"
              className="input-field pl-9"
            />
          </div>
          <button type="submit" className="btn-secondary">
            Search
          </button>
        </form>
      </div>

      <div className="card overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading patients...</div>
        ) : patients.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            No patients found.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 dark:bg-slate-800/70 text-xs uppercase text-slate-500 dark:text-slate-400">
                <tr>
                  <th className="px-4 py-3">Pseudo ID</th>
                  <th className="px-4 py-3">Full Name</th>
                  <th className="px-4 py-3">Sex</th>
                  <th className="px-4 py-3">Blood Group</th>
                  <th className="px-4 py-3">Registered</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {patients.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-3 font-mono text-xs text-teal-700 dark:text-teal-300 font-semibold">
                      {p.pseudo_id}
                    </td>
                    <td className="px-4 py-3 font-medium flex items-center gap-2">
                      <User className="w-4 h-4 text-slate-400" />
                      {p.full_name}
                    </td>
                    <td className="px-4 py-3">{p.sex}</td>
                    <td className="px-4 py-3">{p.blood_group || "—"}</td>
                    <td className="px-4 py-3 text-slate-500">
                      {new Date(p.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3 text-right space-x-2">
                      <Link
                        to={`/patients/${p.id}`}
                        className="text-teal-600 hover:underline font-medium"
                      >
                        View History
                      </Link>
                      {user && user.role !== "PATIENT" && (
                        <Link
                          to={`/upload?patientId=${p.id}`}
                          className="text-sky-600 hover:underline font-medium ml-2"
                        >
                          Upload Scan
                        </Link>
                      )}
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
