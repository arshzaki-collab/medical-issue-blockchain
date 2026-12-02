import React, { useEffect, useState } from "react";
import { adminApi } from "../services/api";
import type { AuditLog } from "../types";

export const AuditLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [actionFilter, setActionFilter] = useState("");

  const load = (filter?: string) => {
    adminApi.auditLogs(filter).then(setLogs);
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          Security & Clinical Audit Trail
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Immutable chronological log of authentication, clinical, AI, and blockchain events
        </p>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          load(actionFilter);
        }}
        className="card p-4 flex gap-2"
      >
        <input
          type="text"
          value={actionFilter}
          onChange={(e) => setActionFilter(e.target.value)}
          placeholder="Filter by action (e.g., AUTH_LOGIN, AI_ANALYSIS, BLOCKCHAIN)"
          className="input-field flex-1"
        />
        <button type="submit" className="btn-secondary">
          Filter
        </button>
      </form>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 dark:bg-slate-800/70 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Actor</th>
                <th className="px-4 py-3">Resource</th>
                <th className="px-4 py-3">IP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {logs.map((log) => (
                <tr key={log.id}>
                  <td className="px-4 py-3 text-xs text-slate-500">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs font-semibold text-teal-700 dark:text-teal-300">
                    {log.action}
                  </td>
                  <td className="px-4 py-3 text-xs">
                    {log.actor_email} ({log.actor_role})
                  </td>
                  <td className="px-4 py-3 text-xs font-mono">
                    {log.resource_type}: {log.resource_id.slice(0, 14)}
                  </td>
                  <td className="px-4 py-3 text-xs font-mono text-slate-500">
                    {log.ip_address || "—"}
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
