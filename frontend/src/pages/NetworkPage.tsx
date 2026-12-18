import React, { useEffect, useState } from "react";
import { MapPin, Signal } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../lib/api";
import { Operator, TelecomCircle } from "../types";

export function NetworkPage() {
  const { user } = useAuth();
  const [circles, setCircles] = useState<TelecomCircle[]>([]);
  const [operators, setOperators] = useState<Operator[]>([]);
  const [selectedCircle, setSelectedCircle] = useState("");
  const [summary, setSummary] = useState<any[]>([]);
  const [disclaimer, setDisclaimer] = useState("");
  const [locationNote, setLocationNote] = useState("");

  // Submit form
  const [opId, setOpId] = useState("");
  const [rating, setRating] = useState(4);
  const [comment, setComment] = useState("");
  const [submitted, setSubmitted] = useState(false);

  const loadSummary = (circleId: string) => {
    const q = circleId ? `?circle=${circleId}` : "";
    apiFetch<{ summary: any[]; disclaimer: string }>(`/telecom/network-summary/${q}`)
      .then((res) => {
        setSummary(res.summary || []);
        setDisclaimer(res.disclaimer || "");
      })
      .catch(() => {});
  };

  useEffect(() => {
    apiFetch<TelecomCircle[]>("/telecom/circles/").then(setCircles).catch(() => {});
    apiFetch<Operator[]>("/telecom/operators/").then(setOperators).catch(() => {});
    loadSummary("");
  }, []);

  const requestLocation = () => {
    if (!navigator.geolocation) {
      setLocationNote("Geolocation is not supported by your browser. Please choose a circle manually.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocationNote(
          `Approximate coordinates detected (${pos.coords.latitude.toFixed(2)}, ${pos.coords.longitude.toFixed(2)}). Please confirm your telecom circle below.`
        );
      },
      () => {
        setLocationNote("Location permission denied — you can select any circle manually without affecting core features.");
      }
    );
  };

  const submitReport = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/telecom/network-reports/", {
      method: "POST",
      body: JSON.stringify({
        operator: Number(opId),
        telecom_circle: Number(selectedCircle || circles[0]?.id),
        rating_overall: rating,
        comment,
      }),
    });
    setSubmitted(true);
    setComment("");
    loadSummary(selectedCircle);
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Signal className="h-6 w-6 text-brand-600" />
            Location & Network Suitability
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Compare operator coverage and user-reported experiences by telecom circle.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={requestLocation}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-sm font-medium"
          >
            <MapPin className="h-4 w-4" /> Use Approximate Location
          </button>
          <select
            value={selectedCircle}
            onChange={(e) => {
              setSelectedCircle(e.target.value);
              loadSummary(e.target.value);
            }}
            className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
          >
            <option value="">All Circles</option>
            {circles.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
        </div>
      </div>

      {locationNote && (
        <div className="p-3 rounded-xl bg-slate-100 dark:bg-slate-900 text-xs">{locationNote}</div>
      )}

      {disclaimer && (
        <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-900 text-xs text-amber-800 dark:text-amber-200">
          {disclaimer}
        </div>
      )}

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {summary.map((s, idx) => (
          <div key={idx} className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-2">
            <div className="flex justify-between items-center">
              <span className="font-bold">{s.operator__name}</span>
              <span className="text-lg font-extrabold text-brand-600">{Number(s.avg_overall).toFixed(1)}/5</span>
            </div>
            <p className="text-xs px-2 py-0.5 inline-block rounded bg-slate-100 dark:bg-slate-800 capitalize">
              {String(s.source_type).replace(/_/g, " ")}
            </p>
            <p className="text-xs text-slate-500">{s.report_count} report(s)</p>
          </div>
        ))}
      </div>

      {user && (
        <form onSubmit={submitReport} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
          <h2 className="font-semibold">Share Your Network Experience</h2>
          <div className="grid sm:grid-cols-3 gap-3">
            <select required value={opId} onChange={(e) => setOpId(e.target.value)} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm">
              <option value="">Select Operator</option>
              {operators.map((op) => <option key={op.id} value={op.id}>{op.name}</option>)}
            </select>
            <select value={rating} onChange={(e) => setRating(Number(e.target.value))} className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm">
              {[5, 4, 3, 2, 1].map((r) => <option key={r} value={r}>{r} / 5 Rating</option>)}
            </select>
            <input
              type="text"
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="City / indoor signal notes..."
              className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>
          <button className="px-4 py-2 rounded-xl bg-brand-600 text-white text-sm font-semibold">Submit Experience</button>
          {submitted && <p className="text-xs text-emerald-600">Experience recorded!</p>}
        </form>
      )}
    </div>
  );
}
