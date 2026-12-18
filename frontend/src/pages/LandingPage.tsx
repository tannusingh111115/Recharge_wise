import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  CheckCircle2,
  Cpu,
  Layers,
  Shield,
  Sliders,
  Sparkles,
  Tv,
  Zap,
} from "lucide-react";
import { apiFetch } from "../lib/api";
import { TelecomPlan } from "../types";

export function LandingPage() {
  const [previewPlans, setPreviewPlans] = useState<TelecomPlan[]>([]);

  useEffect(() => {
    apiFetch<{ results: TelecomPlan[] }>("/telecom/plans/?page_size=4")
      .then((res) => setPreviewPlans((res.results || []).slice(0, 3)))
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-20 pb-12">
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-16 lg:py-24 grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-brand-50 text-brand-700 dark:bg-brand-900/40 dark:text-blue-300 border border-blue-200 dark:border-blue-800">
              <Shield className="h-3.5 w-3.5" />
              Independent & Transparent • Built for India
            </div>
            <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-slate-900 dark:text-white leading-tight">
              Your needs. Your budget.{" "}
              <span className="text-brand-600 dark:text-blue-400">Your best recharge.</span>
            </h1>
            <p className="text-lg text-slate-600 dark:text-slate-300 max-w-2xl leading-relaxed">
              Stop overpaying for bundled OTT apps you never watch or losing track of overlapping subscriptions. RechargeWise analyses Indian telecom plans and digital services together to find the highest real value for your budget.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                to="/onboarding"
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold shadow-sm transition-colors"
              >
                Get My Best Plan
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/plans"
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 font-semibold transition-colors"
              >
                Explore All Plans
              </Link>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              No commission bias • Guest exploration available • Zero bank/OTP/UPI data collected
            </p>
          </div>

          <div className="lg:col-span-5 bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold">Sample Personalised Match</span>
              <span className="text-xs px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300 font-medium">
                Live Engine Preview
              </span>
            </div>
            {previewPlans.length > 0 ? (
              <div className="space-y-3">
                {previewPlans.map((p) => (
                  <Link
                    key={p.id}
                    to={`/plans/${p.id}`}
                    className="block p-3.5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-brand-500 transition-colors"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-sm">{p.operator_detail?.short_name} — {p.name}</span>
                      <span className="font-bold text-brand-600 dark:text-blue-400">₹{p.price}</span>
                    </div>
                    <div className="mt-1 text-xs text-slate-500 dark:text-slate-400 flex flex-wrap gap-3">
                      <span>{p.validity_days} days</span>
                      <span>{p.daily_data_gb ? `${p.daily_data_gb} GB/day` : `${p.total_data_gb} GB total`}</span>
                      {p.ott_summary && <span className="text-emerald-600 dark:text-emerald-400">{p.ott_summary}</span>}
                    </div>
                  </Link>
                ))}
              </div>
            ) : (
              <div className="text-sm text-slate-500 py-6 text-center">
                Connect backend API to preview live plans.
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Supported Operators & Subscription Categories */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 space-y-10">
        <div className="text-center max-w-2xl mx-auto space-y-2">
          <h2 className="text-2xl sm:text-3xl font-bold">How RechargeWise Works</h2>
          <p className="text-slate-600 dark:text-slate-400">
            We compare telecom plans across Jio, Airtel, Vi, and BSNL against standalone digital subscriptions.
          </p>
        </div>

        <div className="grid md:grid-cols-3 gap-6">
          {[
            {
              icon: Sliders,
              title: "1. Share Your Real Usage",
              desc: "Tell us your budget, data needs, telecom circle, and which OTT, AI, music, or cloud apps you actually use.",
            },
            {
              icon: Layers,
              title: "2. Overlap & Tier Detection",
              desc: "Already paying for Netflix Standard? We won't inflate a plan's score with a redundant Netflix Mobile bundle.",
            },
            {
              icon: Sparkles,
              title: "3. Transparent Explanations",
              desc: "See the exact score breakdown, usable benefit value, and whether a bundle beats buying separately.",
            },
          ].map((card) => {
            const Icon = card.icon;
            return (
              <div
                key={card.title}
                className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3"
              >
                <div className="h-10 w-10 rounded-xl bg-brand-50 dark:bg-brand-900/40 text-brand-600 dark:text-blue-400 flex items-center justify-center">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="font-semibold text-lg">{card.title}</h3>
                <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">{card.desc}</p>
              </div>
            );
          })}
        </div>

        <div className="grid sm:grid-cols-2 gap-6">
          <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
            <h3 className="font-semibold flex items-center gap-2">
              <Zap className="h-4 w-4 text-brand-600" /> Supported Indian Telecom Operators
            </h3>
            <div className="flex flex-wrap gap-2">
              {["Reliance Jio", "Bharti Airtel", "Vodafone Idea (Vi)", "BSNL"].map((op) => (
                <span key={op} className="px-3 py-1.5 rounded-lg text-sm font-medium bg-slate-100 dark:bg-slate-800">
                  {op}
                </span>
              ))}
            </div>
          </div>
          <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
            <h3 className="font-semibold flex items-center gap-2">
              <Tv className="h-4 w-4 text-brand-600" /> Digital Subscription Categories
            </h3>
            <div className="flex flex-wrap gap-2">
              {["OTT & Video", "Music", "AI Tools", "Design & Creative", "Productivity", "Cloud Storage"].map((cat) => (
                <span key={cat} className="px-3 py-1.5 rounded-lg text-sm font-medium bg-slate-100 dark:bg-slate-800">
                  {cat}
                </span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Trust & FAQ */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 grid md:grid-cols-2 gap-8">
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
          <h3 className="text-xl font-bold flex items-center gap-2">
            <Cpu className="h-5 w-5 text-brand-600" /> Trust & Transparency
          </h3>
          <ul className="space-y-2 text-sm text-slate-600 dark:text-slate-300">
            <li className="flex items-start gap-2">
              <CheckCircle2 className="h-4 w-4 text-emerald-600 mt-0.5 shrink-0" />
              <span>Recommendations are never secretly boosted by commissions or ads.</span>
            </li>
            <li className="flex items-start gap-2">
              <CheckCircle2 className="h-4 w-4 text-emerald-600 mt-0.5 shrink-0" />
              <span>We distinguish advertised bundle value from actual usable value for your profile.</span>
            </li>
            <li className="flex items-start gap-2">
              <CheckCircle2 className="h-4 w-4 text-emerald-600 mt-0.5 shrink-0" />
              <span>Demonstration records are clearly labelled with verification timestamps.</span>
            </li>
          </ul>
        </div>
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
          <h3 className="text-xl font-bold">Frequently Asked Questions</h3>
          <div className="space-y-3 text-sm">
            <div>
              <p className="font-semibold">Do I need an account to explore plans?</p>
              <p className="text-slate-600 dark:text-slate-400">No. You can explore plans, compare up to 4 plans, and test recommendations as a guest. Create an account to save plans, track renewals, and receive alerts.</p>
            </div>
            <div>
              <p className="font-semibold">Does RechargeWise process payments?</p>
              <p className="text-slate-600 dark:text-slate-400">No. RechargeWise links you directly to official operator and subscription purchase pages.</p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
