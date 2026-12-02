import React, { useEffect, useState } from "react";
import { UserPlus } from "lucide-react";
import { adminApi } from "../services/api";
import type { User } from "../types";
import { StatusBadge } from "../components/StatusBadge";

export const UserManagementPage: React.FC = () => {
  const [users, setUsers] = useState<User[]>([]);
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("DOCTOR");
  const [specialty, setSpecialty] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = () => adminApi.users().then(setUsers);

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await adminApi.createUser({ email, full_name: fullName, password, role, specialty });
      setEmail("");
      setFullName("");
      setPassword("");
      setSpecialty("");
      load();
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to create user.");
    }
  };

  const toggleActive = async (u: User) => {
    await adminApi.updateUser(u.id, { is_active: !u.is_active });
    load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          User & Role Management (Admin)
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Manage clinicians, administrators, and patient portal accounts
        </p>
      </div>

      <form onSubmit={handleCreate} className="card p-5 space-y-4">
        <h2 className="font-semibold flex items-center gap-2">
          <UserPlus className="w-4 h-4 text-teal-600" />
          Provision New Account
        </h2>
        {error && (
          <div className="p-2.5 rounded-lg bg-rose-50 text-rose-700 text-xs border border-rose-200">
            {error}
          </div>
        )}
        <div className="grid grid-cols-1 sm:grid-cols-5 gap-3">
          <input
            type="text"
            required
            placeholder="Full Name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="input-field"
          />
          <input
            type="email"
            required
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="input-field"
          />
          <input
            type="password"
            required
            minLength={8}
            placeholder="Password (8+ chars)"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="input-field"
          />
          <select value={role} onChange={(e) => setRole(e.target.value)} className="input-field">
            <option value="DOCTOR">DOCTOR</option>
            <option value="ADMIN">ADMIN</option>
            <option value="PATIENT">PATIENT</option>
          </select>
          <button type="submit" className="btn-primary">
            Create User
          </button>
        </div>
      </form>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 dark:bg-slate-800/70 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-3 font-medium">{u.full_name}</td>
                  <td className="px-4 py-3 text-slate-500">{u.email}</td>
                  <td className="px-4 py-3">
                    <StatusBadge status={u.role} />
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge
                      status={u.is_active ? "VERIFIED" : "FAILED"}
                      label={u.is_active ? "Active" : "Suspended"}
                    />
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button
                      onClick={() => toggleActive(u)}
                      className="text-xs font-medium text-teal-600 hover:underline"
                    >
                      {u.is_active ? "Suspend" : "Activate"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
