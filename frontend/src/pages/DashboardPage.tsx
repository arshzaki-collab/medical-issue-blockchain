import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  Blocks,
  Brain,
  FileCheck2,
  ScanLine,
  ShieldCheck,
  Users,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { dashboardApi } from "../services/api";
import type { DashboardOverview } from "../types";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import { useAuth } from "../context/AuthContext";

const PIE_COLORS = ["#0d9488", "#e11d48", "#0284c7", "#d97706"];

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [overview, setOverview] = useState<DashboardOverview | null>(null);
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([dashboardApi.overview(), dashboardApi.analytics()])
      .then(([ov, an]) => {
        setOverview(ov);
        setAnalytics(an);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-8 w-64 bg-slate-200 dark:bg-slate-800 rounded animate-pulse" />
        <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-24 card animate-pulse bg-slate-100 dark:bg-slate-800" />
          ))}
        </div>
      </div>
    );
  }

  const stats = [
    {
      label: "Total Patients",
      value: overview?.total_patients ?? 0,
      icon: <Users className="w-5 h-5 text-teal-600" />,
    },
    {
      label: "Medical Scans",
      value: overview?.total_scans ?? 0,
      icon: <ScanLine className="w-5 h-5 text-sky-600" />,
    },
    {
      label: "AI Analyses",
      value: overview?.ai_analyses_completed ?? 0,
      icon: <Brain className="w-5 h-5 text-indigo-600" />,
    },
    {
      label: "Reviewed Records",
      value: overview?.doctor_reviewed_records ?? 0,
      icon: <FileCheck2 className="w-5 h-5 text-emerald-600" />,
    },
    {
      label: "On-Chain Anchored",
      value: overview?.blockchain_records ?? 0,
      icon: <Blocks className="w-5 h-5 text-violet-600" />,
    },
    {
      label: "Verified Records",
      value: overview?.verified_records ?? 0,
      icon: <ShieldCheck className="w-5 h-5 text-emerald-600" />,
    },
  ];

  const evalModels = Object.values(analytics?.model_evaluations?.models || {}) as any[];
  const evalChartData = evalModels.map((m) => ({
    name: m.architecture,
    Accuracy: +(m.metrics.accuracy * 100).toFixed(1),
    F1: +(m.metrics.f1_score * 100).toFixed(1),
    ROC_AUC: +(m.metrics.roc_auc * 100).toFixed(1),
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Clinical Operations Overview
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Real-time database telemetry & blockchain verification summary
          </p>
        </div>
        {user && user.role !== "PATIENT" && (
          <div className="flex gap-2">
            <Link to="/patients/new" className="btn-secondary">
              Add Patient
            </Link>
            <Link to="/upload" className="btn-primary">
              Upload X-Ray Scan
            </Link>
          </div>
        )}
      </div>

      <DisclaimerBanner compact />

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        {stats.map((s) => (
          <div key={s.label} className="card p-4 flex flex-col justify-between">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                {s.label}
              </span>
              {s.icon}
            </div>
            <div className="text-2xl font-bold mt-2 text-slate-900 dark:text-white">
              {s.value}
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5 space-y-4">
          <h2 className="font-semibold text-slate-900 dark:text-white">
            Monthly Medical Scan Activity
          </h2>
          <div className="h-60">
            {analytics?.monthly_scans?.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.monthly_scans}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" opacity={0.3} />
                  <XAxis dataKey="month" fontSize={12} />
                  <YAxis allowDecimals={false} fontSize={12} />
                  <Tooltip />
                  <Bar dataKey="scans" fill="#0d9488" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-slate-500">
                No scans uploaded yet. Upload a chest X-ray to populate telemetry.
              </div>
            )}
          </div>
        </div>

        <div className="card p-5 space-y-4">
          <h2 className="font-semibold text-slate-900 dark:text-white">
            AI Prediction Distribution
          </h2>
          <div className="h-60">
            {analytics?.prediction_distribution?.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={analytics.prediction_distribution}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={80}
                    label
                  >
                    {analytics.prediction_distribution.map((_: any, idx: number) => (
                      <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-slate-500">
                No AI analyses executed yet.
              </div>
            )}
          </div>
        </div>

        <div className="card p-5 space-y-4">
          <h2 className="font-semibold text-slate-900 dark:text-white">
            Model Test-Set Evaluation Comparison (%)
          </h2>
          <div className="h-60">
            {evalChartData.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={evalChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" opacity={0.3} />
                  <XAxis dataKey="name" fontSize={12} />
                  <YAxis domain={[0, 100]} fontSize={12} />
                  <Tooltip />
                  <Bar dataKey="Accuracy" fill="#0d9488" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="F1" fill="#0284c7" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="ROC_AUC" fill="#6366f1" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-slate-500">
                No trained model evaluations available yet.
              </div>
            )}
          </div>
        </div>

        <div className="card p-5 space-y-4">
          <h2 className="font-semibold text-slate-900 dark:text-white">
            Blockchain Transaction Activity
          </h2>
          <div className="h-60">
            {analytics?.blockchain_activity?.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.blockchain_activity}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" opacity={0.3} />
                  <XAxis dataKey="date" fontSize={12} />
                  <YAxis allowDecimals={false} fontSize={12} />
                  <Tooltip />
                  <Bar dataKey="transactions" fill="#6366f1" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-slate-500">
                No blockchain anchoring transactions recorded yet.
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="card p-5 space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold text-slate-900 dark:text-white flex items-center gap-2">
            <Activity className="w-4 h-4 text-teal-600" />
            Recent System Activity
          </h2>
        </div>
        <div className="divide-y divide-slate-200 dark:divide-slate-800">
          {(overview?.recent_activity || []).length === 0 ? (
            <p className="text-sm text-slate-500 py-4">No recent activity logged.</p>
          ) : (
            overview!.recent_activity.map((item) => (
              <div
                key={item.id}
                className="py-2.5 flex flex-col sm:flex-row sm:items-center sm:justify-between text-sm gap-1"
              >
                <div>
                  <span className="font-mono text-xs font-semibold text-teal-700 dark:text-teal-300">
                    {item.action}
                  </span>{" "}
                  <span className="text-slate-600 dark:text-slate-400">
                    by {item.actor_email} ({item.actor_role}) on {item.resource_type}
                  </span>
                </div>
                <span className="text-xs text-slate-400">
                  {new Date(item.created_at).toLocaleString()}
                </span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
