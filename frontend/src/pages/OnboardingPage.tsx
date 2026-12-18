import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Check, ChevronLeft, ChevronRight, Sparkles } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../lib/api";
import { Operator, TelecomCircle } from "../types";

const SUB_OPTIONS = {
  ott: [
    { slug: "netflix", label: "Netflix" },
    { slug: "prime-video", label: "Amazon Prime Video" },
    { slug: "jiohotstar", label: "JioHotstar" },
    { slug: "sonyliv", label: "Sony LIV" },
    { slug: "zee5", label: "ZEE5" },
  ],
  music: [
    { slug: "spotify", label: "Spotify" },
    { slug: "youtube-music", label: "YouTube Music" },
    { slug: "apple-music", label: "Apple Music" },
  ],
  ai: [
    { slug: "chatgpt", label: "ChatGPT" },
    { slug: "google-gemini", label: "Google Gemini" },
  ],
  design: [
    { slug: "canva", label: "Canva" },
    { slug: "adobe-cc", label: "Adobe Creative Cloud" },
  ],
  productivity: [{ slug: "microsoft-365", label: "Microsoft 365" }],
  cloud: [
    { slug: "google-one", label: "Google One" },
    { slug: "icloud-plus", label: "iCloud+" },
  ],
};

export function OnboardingPage() {
  const { user, refreshUser } = useAuth();
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [operators, setOperators] = useState<Operator[]>([]);
  const [circles, setCircles] = useState<TelecomCircle[]>([]);
  const [saving, setSaving] = useState(false);

  const [displayName, setDisplayName] = useState(user?.profile?.display_name || "");
  const [occupation, setOccupation] = useState(user?.profile?.occupation || "professional");
  const [circleId, setCircleId] = useState<string>(
    user?.profile?.telecom_circle ? String(user.profile.telecom_circle) : ""
  );
  const [operatorId, setOperatorId] = useState<string>(
    user?.preferences?.current_operator ? String(user.preferences.current_operator) : ""
  );
  const [allowSwitch, setAllowSwitch] = useState(user?.preferences?.allow_operator_switch ?? true);
  const [connectionType, setConnectionType] = useState<"prepaid" | "postpaid">(
    user?.preferences?.connection_type || "prepaid"
  );
  const [monthlyDataGb, setMonthlyDataGb] = useState(
    Number(user?.preferences?.monthly_data_gb || 45)
  );
  const [validityDays, setValidityDays] = useState(
    Number(user?.preferences?.preferred_validity_days || 28)
  );
  const [requires5g, setRequires5g] = useState(user?.preferences?.requires_5g ?? false);

  const [ott, setOtt] = useState<string[]>(user?.preferences?.preferred_ott_services || []);
  const [music, setMusic] = useState<string[]>(user?.preferences?.preferred_music_services || []);
  const [ai, setAi] = useState<string[]>(user?.preferences?.preferred_ai_services || []);
  const [design, setDesign] = useState<string[]>(user?.preferences?.preferred_design_services || []);
  const [productivity, setProductivity] = useState<string[]>(
    user?.preferences?.preferred_productivity_services || []
  );
  const [cloud, setCloud] = useState<string[]>(user?.preferences?.preferred_cloud_services || []);

  const [telecomBudget, setTelecomBudget] = useState(
    Number(user?.preferences?.monthly_telecom_budget || 350)
  );
  const [subBudget, setSubBudget] = useState(
    Number(user?.preferences?.monthly_subscription_budget || 300)
  );
  const [maxRecharge, setMaxRecharge] = useState(
    Number(user?.preferences?.max_recharge_amount || 1200)
  );

  useEffect(() => {
    apiFetch<Operator[]>("/telecom/operators/").then(setOperators).catch(() => {});
    apiFetch<TelecomCircle[]>("/telecom/circles/").then(setCircles).catch(() => {});
  }, []);

  const toggleItem = (list: string[], setList: (v: string[]) => void, slug: string) => {
    setList(list.includes(slug) ? list.filter((x) => x !== slug) : [...list, slug]);
  };

  const handleFinish = async () => {
    setSaving(true);
    const payload = {
      profile: {
        display_name: displayName,
        occupation,
        telecom_circle: circleId ? Number(circleId) : null,
      },
      preferences: {
        current_operator: operatorId ? Number(operatorId) : null,
        allow_operator_switch: allowSwitch,
        connection_type: connectionType,
        monthly_data_gb: monthlyDataGb,
        preferred_validity_days: validityDays,
        requires_5g: requires5g,
        preferred_ott_services: ott,
        preferred_music_services: music,
        preferred_ai_services: ai,
        preferred_design_services: design,
        preferred_productivity_services: productivity,
        preferred_cloud_services: cloud,
        monthly_telecom_budget: telecomBudget,
        monthly_subscription_budget: subBudget,
        combined_monthly_budget: telecomBudget + subBudget,
        max_recharge_amount: maxRecharge,
      },
    };

    try {
      if (user) {
        await apiFetch("/auth/onboarding/", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        await refreshUser();
        navigate("/recommendations");
      } else {
        localStorage.setItem("rw_guest_prefs", JSON.stringify(payload.preferences));
        navigate("/recommendations");
      }
    } finally {
      setSaving(false);
    }
  };

  const steps = ["About You", "Telecom Needs", "Subscriptions", "Budget"];

  return (
    <div className="max-w-3xl mx-auto px-4 py-10 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Personalise Your RechargeWise Profile</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            {user ? "Saved to your account" : "Guest mode — explore freely, or sign in later to save"}
          </p>
        </div>
        <span className="text-xs font-semibold px-3 py-1 rounded-full bg-brand-50 text-brand-700 dark:bg-brand-900/40 dark:text-blue-300">
          Step {step + 1} of {steps.length}
        </span>
      </div>

      <div className="grid grid-cols-4 gap-2">
        {steps.map((s, idx) => (
          <button
            key={s}
            onClick={() => setStep(idx)}
            className={`py-2 px-3 rounded-lg text-xs font-semibold border transition-colors ${
              idx === step
                ? "bg-brand-600 text-white border-brand-600"
                : idx < step
                ? "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-900"
                : "bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 text-slate-500"
            }`}
          >
            {s}
          </button>
        ))}
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-5">
        {step === 0 && (
          <div className="space-y-4">
            <h2 className="text-lg font-semibold">Basic Information (Optional)</h2>
            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1">Display Name</label>
                <input
                  type="text"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="e.g. Aarav"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">User Profile</label>
                <select
                  value={occupation}
                  onChange={(e) => setOccupation(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
                >
                  <option value="student">Student</option>
                  <option value="professional">Working Professional</option>
                  <option value="entertainment">Entertainment Enthusiast</option>
                  <option value="creator">Creator / Freelancer</option>
                  <option value="basic">Basic / Minimal User</option>
                  <option value="family">Family / Household</option>
                </select>
              </div>
              <div className="sm:col-span-2">
                <label className="block text-sm font-medium mb-1">Telecom Circle</label>
                <select
                  value={circleId}
                  onChange={(e) => setCircleId(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
                >
                  <option value="">All India / Skip</option>
                  {circles.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} ({c.code})
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </div>
        )}

        {step === 1 && (
          <div className="space-y-4">
            <h2 className="text-lg font-semibold">Telecom Requirements</h2>
            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1">Current Operator</label>
                <select
                  value={operatorId}
                  onChange={(e) => setOperatorId(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
                >
                  <option value="">Any Operator</option>
                  {operators.map((op) => (
                    <option key={op.id} value={op.id}>
                      {op.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Connection Type</label>
                <select
                  value={connectionType}
                  onChange={(e) => setConnectionType(e.target.value as "prepaid" | "postpaid")}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
                >
                  <option value="prepaid">Prepaid</option>
                  <option value="postpaid">Postpaid</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">
                  Monthly Data Need: <span className="text-brand-600 font-bold">{monthlyDataGb} GB</span>
                </label>
                <input
                  type="range"
                  min={2}
                  max={150}
                  value={monthlyDataGb}
                  onChange={(e) => setMonthlyDataGb(Number(e.target.value))}
                  className="w-full"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Preferred Validity</label>
                <select
                  value={validityDays}
                  onChange={(e) => setValidityDays(Number(e.target.value))}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
                >
                  <option value={28}>28 Days (Monthly)</option>
                  <option value={56}>56 Days (2 Months)</option>
                  <option value={84}>84 Days (Quarterly)</option>
                  <option value={365}>365 Days (Annual)</option>
                </select>
              </div>
            </div>
            <div className="flex flex-wrap gap-6 pt-2">
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={allowSwitch}
                  onChange={(e) => setAllowSwitch(e.target.checked)}
                />
                Open to switching operators (MNP)
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={requires5g}
                  onChange={(e) => setRequires5g(e.target.checked)}
                />
                Require 5G support
              </label>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-4">
            <h2 className="text-lg font-semibold">Digital Subscriptions You Actually Want</h2>
            <p className="text-xs text-slate-500">
              Only selected services count toward a plan's usable value.
            </p>
            {[
              { title: "OTT & Video", items: SUB_OPTIONS.ott, val: ott, set: setOtt },
              { title: "Music", items: SUB_OPTIONS.music, val: music, set: setMusic },
              { title: "AI Tools", items: SUB_OPTIONS.ai, val: ai, set: setAi },
              { title: "Design & Creative", items: SUB_OPTIONS.design, val: design, set: setDesign },
              { title: "Productivity", items: SUB_OPTIONS.productivity, val: productivity, set: setProductivity },
              { title: "Cloud Storage", items: SUB_OPTIONS.cloud, val: cloud, set: setCloud },
            ].map((grp) => (
              <div key={grp.title} className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{grp.title}</p>
                <div className="flex flex-wrap gap-2">
                  {grp.items.map((item) => {
                    const active = grp.val.includes(item.slug);
                    return (
                      <button
                        key={item.slug}
                        type="button"
                        onClick={() => toggleItem(grp.val, grp.set, item.slug)}
                        className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-sm border transition-colors ${
                          active
                            ? "bg-brand-600 text-white border-brand-600"
                            : "bg-slate-50 dark:bg-slate-950 border-slate-200 dark:border-slate-800"
                        }`}
                      >
                        {active && <Check className="h-3.5 w-3.5" />}
                        {item.label}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        )}

        {step === 3 && (
          <div className="space-y-4">
            <h2 className="text-lg font-semibold">Monthly Budget & Recharge Cap</h2>
            <div className="grid sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1">Telecom Budget (₹/mo)</label>
                <input
                  type="number"
                  value={telecomBudget}
                  onChange={(e) => setTelecomBudget(Number(e.target.value))}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Subscriptions Budget (₹/mo)</label>
                <input
                  type="number"
                  value={subBudget}
                  onChange={(e) => setSubBudget(Number(e.target.value))}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Max Single Recharge (₹)</label>
                <input
                  type="number"
                  value={maxRecharge}
                  onChange={(e) => setMaxRecharge(Number(e.target.value))}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
                />
              </div>
            </div>
            <p className="text-sm text-slate-600 dark:text-slate-400">
              Combined monthly target: <span className="font-bold">₹{telecomBudget + subBudget}/month</span>
            </p>
          </div>
        )}

        <div className="flex items-center justify-between pt-4 border-t border-slate-200 dark:border-slate-800">
          <button
            type="button"
            disabled={step === 0}
            onClick={() => setStep(step - 1)}
            className="inline-flex items-center gap-1 px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-sm font-medium disabled:opacity-40"
          >
            <ChevronLeft className="h-4 w-4" /> Back
          </button>

          {step < steps.length - 1 ? (
            <button
              type="button"
              onClick={() => setStep(step + 1)}
              className="inline-flex items-center gap-1 px-5 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold"
            >
              Next <ChevronRight className="h-4 w-4" />
            </button>
          ) : (
            <button
              type="button"
              disabled={saving}
              onClick={handleFinish}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold"
            >
              <Sparkles className="h-4 w-4" />
              {saving ? "Generating..." : "Get My Best Plans"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
