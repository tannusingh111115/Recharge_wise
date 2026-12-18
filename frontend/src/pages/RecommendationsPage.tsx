import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, CheckCircle2, Sliders, Sparkles, XCircle } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../lib/api";
import { RecommendationItem } from "../types";

const CATEGORY_LABELS: Record<string, string> = {
  best_overall: "Best Overall",
  cheapest_suitable: "Cheapest Suitable",
  best_bundle: "Best Bundle",
  long_validity: "Long Validity",
  data_focused: "Data Focused",
  entertainment: "Entertainment",
  productivity_ai: "AI & Productivity",
  best_value: "Best Overall Value",
};

export function RecommendationsPage() {
  const { user } = useAuth();
  const [recs, setRecs] = useState<RecommendationItem[]>([]);
  const [activeCat, setActiveCat] = useState("best_overall");
  const [loading, setLoading] = useState(true);

  const [weights, setWeights] = useState<Record<string, number>>({
    affordability: 8,
    data: 7,
    calling: 7,
    validity: 6,
    ott: 5,
    ai: 4,
  });

  const fetchRecs = (overrideWeights?: Record<string, number>) => {
    setLoading(true);
    let guestPrefs: any = null;
    if (!user) {
      try {
        guestPrefs = JSON.parse(localStorage.getItem("rw_guest_prefs") || "null");
      } catch {
        guestPrefs = null;
      }
    }
    const body: any = { save: Boolean(user) };
    if (!user) {
      body.preferences = { ...(guestPrefs || {}), priority_weights: overrideWeights || weights };
    } else if (overrideWeights) {
      body.preferences = { ...(user.preferences || {}), priority_weights: overrideWeights };
    }

    apiFetch<{ recommendations: RecommendationItem[] }>("/recommendations/generate/", {
      method: "POST",
      body: JSON.stringify(body),
    })
      .then((res) => {
        setRecs(res.recommendations || []);
      })
      .catch(() => setRecs([]))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (user?.preferences?.priority_weights) {
      setWeights((prev) => ({ ...prev, ...user.preferences.priority_weights }));
    }
    fetchRecs();
  }, [user]);

  const activeRec = recs.find((r) => r.category === activeCat) || recs[0];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Sparkles className="h-6 w-6 text-brand-600" />
            Personalised Recommendations
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Adjust your priorities below to re-score plans in real time.
          </p>
        </div>
        <Link
          to="/onboarding"
          className="px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-sm font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          Edit Full Preferences
        </Link>
      </div>

      {/* Live Priority Sliders */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold flex items-center gap-2">
            <Sliders className="h-4 w-4 text-brand-600" /> Priority Weights (0–10)
          </h2>
          <button
            onClick={() => fetchRecs(weights)}
            className="px-4 py-1.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold"
          >
            Recalculate Rankings
          </button>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
          {["affordability", "data", "calling", "validity", "ott", "ai"].map((k) => (
            <div key={k} className="space-y-1">
              <div className="flex justify-between text-xs font-medium capitalize">
                <span>{k}</span>
                <span className="text-brand-600 font-bold">{weights[k] ?? 5}</span>
              </div>
              <input
                type="range"
                min={0}
                max={10}
                value={weights[k] ?? 5}
                onChange={(e) => setWeights({ ...weights, [k]: Number(e.target.value) })}
                className="w-full"
              />
            </div>
          ))}
        </div>
      </div>

      {/* Category Tabs */}
      <div className="flex flex-wrap gap-2">
        {recs.map((r) => (
          <button
            key={r.category}
            onClick={() => setActiveCat(r.category)}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold border transition-colors ${
              activeRec?.category === r.category
                ? "bg-brand-600 text-white border-brand-600"
                : "bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 hover:border-brand-400"
            }`}
          >
            {CATEGORY_LABELS[r.category] || r.category}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="h-64 rounded-2xl bg-slate-200 dark:bg-slate-800 animate-pulse" />
      ) : activeRec ? (
        <div className="grid lg:grid-cols-12 gap-6">
          <div className="lg:col-span-7 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-5">
            <div className="flex items-start justify-between gap-4">
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-brand-600">
                  {CATEGORY_LABELS[activeRec.category]} • {activeRec.plan_detail.operator_detail?.short_name}
                </span>
                <Link to={`/plans/${activeRec.plan_detail.id}`} className="block text-2xl font-bold hover:text-brand-600 mt-1">
                  {activeRec.plan_detail.name}
                </Link>
                <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
                  {activeRec.explanation_summary}
                </p>
              </div>
              <div className="text-right shrink-0">
                <div className="text-3xl font-extrabold text-brand-600">{activeRec.score_total}/100</div>
                <p className="text-sm font-bold mt-1">₹{activeRec.plan_detail.price} ({activeRec.plan_detail.validity_days}d)</p>
              </div>
            </div>

            {/* 3 Value Concepts */}
            <div className="grid sm:grid-cols-3 gap-3 bg-slate-50 dark:bg-slate-950 p-4 rounded-xl text-sm">
              <div>
                <p className="text-xs text-slate-500">Advertised Bundle Value</p>
                <p className="font-bold">₹{activeRec.advertised_bundle_value}/mo</p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Your Usable Benefit Value</p>
                <p className="font-bold text-emerald-600">₹{activeRec.usable_benefit_value}/mo</p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Incremental Value vs Cheapest</p>
                <p className={`font-bold ${activeRec.incremental_value >= 0 ? "text-emerald-600" : "text-amber-600"}`}>
                  {activeRec.incremental_value >= 0 ? "+" : ""}₹{activeRec.incremental_value}/mo
                </p>
              </div>
            </div>

            {/* Met / Unmet */}
            <div className="grid sm:grid-cols-2 gap-4 text-sm">
              <div className="space-y-1.5">
                <p className="font-semibold text-xs uppercase text-slate-500">Requirements Met</p>
                {activeRec.met_requirements.map((m, i) => (
                  <p key={i} className="flex items-start gap-1.5 text-xs text-emerald-700 dark:text-emerald-300">
                    <CheckCircle2 className="h-4 w-4 shrink-0" /> {m}
                  </p>
                ))}
              </div>
              <div className="space-y-1.5">
                <p className="font-semibold text-xs uppercase text-slate-500">Trade-offs & Disadvantages</p>
                {activeRec.unmet_requirements.concat(activeRec.disadvantages).length === 0 ? (
                  <p className="text-xs text-slate-500">No major trade-offs detected.</p>
                ) : (
                  activeRec.unmet_requirements.concat(activeRec.disadvantages).map((u, i) => (
                    <p key={i} className="flex items-start gap-1.5 text-xs text-amber-700 dark:text-amber-300">
                      <AlertCircle className="h-4 w-4 shrink-0" /> {u}
                    </p>
                  ))
                )}
              </div>
            </div>

            {/* Overlap Detection */}
            {(activeRec.relevant_benefits.length > 0 || activeRec.unused_or_overlapping_benefits.length > 0) && (
              <div className="space-y-2 pt-2 border-t border-slate-100 dark:border-slate-800">
                <p className="font-semibold text-sm">Subscription Overlap & Relevance Check</p>
                <div className="space-y-1.5 text-xs">
                  {activeRec.relevant_benefits.map((b, i) => (
                    <div key={i} className="p-2.5 rounded-lg bg-emerald-50 dark:bg-emerald-950/30 flex justify-between">
                      <span><strong>{b.service} ({b.tier})</strong> — {b.replaces_or_extends}</span>
                      <span className="font-semibold text-emerald-700 dark:text-emerald-300">+₹{b.monthly_value}/mo usable</span>
                    </div>
                  ))}
                  {activeRec.unused_or_overlapping_benefits.map((u, i) => (
                    <div key={i} className="p-2.5 rounded-lg bg-slate-100 dark:bg-slate-800 flex items-center justify-between text-slate-600 dark:text-slate-300">
                      <span className="flex items-center gap-1.5">
                        <XCircle className="h-3.5 w-3.5 text-amber-500" />
                        <strong>{u.service} ({u.tier})</strong> — {u.reason}
                      </span>
                      <span className="font-semibold">₹0 counted</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Score Breakdown & Runner-up */}
          <div className="lg:col-span-5 space-y-4">
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
              <h2 className="font-semibold">Transparent Score Breakdown</h2>
              <div className="space-y-3">
                {activeRec.breakdowns.map((b) => (
                  <div key={b.criterion} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="font-medium">{b.criterion} (w={b.weight})</span>
                      <span className="font-bold">{b.raw_score}/100</span>
                    </div>
                    <div className="h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                      <div
                        className="h-full bg-brand-600 rounded-full"
                        style={{ width: `${Math.min(100, b.raw_score)}%` }}
                      />
                    </div>
                    <p className="text-[11px] text-slate-500">{b.notes}</p>
                  </div>
                ))}
              </div>
            </div>

            {activeRec.runner_up_comparison?.plan_name && (
              <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 text-sm space-y-1">
                <p className="text-xs font-semibold uppercase text-slate-500">Runner-up Comparison</p>
                <p className="font-semibold">
                  {activeRec.runner_up_comparison.operator} — {activeRec.runner_up_comparison.plan_name} (₹{activeRec.runner_up_comparison.price})
                </p>
                <p className="text-xs text-slate-500">
                  Scored {activeRec.runner_up_comparison.score_total}/100 (beats runner-up by {activeRec.runner_up_comparison.score_diff} pts).
                </p>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="p-8 text-center bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800">
          No recommendations generated yet.
        </div>
      )}
    </div>
  );
}
