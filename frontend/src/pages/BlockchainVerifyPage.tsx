import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { AlertOctagon, CheckCircle2, Link2, ShieldCheck } from "lucide-react";
import { blockchainApi, recordsApi } from "../services/api";
import type { BlockchainStatus, BlockchainVerification, MedicalRecord } from "../types";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

export const BlockchainVerifyPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const { user } = useAuth();
  const [records, setRecords] = useState<MedicalRecord[]>([]);
  const [selectedId, setSelectedId] = useState(searchParams.get("recordId") || "");
  const [status, setStatus] = useState<BlockchainStatus | null>(null);
  const [result, setResult] = useState<BlockchainVerification | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([recordsApi.list(), blockchainApi.status()]).then(([recs, st]) => {
      setRecords(recs);
      setStatus(st);
      if (!selectedId && recs.length > 0) {
        setSelectedId(recs[0].id);
      }
    });
  }, []);

  const handleVerify = async () => {
    if (!selectedId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await blockchainApi.verify(selectedId);
      setResult(res);
      const updated = await recordsApi.list();
      setRecords(updated);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Blockchain verification failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleAnchor = async () => {
    if (!selectedId) return;
    setLoading(true);
    setError(null);
    try {
      await blockchainApi.anchor(selectedId);
      await handleVerify();
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Blockchain anchoring failed.");
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          Blockchain Record Integrity Verification
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Recomputes canonical off-chain SHA-256 hash and verifies against the immutable
          MedicalRecords.sol smart contract.
        </p>
      </div>

      {status && (
        <div className="card p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2">
            <span
              className={`w-2.5 h-2.5 rounded-full ${
                status.connected ? "bg-emerald-500" : "bg-rose-500"
              }`}
            />
            <span className="font-semibold">
              {status.connected ? "Local Hardhat Node Connected" : "Blockchain Node Disconnected"}
            </span>
            <span className="text-slate-500 font-mono">{status.contract_address}</span>
          </div>
          <div className="text-slate-500">
            Chain ID: {status.chain_id} • Block: {status.block_number ?? "—"} • On-chain records:{" "}
            {status.onchain_record_count ?? "—"}
          </div>
        </div>
      )}

      {error && (
        <div className="p-3.5 rounded-lg bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm">
          {error}
        </div>
      )}

      <div className="card p-5 space-y-4">
        <label className="block text-sm font-medium">Select Medical Record</label>
        <div className="flex flex-col sm:flex-row gap-3">
          <select
            value={selectedId}
            onChange={(e) => {
              setSelectedId(e.target.value);
              setResult(null);
            }}
            className="input-field flex-1"
          >
            <option value="">Choose an EHR record...</option>
            {records.map((r) => (
              <option key={r.id} value={r.id}>
                {r.record_code} — {r.patient_pseudo_id} — {r.doctor_diagnosis} (
                {r.blockchain_verification_status})
              </option>
            ))}
          </select>
          <button onClick={handleVerify} disabled={!selectedId || loading} className="btn-primary">
            <ShieldCheck className="w-4 h-4" />
            {loading ? "Verifying..." : "Verify Integrity"}
          </button>
          {user && user.role !== "PATIENT" && (
            <button
              onClick={handleAnchor}
              disabled={!selectedId || loading}
              className="btn-secondary"
            >
              <Link2 className="w-4 h-4" />
              Anchor On-Chain
            </button>
          )}
        </div>
      </div>

      {result && (
        <div
          className={`card p-6 space-y-4 border-2 ${
            result.onchain_integrity_valid && result.db_hash_matches
              ? "border-emerald-400 dark:border-emerald-700"
              : "border-rose-400 dark:border-rose-700"
          }`}
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              {result.onchain_integrity_valid && result.db_hash_matches ? (
                <CheckCircle2 className="w-6 h-6 text-emerald-600" />
              ) : (
                <AlertOctagon className="w-6 h-6 text-rose-600" />
              )}
              <span className="font-bold text-lg">{result.message}</span>
            </div>
            <StatusBadge status={result.verification_status} />
          </div>

          <div className="grid grid-cols-1 gap-2 text-xs font-mono bg-slate-50 dark:bg-slate-800/70 p-4 rounded-lg break-all">
            <div>
              <span className="font-sans font-semibold text-slate-500">Stored DB Hash:</span>{" "}
              {result.stored_db_hash}
            </div>
            <div>
              <span className="font-sans font-semibold text-slate-500">
                Recomputed Canonical Hash:
              </span>{" "}
              {result.recomputed_hash}
            </div>
            <div>
              <span className="font-sans font-semibold text-slate-500">
                Immutable On-Chain Hash:
              </span>{" "}
              {result.onchain_stored_hash || "Not anchored"}
            </div>
            <div>
              <span className="font-sans font-semibold text-slate-500">Tx Hash:</span>{" "}
              {result.tx_hash || "—"}
            </div>
            <div>
              <span className="font-sans font-semibold text-slate-500">On-Chain Timestamp:</span>{" "}
              {result.onchain_timestamp
                ? new Date(result.onchain_timestamp * 1000).toISOString()
                : "—"}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
