import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Bookmark, Check, Filter, Search, Scale } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../lib/api";
import { Operator, TelecomCircle, TelecomPlan } from "../types";

export function PlansExplorerPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [plans, setPlans] = useState<TelecomPlan[]>([]);
  const [operators, setOperators] = useState<Operator[]>([]);
  const [circles, setCircles] = useState<TelecomCircle[]>([]);
  const [loading, setLoading] = useState(true);
  const [savedIds, setSavedIds] = useState<Set<string>>(new Set());
  const [compareIds, setCompareIds] = useState<string[]>(() => {
    try {
      return JSON.parse(localStorage.getItem("rw_compare_ids") || "[]");
    } catch {
      return [];
    }
  });

  // Filters
  const [search, setSearch] = useState("");
  const [operator, setOperator] = useState("");
  const [circle, setCircle] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [minValidity, setMinValidity] = useState("");
  const [only5g, setOnly5g] = useState(false);
  const [hasOtt, setHasOtt] = useState(false);
  const [ordering, setOrdering] = useState("price");

  useEffect(() => {
    apiFetch<Operator[]>("/telecom/operators/").then(setOperators).catch(() => {});
    apiFetch<TelecomCircle[]>("/telecom/circles/").then(setCircles).catch(() => {});
    if (user) {
      apiFetch<{ results: Array<{ plan: string }> }>("/telecom/saved-plans/")
        .then((res) => setSavedIds(new Set((res.results || []).map((r) => r.plan))))
        .catch(() => {});
    }
  }, [user]);

  useEffect(() => {
    setLoading(true);
    const params = new URLSearchParams();
    if (search) params.set("search", search);
    if (operator) params.set("operator", operator);
    if (circle) params.set("circle", circle);
    if (maxPrice) params.set("max_price", maxPrice);
    if (minValidity) params.set("min_validity", minValidity);
    if (only5g) params.set("supports_5g", "true");
    if (hasOtt) params.set("has_ott", "true");
    if (ordering) params.set("ordering", ordering);

    apiFetch<{ results: TelecomPlan[] }>(`/telecom/plans/?${params.toString()}`)
      .then((res) => setPlans(res.results || []))
      .catch(() => setPlans([]))
      .finally(() => setLoading(false));
  }, [search, operator, circle, maxPrice, minValidity, only5g, hasOtt, ordering]);

  const toggleCompare = (id: string) => {
    const next = compareIds.includes(id)
      ? compareIds.filter((x) => x !== id)
      : [...compareIds, id].slice(0, 4);
    setCompareIds(next);
    localStorage.setItem("rw_compare_ids", JSON.stringify(next));
  };

  const toggleSave = async (id: string) => {
    if (!user) {
      navigate("/login");
      return;
    }
    const res = await apiFetch<{ saved: boolean }>("/telecom/saved-plans/toggle/", {
      method: "POST",
      body: JSON.stringify({ plan: id }),
    });
    const next = new Set(savedIds);
    if (res.saved) next.add(id);
    else next.delete(id);
    setSavedIds(next);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Telecom Plan Explorer</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Filter by operator, budget, validity, data, 5G, circle, and bundled subscriptions.
          </p>
        </div>
        {compareIds.length > 0 && (
          <Link
            to="/compare"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-brand-600 text-white text-sm font-semibold"
          >
            <Scale className="h-4 w-4" />
            Compare ({compareIds.length}/4)
          </Link>
        )}
      </div>

      {/* Filters */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4 space-y-4">
        <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <div className="relative lg:col-span-2">
            <Search className="h-4 w-4 absolute left-3 top-3 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search plans, OTT (Netflix, Prime, Hotstar)..."
              className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>
          <select
            value={operator}
            onChange={(e) => setOperator(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
          >
            <option value="">All Operators</option>
            {operators.map((op) => (
              <option key={op.id} value={op.slug}>{op.name}</option>
            ))}
          </select>
          <select
            value={circle}
            onChange={(e) => setCircle(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
          >
            <option value="">All Circles</option>
            {circles.map((c) => (
              <option key={c.id} value={c.code}>{c.name}</option>
            ))}
          </select>
          <select
            value={ordering}
            onChange={(e) => setOrdering(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
          >
            <option value="price">Sort: Price (Low to High)</option>
            <option value="-price">Sort: Price (High to Low)</option>
            <option value="-validity_days">Sort: Validity (Longest)</option>
            <option value="-daily_data_gb">Sort: Daily Data</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-4 text-sm">
          <div className="flex items-center gap-2">
            <Filter className="h-4 w-4 text-slate-400" />
            <input
              type="number"
              value={maxPrice}
              onChange={(e) => setMaxPrice(e.target.value)}
              placeholder="Max ₹"
              className="w-24 px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
            <input
              type="number"
              value={minValidity}
              onChange={(e) => setMinValidity(e.target.value)}
              placeholder="Min Days"
              className="w-24 px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>
          <label className="flex items-center gap-1.5">
            <input type="checkbox" checked={only5g} onChange={(e) => setOnly5g(e.target.checked)} />
            5G Ready
          </label>
          <label className="flex items-center gap-1.5">
            <input type="checkbox" checked={hasOtt} onChange={(e) => setHasOtt(e.target.checked)} />
            Includes OTT
          </label>
        </div>
      </div>

      {loading ? (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-48 rounded-2xl bg-slate-200 dark:bg-slate-800 animate-pulse" />
          ))}
        </div>
      ) : plans.length === 0 ? (
        <div className="text-center py-12 bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800">
          <p className="font-semibold">No plans match those exact filters.</p>
          <p className="text-sm text-slate-500 mt-1">Try widening your price or validity range.</p>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {plans.map((p) => {
            const inCompare = compareIds.includes(p.id);
            const isSaved = savedIds.has(p.id);
            return (
              <div
                key={p.id}
                className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 flex flex-col justify-between gap-4"
              >
                <div className="space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="text-xs font-bold uppercase tracking-wider text-brand-600 dark:text-blue-400">
                        {p.operator_detail?.short_name} • {p.connection_type}
                      </span>
                      <Link to={`/plans/${p.id}`} className="block font-bold text-lg hover:text-brand-600">
                        {p.name}
                      </Link>
                    </div>
                    <div className="text-right">
                      <span className="text-2xl font-extrabold">₹{p.price}</span>
                      <p className="text-xs text-slate-500">₹{p.monthly_equivalent_price}/mo</p>
                    </div>
                  </div>

                  <div className="grid grid-cols-3 gap-2 pt-2 text-center bg-slate-50 dark:bg-slate-950 rounded-xl p-2.5 text-xs">
                    <div>
                      <p className="text-slate-500">Validity</p>
                      <p className="font-bold">{p.validity_days} Days</p>
                    </div>
                    <div>
                      <p className="text-slate-500">Data</p>
                      <p className="font-bold">
                        {p.daily_data_gb ? `${p.daily_data_gb} GB/d` : `${p.total_data_gb} GB`}
                      </p>
                    </div>
                    <div>
                      <p className="text-slate-500">Network</p>
                      <p className="font-bold">{p.supports_5g ? "4G / 5G" : "4G"}</p>
                    </div>
                  </div>

                  {p.bundled_subscriptions?.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {p.bundled_subscriptions.map((bs) => (
                        <span
                          key={bs.id}
                          className="text-xs px-2 py-0.5 rounded-md bg-emerald-50 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-300"
                        >
                          {bs.tier.subscription_name} ({bs.tier.tier_name})
                        </span>
                      ))}
                    </div>
                  )}

                  {p.is_demonstration_data && (
                    <p className="text-[11px] text-amber-700 dark:text-amber-400">
                      Demonstration Data • Verify before recharge
                    </p>
                  )}
                </div>

                <div className="flex items-center gap-2 pt-2 border-t border-slate-100 dark:border-slate-800">
                  <Link
                    to={`/plans/${p.id}`}
                    className="flex-1 text-center py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-semibold"
                  >
                    Details
                  </Link>
                  <button
                    onClick={() => toggleCompare(p.id)}
                    className={`px-3 py-2 rounded-xl text-xs font-semibold border ${
                      inCompare
                        ? "bg-brand-600 text-white border-brand-600"
                        : "border-slate-200 dark:border-slate-700"
                    }`}
                  >
                    {inCompare ? "Comparing" : "Compare"}
                  </button>
                  <button
                    onClick={() => toggleSave(p.id)}
                    title="Save plan"
                    className={`p-2 rounded-xl border ${
                      isSaved
                        ? "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300"
                        : "border-slate-200 dark:border-slate-700"
                    }`}
                  >
                    {isSaved ? <Check className="h-4 w-4" /> : <Bookmark className="h-4 w-4" />}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
