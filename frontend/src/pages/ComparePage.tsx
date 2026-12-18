import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Trash2 } from "lucide-react";
import { apiFetch } from "../lib/api";
import { TelecomPlan } from "../types";

export function ComparePage() {
  const [plans, setPlans] = useState<TelecomPlan[]>([]);
  const [loading, setLoading] = useState(true);

  const loadComparison = () => {
    const ids: string[] = JSON.parse(localStorage.getItem("rw_compare_ids") || "[]");
    if (ids.length === 0) {
      setPlans([]);
      setLoading(false);
      return;
    }
    apiFetch<{ plans: TelecomPlan[] }>("/telecom/plans/compare/", {
      method: "POST",
      body: JSON.stringify({ plan_ids: ids }),
    })
      .then((res) => setPlans(res.plans || []))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadComparison();
  }, []);

  const removePlan = (id: string) => {
    const ids: string[] = JSON.parse(localStorage.getItem("rw_compare_ids") || "[]");
    const next = ids.filter((x) => x !== id);
    localStorage.setItem("rw_compare_ids", JSON.stringify(next));
    loadComparison();
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Compare Telecom Plans (Up to 4)</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Exact tier-by-tier comparison highlighting meaningful differences.
          </p>
        </div>
        <Link to="/plans" className="text-sm font-semibold text-brand-600 hover:underline">
          + Add Plans
        </Link>
      </div>

      {loading ? (
        <div className="h-48 rounded-2xl bg-slate-200 dark:bg-slate-800 animate-pulse" />
      ) : plans.length === 0 ? (
        <div className="p-10 text-center bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800">
          <p className="font-semibold">No plans selected for comparison.</p>
          <Link to="/plans" className="inline-block mt-3 px-4 py-2 rounded-xl bg-brand-600 text-white text-sm font-semibold">
            Browse Plans
          </Link>
        </div>
      ) : (
        <div className="overflow-x-auto bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl">
          <table className="w-full text-sm text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950">
              <tr>
                <th className="p-4 font-semibold">Attribute</th>
                {plans.map((p) => (
                  <th key={p.id} className="p-4 min-w-[200px]">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="text-xs text-brand-600 font-bold">{p.operator_detail?.short_name}</span>
                        <p className="font-bold">{p.name}</p>
                      </div>
                      <button onClick={() => removePlan(p.id)} className="text-slate-400 hover:text-red-500">
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              <tr>
                <td className="p-4 font-medium text-slate-500">Price</td>
                {plans.map((p) => (
                  <td key={p.id} className="p-4 font-bold text-lg">
                    ₹{p.price} <span className="text-xs font-normal text-slate-500">(₹{p.monthly_equivalent_price}/mo)</span>
                  </td>
                ))}
              </tr>
              <tr>
                <td className="p-4 font-medium text-slate-500">Validity</td>
                {plans.map((p) => <td key={p.id} className="p-4">{p.validity_days} days</td>)}
              </tr>
              <tr>
                <td className="p-4 font-medium text-slate-500">Data</td>
                {plans.map((p) => (
                  <td key={p.id} className="p-4">
                    {p.daily_data_gb ? `${p.daily_data_gb} GB/day` : `${p.total_data_gb} GB total`}
                    <span className="block text-xs text-slate-500">~{p.effective_total_data_gb} GB total</span>
                  </td>
                ))}
              </tr>
              <tr>
                <td className="p-4 font-medium text-slate-500">Calling & SMS</td>
                {plans.map((p) => (
                  <td key={p.id} className="p-4">
                    {p.calling_details}
                    <span className="block text-xs text-slate-500">{p.sms_details}</span>
                  </td>
                ))}
              </tr>
              <tr>
                <td className="p-4 font-medium text-slate-500">5G & Circle</td>
                {plans.map((p) => (
                  <td key={p.id} className="p-4">
                    {p.supports_5g ? "5G Ready" : "4G Only"} • {p.is_pan_india ? "Pan-India" : "Selected Circles"}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="p-4 font-medium text-slate-500">Bundled Subscriptions (Exact Tier)</td>
                {plans.map((p) => (
                  <td key={p.id} className="p-4">
                    {p.bundled_subscriptions?.length > 0 ? (
                      <ul className="space-y-1 text-xs">
                        {p.bundled_subscriptions.map((bs) => (
                          <li key={bs.id} className="px-2 py-1 rounded bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300">
                            {bs.tier.subscription_name} ({bs.tier.tier_name}, {bs.duration_days}d)
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <span className="text-xs text-slate-400">None</span>
                    )}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="p-4 font-medium text-slate-500">Personalised Score</td>
                {plans.map((p) => (
                  <td key={p.id} className="p-4 font-bold text-brand-600">
                    {p.personalised_score !== undefined ? `${p.personalised_score}/100` : "Sign in to score"}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="p-4 font-medium text-slate-500">Last Verified</td>
                {plans.map((p) => (
                  <td key={p.id} className="p-4 text-xs text-slate-500">
                    {p.last_verified_at ? new Date(p.last_verified_at).toLocaleDateString() : "N/A"}
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
