import React, { useEffect, useState } from "react";
import { Plus, Trash2, Tv } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../lib/api";
import { DigitalSubscription, UserSubscription } from "../types";

export function SubscriptionsPage() {
  const { user } = useAuth();
  const [catalog, setCatalog] = useState<DigitalSubscription[]>([]);
  const [inventory, setInventory] = useState<UserSubscription[]>([]);
  const [category, setCategory] = useState("");
  const [selectedTier, setSelectedTier] = useState("");
  const [intent, setIntent] = useState<"continue" | "replace" | "cancel">("continue");
  const [renewalDate, setRenewalDate] = useState("");

  const loadData = () => {
    const q = category ? `?category=${category}` : "";
    apiFetch<{ results: DigitalSubscription[] }>(`/subscriptions/catalog/${q}`)
      .then((res) => setCatalog(res.results || []))
      .catch(() => {});
    if (user) {
      apiFetch<{ results: UserSubscription[] }>("/subscriptions/inventory/")
        .then((res) => setInventory(res.results || []))
        .catch(() => {});
    }
  };

  useEffect(() => {
    loadData();
  }, [category, user]);

  const addSubscription = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedTier) return;
    await apiFetch("/subscriptions/inventory/", {
      method: "POST",
      body: JSON.stringify({
        subscription_tier: selectedTier,
        intent,
        renewal_date: renewalDate || null,
      }),
    });
    setSelectedTier("");
    setRenewalDate("");
    loadData();
  };

  const removeSub = async (id: string) => {
    await apiFetch(`/subscriptions/inventory/${id}/`, { method: "DELETE" });
    loadData();
  };

  const allTiers = catalog.flatMap((s) =>
    s.tiers.map((t) => ({ id: t.id, label: `${s.name} — ${t.tier_name} (₹${t.price}/${t.billing_cycle_label})` }))
  );

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Tv className="h-6 w-6 text-brand-600" />
            Digital Subscription Catalogue & Inventory
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Exact tier pricing and features. Track what you already own so RechargeWise detects overlaps.
          </p>
        </div>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
        >
          <option value="">All Categories</option>
          <option value="entertainment">Entertainment & OTT</option>
          <option value="music">Music & Audio</option>
          <option value="ai">AI Tools</option>
          <option value="design">Design & Creativity</option>
          <option value="productivity">Productivity</option>
          <option value="cloud">Cloud Storage</option>
        </select>
      </div>

      {user && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
          <h2 className="font-semibold text-lg">Your Subscription Inventory</h2>
          <form onSubmit={addSubscription} className="grid sm:grid-cols-4 gap-3">
            <select
              required
              value={selectedTier}
              onChange={(e) => setSelectedTier(e.target.value)}
              className="sm:col-span-2 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            >
              <option value="">Select a subscription tier you already own...</option>
              {allTiers.map((t) => (
                <option key={t.id} value={t.id}>{t.label}</option>
              ))}
            </select>
            <select
              value={intent}
              onChange={(e) => setIntent(e.target.value as any)}
              className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            >
              <option value="continue">Keep separately</option>
              <option value="replace">Replace via bundle</option>
              <option value="cancel">Planning to cancel</option>
            </select>
            <div className="flex gap-2">
              <input
                type="date"
                value={renewalDate}
                onChange={(e) => setRenewalDate(e.target.value)}
                className="flex-1 px-2.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
              />
              <button className="px-3.5 py-2 rounded-xl bg-brand-600 text-white text-sm font-semibold inline-flex items-center gap-1">
                <Plus className="h-4 w-4" /> Add
              </button>
            </div>
          </form>

          {inventory.length > 0 && (
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3 pt-2">
              {inventory.map((us) => (
                <div key={us.id} className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 flex items-start justify-between gap-2 text-sm">
                  <div>
                    <p className="font-semibold">
                      {us.tier_details ? `${us.tier_details.subscription_name} (${us.tier_details.tier_name})` : us.custom_service_name}
                    </p>
                    <p className="text-xs text-slate-500 capitalize">Intent: {us.intent}</p>
                    {us.renewal_date && <p className="text-xs text-amber-600">Renews: {us.renewal_date}</p>}
                  </div>
                  <button onClick={() => removeSub(us.id)} className="text-slate-400 hover:text-red-500">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
        {catalog.map((sub) => (
          <div key={sub.id} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-3">
            <div className="flex justify-between items-start">
              <div>
                <span className="text-xs font-bold uppercase text-brand-600">{sub.category}</span>
                <h3 className="font-bold text-lg">{sub.name}</h3>
                <p className="text-xs text-slate-500">{sub.provider_name}</p>
              </div>
              {sub.official_purchase_url && (
                <a href={sub.official_purchase_url} target="_blank" rel="noreferrer" className="text-xs text-brand-600 hover:underline">
                  Official Site
                </a>
              )}
            </div>
            <div className="space-y-2">
              {sub.tiers.map((t) => (
                <div key={t.id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-xs space-y-1">
                  <div className="flex justify-between font-semibold">
                    <span>{t.tier_name}</span>
                    <span>₹{t.price} / {t.billing_cycle_label}</span>
                  </div>
                  <p className="text-slate-500">{t.features.join(" • ")}</p>
                  {t.limitations && <p className="text-amber-700 dark:text-amber-400">{t.limitations}</p>}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
