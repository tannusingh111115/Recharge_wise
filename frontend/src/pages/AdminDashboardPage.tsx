import React, { useEffect, useState } from "react";
import { Check, Play, ShieldCheck, Upload, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../lib/api";

export function AdminDashboardPage() {
  const { user } = useAuth();
  const [monitoring, setMonitoring] = useState<any>(null);
  const [sources, setSources] = useState<any[]>([]);
  const [verifications, setVerifications] = useState<any[]>([]);
  const [feedback, setFeedback] = useState<any[]>([]);
  const [users, setUsers] = useState<any[]>([]);
  const [csvText, setCsvText] = useState(
    "operator_slug,plan_code,name,price,validity_days,daily_data_gb,supports_5g\njio,JIO-299-28,Jio Value 1.5GB/day,299,28,1.5,true"
  );
  const [importMsg, setImportMsg] = useState("");

  const loadAll = () => {
    apiFetch("/automation/monitoring/").then(setMonitoring).catch(() => {});
    apiFetch<any[]>("/automation/sources/").then(setSources).catch(() => {});
    apiFetch<{ results: any[] }>("/automation/verifications/?status=pending_review")
      .then((r) => setVerifications(r.results || []))
      .catch(() => {});
    apiFetch<{ results: any[] }>("/notifications/feedback/")
      .then((r) => setFeedback(r.results || []))
      .catch(() => {});
    apiFetch<{ results: any[] }>("/auth/admin/users/")
      .then((r) => setUsers(r.results || []))
      .catch(() => {});
  };

  useEffect(() => {
    if (user?.role === "admin") loadAll();
  }, [user]);

  if (!user || user.role !== "admin") {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center">
        <h1 className="text-xl font-bold text-red-600">Administrator Access Required</h1>
        <p className="text-sm text-slate-500 mt-2">This area is protected by role-based access control.</p>
      </div>
    );
  }

  const runSource = async (id: number) => {
    await apiFetch(`/automation/sources/${id}/run/`, { method: "POST" });
    loadAll();
  };

  const toggleSourceEnabled = async (s: any) => {
    await apiFetch(`/automation/sources/${s.id}/`, {
      method: "PATCH",
      body: JSON.stringify({ is_enabled: !s.is_enabled }),
    });
    loadAll();
  };

  const toggleUserActive = async (u: any) => {
    await apiFetch(`/auth/admin/users/${u.id}/`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: !u.is_active }),
    });
    loadAll();
  };

  const reviewChange = async (id: string, action: "approve" | "reject") => {
    await apiFetch(`/automation/verifications/${id}/${action}/`, { method: "POST" });
    loadAll();
  };

  const handleImport = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiFetch<any>("/automation/import/", {
      method: "POST",
      body: JSON.stringify({ csv_text: csvText }),
    });
    setImportMsg(`Import ${res.status}: added=${res.records_added}, updated=${res.records_updated}, flagged=${res.records_flagged}`);
    loadAll();
  };

  const resolveFeedback = async (id: string) => {
    await apiFetch(`/notifications/feedback/${id}/admin/`, {
      method: "PATCH",
      body: JSON.stringify({ status: "resolved" }),
    });
    loadAll();
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <ShieldCheck className="h-6 w-6 text-amber-600" />
            RechargeWise Admin & Automation Control Center
          </h1>
          <p className="text-sm text-slate-500">Manage data sources, pending price verifications, CSV imports, and user reports.</p>
        </div>
      </div>

      {monitoring && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <p className="text-xs text-slate-500">Active Plans</p>
            <p className="text-2xl font-bold">{monitoring.active_plans_count}</p>
          </div>
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <p className="text-xs text-slate-500">Stale Plans (&gt;7d)</p>
            <p className="text-2xl font-bold text-amber-600">{monitoring.stale_plans_count}</p>
          </div>
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <p className="text-xs text-slate-500">Pending Reviews</p>
            <p className="text-2xl font-bold text-brand-600">{monitoring.pending_reviews_count}</p>
          </div>
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <p className="text-xs text-slate-500">Failed Runs</p>
            <p className="text-2xl font-bold text-red-600">{monitoring.failed_runs_count}</p>
          </div>
        </div>
      )}

      {/* Data Sources */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
        <h2 className="font-semibold text-lg">Automated Data Sources (Daily 4:30 AM IST)</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-4">Source</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 pr-4">Last Run</th>
                <th className="py-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {sources.map((s) => (
                <tr key={s.id}>
                  <td className="py-3 pr-4 font-medium">{s.name}</td>
                  <td className="py-3 pr-4">
                    <span className="text-xs px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800">{s.status}</span>
                  </td>
                  <td className="py-3 pr-4 text-xs text-slate-500">
                    {s.last_run_at ? new Date(s.last_run_at).toLocaleString() : "Never"}
                  </td>
                  <td className="py-3 flex gap-2">
                    <button
                      onClick={() => runSource(s.id)}
                      className="inline-flex items-center gap-1 px-3 py-1 rounded-lg bg-brand-600 text-white text-xs font-semibold"
                    >
                      <Play className="h-3 w-3" /> Run Now
                    </button>
                    <button
                      onClick={() => toggleSourceEnabled(s)}
                      className="px-3 py-1 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium"
                    >
                      {s.is_enabled ? "Disable" : "Enable"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Pending Verifications & CSV Import */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
          <h2 className="font-semibold">Flagged Changes Awaiting Review ({verifications.length})</h2>
          {verifications.length === 0 ? (
            <p className="text-sm text-slate-500">No flagged changes pending review.</p>
          ) : (
            <div className="space-y-3">
              {verifications.map((v) => (
                <div key={v.id} className="p-3.5 rounded-xl border border-amber-200 dark:border-amber-900 bg-amber-50/40 dark:bg-amber-950/20 text-xs space-y-2">
                  <p className="font-semibold">{v.target_label}</p>
                  <pre className="text-[11px] overflow-x-auto">{JSON.stringify(v.diff_payload)}</pre>
                  <div className="flex gap-2">
                    <button onClick={() => reviewChange(v.id, "approve")} className="inline-flex items-center gap-1 px-3 py-1 rounded bg-emerald-600 text-white font-semibold">
                      <Check className="h-3 w-3" /> Approve
                    </button>
                    <button onClick={() => reviewChange(v.id, "reject")} className="inline-flex items-center gap-1 px-3 py-1 rounded bg-red-600 text-white font-semibold">
                      <X className="h-3 w-3" /> Reject
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <form onSubmit={handleImport} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-3">
          <h2 className="font-semibold flex items-center gap-2"><Upload className="h-4 w-4 text-brand-600" /> Structured CSV Import</h2>
          <textarea
            value={csvText}
            onChange={(e) => setCsvText(e.target.value)}
            rows={5}
            className="w-full p-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 font-mono text-xs"
          />
          <button className="px-4 py-2 rounded-xl bg-brand-600 text-white text-sm font-semibold">
            Validate & Import Plans
          </button>
          {importMsg && <p className="text-xs text-emerald-600 font-medium">{importMsg}</p>}
        </form>
      </div>

      {/* User Feedback */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
        <h2 className="font-semibold">User Feedback & Data Correction Reports</h2>
        {feedback.length === 0 ? (
          <p className="text-sm text-slate-500">No reports submitted.</p>
        ) : (
          <div className="space-y-2 text-sm">
            {feedback.map((f) => (
              <div key={f.id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-4">
                <div>
                  <p className="font-semibold">{f.subject} <span className="text-xs font-normal text-slate-500">({f.status})</span></p>
                  <p className="text-xs text-slate-500">{f.description}</p>
                </div>
                {f.status === "open" && (
                  <button onClick={() => resolveFeedback(f.id)} className="px-3 py-1 rounded-lg bg-emerald-600 text-white text-xs font-semibold shrink-0">
                    Mark Resolved
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* User Management */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
        <h2 className="font-semibold">User Accounts ({users.length})</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-4">Email</th>
                <th className="py-2 pr-4">Role</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2.5 pr-4">{u.email}</td>
                  <td className="py-2.5 pr-4 capitalize">{u.role}</td>
                  <td className="py-2.5 pr-4">{u.is_active ? "Active" : "Disabled"}</td>
                  <td className="py-2.5">
                    {u.id !== user.id && (
                      <button
                        onClick={() => toggleUserActive(u)}
                        className="px-3 py-1 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium"
                      >
                        {u.is_active ? "Disable" : "Enable"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
