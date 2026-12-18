import React, { useEffect, useState } from "react";
import { CheckCircle2, Scale } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../lib/api";

export function BundleOptimiserPage() {
  const { user } = useAuth();
  const [periodDays, setPeriodDays] = useState(84);
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    let guestPrefs: any = null;
    if (!user) {
      try {
        guestPrefs = JSON.parse(localStorage.getItem("rw_guest_prefs") || "null");
      } catch {
        guestPrefs = null;
      }
    }
    apiFetch("/recommendations/optimise/", {
      method: "POST",
      body: JSON.stringify({
        period_days: periodDays,
        ...(user ? {} : { preferences: guestPrefs || { preferred_ott_services: ["netflix", "jiohotstar"] } }),
      }),
    })
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [periodDays, user]);

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Scale className="h-6 w-6 text-brand-600" />
            Bundle vs Separate Subscription Optimiser
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Should you buy a telecom bundle or recharge cheaply and buy subscriptions separately?
          </p>
        </div>
        <select
          value={periodDays}
          onChange={(e) => setPeriodDays(Number(e.target.value))}
          className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm font-medium"
        >
          <option value={30}>Compare over 30 Days</option>
          <option value={84}>Compare over 84 Days</option>
          <option value={365}>Compare over 365 Days</option>
        </select>
      </div>

      {loading ? (
        <div className="h-56 rounded-2xl bg-slate-200 dark:bg-slate-800 animate-pulse" />
      ) : data?.options ? (
        <>
          <div className="p-4 rounded-2xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-900 text-sm text-emerald-900 dark:text-emerald-200 font-medium">
            {data.explanation}
          </div>

          <div className="grid md:grid-cols-3 gap-5">
            {data.options.map((opt: any) => {
              const isWinner = opt.id === data.recommended_option_id;
              return (
                <div
                  key={opt.id}
                  className={`p-6 rounded-2xl bg-white dark:bg-slate-900 border space-y-4 ${
                    isWinner
                      ? "border-emerald-500 ring-2 ring-emerald-500/20"
                      : "border-slate-200 dark:border-slate-800"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <h2 className="font-bold text-base">{opt.label}</h2>
                    {isWinner && (
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300">
                        <CheckCircle2 className="h-3.5 w-3.5" /> Best
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-500">
                    Base Plan: {opt.operator} — {opt.plan_name}
                  </p>
                  <div className="text-3xl font-extrabold">₹{opt.total_cost}</div>
                  <div className="space-y-1 text-xs text-slate-600 dark:text-slate-400 pt-2 border-t border-slate-100 dark:border-slate-800">
                    <div className="flex justify-between">
                      <span>Telecom cost ({periodDays}d)</span>
                      <span className="font-semibold">₹{opt.telecom_cost}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Separate subscriptions ({periodDays}d)</span>
                      <span className="font-semibold">₹{opt.separate_subscriptions_cost}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Relevant benefits</span>
                      <span className="font-semibold text-emerald-600">{opt.relevant_benefits_count}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Unused / overlapping</span>
                      <span className="font-semibold">{opt.unused_benefits_count}</span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </>
      ) : null}
    </div>
  );
}
