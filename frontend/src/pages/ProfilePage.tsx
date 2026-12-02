import React, { useState } from "react";
import { authApi } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { StatusBadge } from "../components/StatusBadge";

export const ProfilePage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [specialty, setSpecialty] = useState(user?.specialty || "");
  const [walletAddress, setWalletAddress] = useState(user?.wallet_address || "");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  if (!user) return null;

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSaved(false);
    try {
      await authApi.updateMe({
        full_name: fullName,
        specialty,
        wallet_address: walletAddress,
      });
      await refreshUser();
      setSaved(true);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Account Profile</h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Update your clinician profile metadata and organization details
        </p>
      </div>

      <div className="card p-5 flex items-center justify-between">
        <div>
          <div className="font-semibold">{user.email}</div>
          <div className="text-xs text-slate-500">
            Organization: {user.organization_name || "Default Academic Medical Center"}
          </div>
        </div>
        <StatusBadge status={user.role} />
      </div>

      <form onSubmit={handleSave} className="card p-6 space-y-4">
        <div>
          <label className="block text-sm font-medium mb-1">Full Name</label>
          <input
            type="text"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">Clinical Specialty</label>
          <input
            type="text"
            value={specialty}
            onChange={(e) => setSpecialty(e.target.value)}
            className="input-field"
            placeholder="Thoracic Radiology"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">
            Ethereum Signer Address (Optional)
          </label>
          <input
            type="text"
            value={walletAddress}
            onChange={(e) => setWalletAddress(e.target.value)}
            className="input-field font-mono text-xs"
            placeholder="0x..."
          />
        </div>

        <div className="flex items-center justify-between pt-2">
          <span className="text-xs text-emerald-600">{saved ? "Profile updated!" : ""}</span>
          <button type="submit" disabled={saving} className="btn-primary">
            {saving ? "Saving..." : "Save Profile"}
          </button>
        </div>
      </form>
    </div>
  );
};
