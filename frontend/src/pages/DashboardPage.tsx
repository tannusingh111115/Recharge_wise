import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bell, Bookmark, Check, Clock, Sparkles, Wallet } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../lib/api";

export function DashboardPage() {
  const { user } = useAuth();
  const [saved, setSaved] = useState<any[]>([]);
  const [recent, setRecent] = useState<any[]>([]);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);

  const loadDashboard = () => {
    apiFetch<{ results: any[] }>("/telecom/saved-plans/").then((r) => setSaved(r.results || [])).catch(() => {});
    apiFetch<{ results: any[] }>("/telecom/recently-viewed/").then((r) => setRecent(r.results || [])).catch(() => {});
    apiFetch<{ results: any[] }>("/notifications/alerts/").then((r) => setAlerts(r.results || [])).catch(() => {});
    apiFetch<{ results: any[] }>("/recommendations/history/").then((r) => setHistory(r.results || [])).catch(() => {});
  };

  useEffect(() => {
    if (user) loadDashboard();
  }, [user]);

  const markRead = async (id: string) => {
    await apiFetch(`/notifications/alerts/${id}/read/`, { method: "POST" });
    loadDashboard();
  };

  if (!user) {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center space-y-4">
        <h1 className="text-2xl font-bold">Sign in to view your Dashboard</h1>
        <Link to="/login" className="inline-block px-5 py-2.5 rounded-xl bg-brand-600 text-white font-semibold">
          Log in
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">
            Welcome, {user.profile?.display_name || user.email}
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Circle: {user.profile?.telecom_circle_name || "Pan-India"} • Combined Budget: ₹{user.preferences?.combined_monthly_budget}/mo
          </p>
        </div>
        <div className="flex gap-2">
          <Link to="/onboarding" className="px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-sm font-medium">
            Update Preferences
          </Link>
          <Link to="/recommendations" className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-brand-600 text-white text-sm font-semibold">
            <Sparkles className="h-4 w-4" /> View Matches
          </Link>
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-4">
        <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-1">
          <p className="text-xs text-slate-500 flex items-center gap-1.5"><Wallet className="h-4 w-4" /> Monthly Telecom Budget</p>
          <p className="text-2xl font-bold">₹{user.preferences?.monthly_telecom_budget}</p>
        </div>
        <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-1">
          <p className="text-xs text-slate-500 flex items-center gap-1.5"><Bookmark className="h-4 w-4" /> Saved Plans</p>
          <p className="text-2xl font-bold">{saved.length}</p>
        </div>
        <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-1">
          <p className="text-xs text-slate-500 flex items-center gap-1.5"><Clock className="h-4 w-4" /> Recharge Expiry</p>
          <p className="text-2xl font-bold">{user.preferences?.current_recharge_expiry_date || "Not set"}</p>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Alerts */}
        <div id="alerts" className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
          <h2 className="font-semibold flex items-center gap-2"><Bell className="h-4 w-4 text-brand-600" /> Alerts & Notifications</h2>
          {alerts.length === 0 ? (
            <p className="text-sm text-slate-500">No notifications yet.</p>
          ) : (
            <div className="space-y-2.5">
              {alerts.map((a) => (
                <div key={a.id} className={`p-3 rounded-xl border text-sm flex items-start justify-between gap-3 ${a.is_read ? "border-slate-100 dark:border-slate-800 opacity-70" : "border-blue-200 dark:border-blue-900 bg-blue-50/50 dark:bg-blue-950/20"}`}>
                  <div>
                    <p className="font-semibold">{a.title}</p>
                    <p className="text-xs text-slate-600 dark:text-slate-400">{a.message}</p>
                  </div>
                  {!a.is_read && (
                    <button onClick={() => markRead(a.id)} className="text-xs text-brand-600 font-semibold shrink-0 inline-flex items-center gap-1">
                      <Check className="h-3.5 w-3.5" /> Read
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Saved & Recently Viewed */}
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
          <h2 className="font-semibold">Saved & Recently Viewed Plans</h2>
          {saved.length === 0 && recent.length === 0 ? (
            <p className="text-sm text-slate-500">Explore plans to save or view them here.</p>
          ) : (
            <div className="space-y-2 text-sm">
              {saved.map((s) => (
                <Link key={s.id} to={`/plans/${s.plan}`} className="block p-3 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 hover:border-brand-500">
                  <div className="flex justify-between font-semibold">
                    <span>[Saved] {s.plan_detail?.operator_detail?.short_name} — {s.plan_detail?.name}</span>
                    <span>₹{s.plan_detail?.price}</span>
                  </div>
                </Link>
              ))}
              {recent.slice(0, 4).map((r) => (
                <Link key={r.id} to={`/plans/${r.plan}`} className="block p-3 rounded-xl border border-slate-100 dark:border-slate-800 hover:border-brand-500">
                  <div className="flex justify-between">
                    <span>{r.plan_detail?.operator_detail?.short_name} — {r.plan_detail?.name}</span>
                    <span className="font-semibold">₹{r.plan_detail?.price}</span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>

      {history.length > 0 && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-3">
          <h2 className="font-semibold">Recent Recommendation History</h2>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
            {history.slice(0, 4).map((h) => (
              <Link key={h.id} to={`/plans/${h.plan}`} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 space-y-1">
                <p className="font-bold uppercase text-brand-600">{h.category.replace("_", " ")}</p>
                <p className="font-semibold">{h.plan_detail?.name}</p>
                <p className="text-slate-500">Score: {h.score_total}/100 • ₹{h.plan_detail?.price}</p>
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
