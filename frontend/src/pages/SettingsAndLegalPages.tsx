import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Download, Trash2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { apiFetch } from "../lib/api";
import { ThemeMode } from "../types";

export function SettingsPage() {
  const { user, logout } = useAuth();
  const { theme, setTheme } = useTheme();
  const navigate = useNavigate();
  const [exportJson, setExportJson] = useState("");
  const [notifPrefs, setNotifPrefs] = useState<Record<string, boolean> | null>(null);

  useEffect(() => {
    if (user) {
      apiFetch<Record<string, boolean>>("/notifications/preferences/")
        .then(setNotifPrefs)
        .catch(() => {});
    }
  }, [user]);

  const toggleNotifPref = async (key: string) => {
    if (!notifPrefs) return;
    const updated = { ...notifPrefs, [key]: !notifPrefs[key] };
    setNotifPrefs(updated);
    await apiFetch("/notifications/preferences/", {
      method: "PUT",
      body: JSON.stringify(updated),
    });
  };

  const handleExport = async () => {
    const data = await apiFetch("/auth/export-data/");
    setExportJson(JSON.stringify(data, null, 2));
  };

  const handleDelete = async () => {
    if (!window.confirm("Permanently delete your account and all saved data?")) return;
    await apiFetch("/auth/account/", { method: "DELETE" });
    await logout();
    navigate("/");
  };

  return (
    <div className="max-w-3xl mx-auto px-4 py-10 space-y-6">
      <h1 className="text-2xl font-bold">Settings & Privacy Controls</h1>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-3">
        <h2 className="font-semibold">Appearance Theme</h2>
        <div className="flex gap-2">
          {(["light", "dark", "system"] as ThemeMode[]).map((mode) => (
            <button
              key={mode}
              onClick={() => setTheme(mode)}
              className={`px-4 py-2 rounded-xl text-sm font-medium capitalize border ${
                theme === mode
                  ? "bg-brand-600 text-white border-brand-600"
                  : "border-slate-300 dark:border-slate-700"
              }`}
            >
              {mode}
            </button>
          ))}
        </div>
      </div>

      {user && notifPrefs && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-3">
          <h2 className="font-semibold">Notification Preferences</h2>
          <div className="grid sm:grid-cols-2 gap-3 text-sm">
            {[
              ["in_app_enabled", "In-app notifications"],
              ["email_enabled", "Email notifications"],
              ["price_change_alerts", "Saved plan price changes"],
              ["benefit_change_alerts", "Plan benefit changes"],
              ["renewal_alerts", "Subscription renewal reminders"],
              ["expiry_alerts", "Recharge expiry reminders"],
            ].map(([key, label]) => (
              <label key={key} className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={Boolean(notifPrefs[key])}
                  onChange={() => toggleNotifPref(key)}
                />
                {label}
              </label>
            ))}
          </div>
        </div>
      )}

      {user && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
          <h2 className="font-semibold">Your Data & Account (DPDP Controls)</h2>
          <div className="flex flex-wrap gap-3">
            <button onClick={handleExport} className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-sm font-medium">
              <Download className="h-4 w-4" /> Export My Data (JSON)
            </button>
            <button onClick={handleDelete} className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-red-600 text-white text-sm font-semibold">
              <Trash2 className="h-4 w-4" /> Delete Account
            </button>
          </div>
          {exportJson && (
            <pre className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950 text-xs overflow-x-auto max-h-64">
              {exportJson}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}

export function PrivacyPage() {
  return (
    <div className="max-w-3xl mx-auto px-4 py-10 space-y-4 text-sm leading-relaxed">
      <h1 className="text-2xl font-bold">Privacy Policy</h1>
      <p>
        RechargeWise follows privacy-by-design principles. We only collect preferences, optional telecom circle, and subscription inventory items that you choose to provide.
      </p>
      <p>
        <strong>What we never collect:</strong> RechargeWise never asks for or stores OTPs, UPI PINs, banking passwords, call logs, or SMS contents.
      </p>
      <p>
        You may export or permanently delete your account data at any time from Settings.
      </p>
    </div>
  );
}

export function TermsPage() {
  return (
    <div className="max-w-3xl mx-auto px-4 py-10 space-y-4 text-sm leading-relaxed">
      <h1 className="text-2xl font-bold">Terms of Use & Disclaimers</h1>
      <p>
        RechargeWise is an independent comparison and recommendation platform. It is not officially endorsed by TRAI or any telecom operator.
      </p>
      <p>
        Telecom plan prices, validity, eligibility, and bundled subscription terms are subject to change by providers. Always confirm final terms on the official operator or provider checkout page.
      </p>
    </div>
  );
}

export function FeedbackPage() {
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [sent, setSent] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/notifications/feedback/", {
      method: "POST",
      body: JSON.stringify({
        feedback_type: "missing_plan",
        subject,
        description,
      }),
    });
    setSent(true);
    setSubject("");
    setDescription("");
  };

  return (
    <div className="max-w-xl mx-auto px-4 py-10 space-y-4">
      <h1 className="text-2xl font-bold">Report an Issue or Suggest a Plan</h1>
      <form onSubmit={submit} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
        <input
          required
          value={subject}
          onChange={(e) => setSubject(e.target.value)}
          placeholder="Subject"
          className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
        />
        <textarea
          required
          rows={4}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Describe the issue or missing plan..."
          className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
        />
        <button className="px-5 py-2.5 rounded-xl bg-brand-600 text-white text-sm font-semibold">
          Submit Report
        </button>
        {sent && <p className="text-xs text-emerald-600">Submitted! Our admins will review it.</p>}
      </form>
    </div>
  );
}
