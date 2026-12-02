import React, { useEffect, useState } from "react";
import { Blocks } from "lucide-react";
import { blockchainApi } from "../services/api";
import type { BlockchainStatus, BlockchainTransaction } from "../types";
import { StatusBadge } from "../components/StatusBadge";

export const TransactionHistoryPage: React.FC = () => {
  const [txs, setTxs] = useState<BlockchainTransaction[]>([]);
  const [status, setStatus] = useState<BlockchainStatus | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([blockchainApi.transactions(), blockchainApi.status()])
      .then(([list, st]) => {
        setTxs(list);
        setStatus(st);
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          Blockchain Transaction Ledger
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          On-chain transactions anchoring pseudonymous diagnostic record SHA-256 hashes
        </p>
      </div>

      {status && (
        <div className="card p-4 grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
          <div>
            <div className="text-slate-500">Node Status</div>
            <div className="font-semibold mt-0.5 flex items-center gap-1.5">
              <span
                className={`w-2 h-2 rounded-full ${
                  status.connected ? "bg-emerald-500" : "bg-rose-500"
                }`}
              />
              {status.connected ? "Connected" : "Offline"}
            </div>
          </div>
          <div>
            <div className="text-slate-500">Contract Address</div>
            <div className="font-mono mt-0.5 truncate">{status.contract_address || "—"}</div>
          </div>
          <div>
            <div className="text-slate-500">Latest Block</div>
            <div className="font-semibold mt-0.5">{status.block_number ?? "—"}</div>
          </div>
          <div>
            <div className="text-slate-500">On-Chain Record Count</div>
            <div className="font-semibold mt-0.5">{status.onchain_record_count ?? "—"}</div>
          </div>
        </div>
      )}

      <div className="card overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading transactions...</div>
        ) : txs.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500 flex flex-col items-center gap-2">
            <Blocks className="w-8 h-8 text-slate-400" />
            No blockchain transactions recorded yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 dark:bg-slate-800/70 text-xs uppercase text-slate-500 dark:text-slate-400">
                <tr>
                  <th className="px-4 py-3">Transaction Hash</th>
                  <th className="px-4 py-3">Block</th>
                  <th className="px-4 py-3">Record Hash</th>
                  <th className="px-4 py-3">Gas Used</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {txs.map((tx) => (
                  <tr key={tx.id}>
                    <td className="px-4 py-3 font-mono text-xs text-teal-700 dark:text-teal-300">
                      {tx.tx_hash.slice(0, 18)}...{tx.tx_hash.slice(-8)}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs">{tx.block_number ?? "—"}</td>
                    <td className="px-4 py-3 font-mono text-xs">
                      {tx.record_hash_hex.slice(0, 16)}...
                    </td>
                    <td className="px-4 py-3 text-xs">{tx.gas_used ?? "—"}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={tx.status} />
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">
                      {new Date(tx.created_at).toLocaleString()}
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
