import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { AlertTriangle, ExternalLink, Flag, ShieldCheck } from "lucide-react";
import { apiFetch } from "../lib/api";
import { TelecomPlan } from "../types";

export function PlanDetailPage() {
  const { id } = useParams();
  const [plan, setPlan] = useState<TelecomPlan | null>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [reportOpen, setReportOpen] = useState(false);
  const [reportDesc, setReportDesc] = useState("");
  const [reportSent, setReportSent] = useState(false);

  useEffect(() => {
    if (!id) return;
    apiFetch<TelecomPlan>(`/telecom/plans/${id}/`).then(setPlan).catch(() => {});
    apiFetch<any[]>(`/telecom/plans/${id}/history/`).then(setHistory).catch(() => {});
  }, [id]);

  const submitReport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!plan) return;
    await apiFetch("/notifications/feedback/", {
      method: "POST",
      body: JSON.stringify({
        feedback_type: "incorrect_plan",
        plan: plan.id,
        operator: plan.operator,
        subject: `Plan inaccuracy report: ${plan.name}`,
        description: reportDesc,
      }),
    });
    setReportSent(true);
    setReportDesc("");
  };

  if (!plan) {
    return <div className="max-w-4xl mx-auto px-4 py-12 text-center">Loading plan details...</div>;
  }

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-brand-600 dark:text-blue-400">
              {plan.operator_detail?.name} • {plan.plan_code}
            </span>
            <h1 className="text-2xl font-bold mt-1">{plan.name}</h1>
            <p className="text-xs text-slate-500 mt-1 flex items-center gap-1.5">
              <ShieldCheck className="h-4 w-4 text-emerald-600" />
              Last verified: {plan.last_verified_at ? new Date(plan.last_verified_at).toLocaleString() : "Pending"} • Source: {plan.source_type}
            </p>
          </div>
          <div className="text-left sm:text-right">
            <p className="text-3xl font-extrabold">₹{plan.price}</p>
            <p className="text-xs text-slate-500">₹{plan.monthly_equivalent_price}/month equivalent</p>
          </div>
        </div>

        {plan.is_demonstration_data && (
          <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-900 text-xs text-amber-800 dark:text-amber-200 flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            Clearly labelled demonstration record. Always confirm final tariff on the official operator site.
          </div>
        )}

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 bg-slate-50 dark:bg-slate-950 p-4 rounded-xl text-sm">
          <div><p className="text-xs text-slate-500">Validity</p><p className="font-bold">{plan.validity_days} Days</p></div>
          <div><p className="text-xs text-slate-500">Data</p><p className="font-bold">{plan.daily_data_gb ? `${plan.daily_data_gb} GB/day` : `${plan.total_data_gb} GB total`}</p></div>
          <div><p className="text-xs text-slate-500">Calling</p><p className="font-bold">{plan.calling_details}</p></div>
          <div><p className="text-xs text-slate-500">5G / SMS</p><p className="font-bold">{plan.supports_5g ? "5G Ready" : "4G"} • {plan.sms_details}</p></div>
        </div>

        {plan.bundled_subscriptions?.length > 0 && (
          <div className="space-y-2">
            <h2 className="font-semibold">Bundled Digital Subscriptions</h2>
            <div className="grid sm:grid-cols-2 gap-3">
              {plan.bundled_subscriptions.map((bs) => (
                <div key={bs.id} className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 text-sm space-y-1">
                  <div className="flex justify-between font-semibold">
                    <span>{bs.tier.subscription_name} — {bs.tier.tier_name}</span>
                    <span className="text-emerald-600">{bs.duration_days}d</span>
                  </div>
                  <p className="text-xs text-slate-500">Standalone: ₹{bs.tier.price}/{bs.tier.billing_cycle_label}</p>
                  {bs.redemption_instructions && (
                    <p className="text-xs text-slate-600 dark:text-slate-400">Redemption: {bs.redemption_instructions}</p>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="flex flex-wrap gap-3 pt-2">
          {plan.purchase_url && (
            <a
              href={plan.purchase_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold"
            >
              Visit Official Operator Page <ExternalLink className="h-4 w-4" />
            </a>
          )}
          <button
            onClick={() => setReportOpen(!reportOpen)}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 text-sm font-medium"
          >
            <Flag className="h-4 w-4" /> Report Inaccuracy
          </button>
        </div>

        {reportOpen && (
          <form onSubmit={submitReport} className="p-4 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 space-y-3">
            <textarea
              required
              value={reportDesc}
              onChange={(e) => setReportDesc(e.target.value)}
              placeholder="Describe what changed or is inaccurate..."
              className="w-full p-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
              rows={3}
            />
            <button className="px-4 py-2 rounded-xl bg-brand-600 text-white text-sm font-semibold">
              Submit Report for Admin Review
            </button>
            {reportSent && <p className="text-xs text-emerald-600">Thank you! Report sent to administrators.</p>}
          </form>
        )}
      </div>

      {history.length > 0 && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-3">
          <h2 className="font-semibold">Verification & Change History</h2>
          <div className="space-y-2 text-xs">
            {history.map((h) => (
              <div key={h.id} className="flex justify-between py-2 border-b border-slate-100 dark:border-slate-800">
                <span>v{h.version}: {h.change_summary}</span>
                <span className="text-slate-500">{new Date(h.created_at).toLocaleDateString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
