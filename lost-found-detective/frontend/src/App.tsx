import React, { useEffect, useState } from "react";
import {
  Bell,
  Camera,
  CheckCircle2,
  Cpu,
  Fingerprint,
  HelpCircle,
  KeyRound,
  MapPin,
  PackageCheck,
  Play,
  Plus,
  PlusCircle,
  RotateCcw,
  Search,
  ShieldCheck,
  Sparkles,
  Trash2,
  Upload,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DetectiveMap } from "./components/DetectiveMap";
import type { AgentLog, LostFoundItem, MatchRecord, NotificationRecord } from "./types";

type TabKey = "hub" | "report" | "matches" | "map" | "agents";

const LOCATION_PRESETS = [
  { name: "Central Library Reading Hall", lat: 12.8235, lng: 77.5109 },
  { name: "Main Auditorium Entrance", lat: 12.8213, lng: 77.5087 },
  { name: "Sports Complex Locker Area", lat: 12.8260, lng: 77.5130 },
  { name: "Student Cafeteria Courtyard", lat: 12.8246, lng: 77.5119 },
  { name: "Academic Block C Parking", lat: 12.8221, lng: 77.5143 },
];

function localDatetimeValue(): string {
  const now = new Date();
  const off = now.getTimezoneOffset() * 60000;
  return new Date(now.getTime() - off).toISOString().slice(0, 16);
}

function statusChip(status: string) {
  const map: Record<string, string> = {
    open: "bg-slate-800 text-slate-300 border-slate-700",
    match_found: "bg-amber-500/15 text-amber-300 border-amber-500/35",
    suggested: "bg-amber-500/15 text-amber-300 border-amber-500/35",
    verifying: "bg-cyan-500/15 text-cyan-300 border-cyan-500/35",
    verified: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
    recovered: "bg-emerald-600/20 text-emerald-200 border-emerald-500/50",
    rejected: "bg-rose-500/15 text-rose-300 border-rose-500/35",
    completed: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
    waiting_user: "bg-amber-500/15 text-amber-300 border-amber-500/35",
  };
  const cls = map[status] || "bg-slate-800 text-slate-300 border-slate-700";
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-[10px] font-semibold uppercase ${cls}`}>
      {status.replace(/_/g, " ")}
    </span>
  );
}

const initialForm = () => ({
  item_type: "lost" as "lost" | "found",
  title: "",
  category: "bags",
  brand: "",
  color: "",
  description: "",
  location_preset: LOCATION_PRESETS[0].name,
  custom_location: "",
  latitude: LOCATION_PRESETS[0].lat,
  longitude: LOCATION_PRESETS[0].lng,
  event_timestamp: localDatetimeValue(),
  image_data_url: "",
  clues: [{ q: "", a: "" }],
  reporter_name: "",
  reporter_email: "",
});

export function App() {
  const [tab, setTab] = useState<TabKey>("hub");
  const [roleView, setRoleView] = useState<"detective" | "owner" | "finder">("detective");
  const [data, setData] = useState<{
    metrics: Record<string, number>;
    category_breakdown: Array<{ category: string; count: number }>;
    items: LostFoundItem[];
    matches: MatchRecord[];
    agent_logs: AgentLog[];
    notifications: NotificationRecord[];
  } | null>(null);
  const [typeFilter, setTypeFilter] = useState("all");
  const [catFilter, setCatFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [notifOpen, setNotifOpen] = useState(false);

  const [demoRunning, setDemoRunning] = useState(false);
  const [bannerMsg, setBannerMsg] = useState("");
  const [errorMsg, setErrorMsg] = useState("");

  const [activeMatch, setActiveMatch] = useState<MatchRecord | null>(null);
  const [answers, setAnswers] = useState<string[]>([]);
  const [verifying, setVerifying] = useState(false);
  const [pickupInput, setPickupInput] = useState("");

  const [form, setForm] = useState(initialForm);
  const [submitting, setSubmitting] = useState(false);

  const loadDashboard = async (overrideActiveId?: number) => {
    try {
      const qs = new URLSearchParams();
      if (typeFilter !== "all") qs.set("item_type", typeFilter);
      if (catFilter !== "all") qs.set("category", catFilter);
      if (search.trim()) qs.set("search", search.trim());
      const res = await fetch(`/api/dashboard?${qs.toString()}`);
      if (!res.ok) throw new Error(`Failed to load dashboard (${res.status})`);
      const json = await res.json();
      setData(json);
      const targetId = overrideActiveId ?? activeMatch?.id;
      if (targetId) {
        const updated = (json.matches || []).find((m: MatchRecord) => m.id === targetId);
        if (updated) {
          setActiveMatch(updated);
          if (updated.pickup_code) setPickupInput(updated.pickup_code);
        }
      }
    } catch (err: any) {
      setErrorMsg(err.message || "Error loading dashboard");
    }
  };

  useEffect(() => {
    const t = setTimeout(() => {
      loadDashboard();
    }, 150);
    return () => clearTimeout(t);
  }, [typeFilter, catFilter, search]);

  const handleImageUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === "string") {
        setForm((prev) => ({ ...prev, image_data_url: reader.result as string }));
      }
    };
    reader.readAsDataURL(file);
  };

  const handleReportSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setErrorMsg("");
    setBannerMsg("");
    try {
      const locName =
        form.location_preset === "__custom__"
          ? form.custom_location.trim() || "Campus Gate"
          : form.location_preset;
      const isoTs = form.event_timestamp.endsWith("Z")
        ? form.event_timestamp
        : new Date(form.event_timestamp).toISOString();

      const validClues = form.clues.filter((c) => c.a.trim());
      const res = await fetch("/api/items", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          item_type: form.item_type,
          title: form.title,
          category: form.category,
          brand: form.brand,
          color: form.color,
          description: form.description,
          location_name: locName,
          latitude: form.latitude,
          longitude: form.longitude,
          event_timestamp: isoTs,
          image_data_url: form.image_data_url || null,
          secret_clues: form.item_type === "found"
            ? validClues.map((c) => ({
                q: c.q.trim() || `Describe a private detail on this ${form.category}.`,
                a: c.a.trim(),
              }))
            : [],
          secret_clue_answer: form.item_type === "lost" ? (validClues[0]?.a || "") : "",
          reporter_name: form.reporter_name,
          reporter_email: form.reporter_email,
        }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || "Failed to submit item");
      const matched = json.workflow?.matches_created || [];
      setBannerMsg(
        matched.length > 0
          ? `Report ${json.item.item_code} saved! AI Detective found ${matched.length} match(es) — ${matched[0].match_code} (${matched[0].overall_score}%).`
          : `Report ${json.item.item_code} indexed by Vision Analyst. No false matches created; ready to match when counterpart is reported.`
      );
      setForm(initialForm());
      setTypeFilter("all");
      setCatFilter("all");
      setSearch("");
      await loadDashboard(matched[0]?.match_id);
      setTab(matched.length > 0 ? "matches" : "hub");
    } catch (err: any) {
      setErrorMsg(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const runDemoDetective = async () => {
    setDemoRunning(true);
    setErrorMsg("");
    setBannerMsg("");
    try {
      const res = await fetch("/api/demo/run-detective", { method: "POST" });
      const json = await res.json();
      const matched = json.matches_created || [];
      setBannerMsg(
        matched.length > 0
          ? `Autonomous Detective Swarm (${json.workflow_run_id}) matched Found Wallet with Lost Wallet ${matched[0].match_code} (${matched[0].overall_score}% confidence)!`
          : `Detective workflow ${json.workflow_run_id} completed.`
      );
      await loadDashboard(matched[0]?.match_id);
      setTab("matches");
    } catch (err: any) {
      setErrorMsg(err.message);
    } finally {
      setDemoRunning(false);
    }
  };

  const handleResetDemo = async () => {
    await fetch("/api/demo/reset", { method: "POST" });
    setActiveMatch(null);
    setPickupInput("");
    setBannerMsg("Demo dataset reset to clean initial state.");
    await loadDashboard();
  };

  const openVerification = (m: MatchRecord) => {
    setActiveMatch(m);
    const qs = m.questions || [];
    setAnswers(qs.map((_, idx) => (m.answers && m.answers[idx]) || ""));
    setPickupInput(m.pickup_code || "");
  };

  const fillJudgeDemoAnswers = async () => {
    if (!activeMatch) return;
    const res = await fetch(`/api/matches/${activeMatch.id}/demo-hint`);
    if (!res.ok) return;
    const json = await res.json();
    if (Array.isArray(json.answers) && json.answers.length > 0) {
      setAnswers(json.answers);
    }
  };

  const submitVerification = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeMatch) return;
    setVerifying(true);
    setErrorMsg("");
    try {
      const res = await fetch(`/api/matches/${activeMatch.id}/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || "Verification error");
      if (json.recovery_handoff?.pickup_code) {
        setPickupInput(json.recovery_handoff.pickup_code);
      }
      setBannerMsg(
        json.verdict === "verified"
          ? `Ownership VERIFIED (${json.verification_score}%)! Recovery Pass ${json.recovery_handoff?.pickup_code} issued.`
          : `Verification REJECTED (${json.verification_score}%). Hidden clues remain protected — try authentic details or use Judge Demo Hint.`
      );
      await loadDashboard(activeMatch.id);
    } catch (err: any) {
      setErrorMsg(err.message);
    } finally {
      setVerifying(false);
    }
  };

  const confirmRecovery = async () => {
    if (!activeMatch) return;
    setErrorMsg("");
    const res = await fetch(`/api/matches/${activeMatch.id}/recover`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pickup_code: pickupInput }),
    });
    const json = await res.json();
    if (!res.ok) {
      setErrorMsg(json.detail || "Invalid pickup code");
      return;
    }
    setBannerMsg(`Item Recovery Confirmed! Pass ${json.pickup_code} completed and case closed.`);
    await loadDashboard(activeMatch.id);
  };

  const handleRejectMatch = async (matchId: number) => {
    await fetch(`/api/matches/${matchId}/reject`, { method: "POST" });
    setBannerMsg("Candidate match dismissed.");
    await loadDashboard();
  };

  const handleDeleteItem = async (itemId: number, code: string) => {
    await fetch(`/api/items/${itemId}`, { method: "DELETE" });
    setBannerMsg(`Removed report ${code}.`);
    await loadDashboard();
  };

  const handleRescanItem = async (itemId: number) => {
    const res = await fetch(`/api/items/${itemId}/rescan`, { method: "POST" });
    const json = await res.json();
    const matched = json.matches_created || [];
    setBannerMsg(
      matched.length > 0
        ? `Rescan found ${matched.length} new match(es): ${matched[0].match_code} (${matched[0].overall_score}%).`
        : "Rescan complete — no matching counterpart found yet above 58% threshold."
    );
    await loadDashboard(matched[0]?.match_id);
    if (matched.length > 0) setTab("matches");
  };

  const handleNotificationClick = async (n: NotificationRecord) => {
    await fetch(`/api/notifications/${n.id}/read`, { method: "POST" });
    setNotifOpen(false);
    await loadDashboard(n.match_id || undefined);
    if (n.match_id) setTab("matches");
  };

  const markNotificationsRead = async () => {
    await fetch("/api/notifications/read-all", { method: "POST" });
    await loadDashboard();
  };

  const metrics = data?.metrics || {};
  const visibleMatches = (data?.matches || []).filter((m) => m.status !== "rejected" || activeMatch?.id === m.id);

  return (
    <div className="min-h-screen bg-[#070913] text-slate-100">
      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-slate-800/90 bg-[#090d1b]/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-2 px-4 py-2.5">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-amber-500/40 bg-gradient-to-br from-rose-500/20 to-amber-500/20 text-amber-400">
              <Fingerprint className="h-5 w-5" />
            </div>
            <div>
              <div className="whitespace-nowrap text-sm font-extrabold tracking-tight text-white">
                TraceBack <span className="text-amber-400">AI</span>
              </div>
              <div className="hidden whitespace-nowrap text-[10px] text-slate-400 xl:block">
                The Lost &amp; Found Detective
              </div>
            </div>

            <nav className="ml-2 hidden items-center gap-1 lg:flex">
              {(
                [
                  ["hub", "Detective Hub"],
                  ["report", "Report Lost / Found"],
                  ["matches", `AI Matches (${metrics.active_matches ?? 0})`],
                  ["map", "Campus Map"],
                  ["agents", "Agentic Workflow"],
                ] as const
              ).map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => setTab(key)}
                  className={`whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs font-medium transition ${
                    tab === key
                      ? "border border-amber-500/40 bg-amber-500/15 text-amber-300"
                      : "text-slate-400 hover:bg-slate-800/70 hover:text-white"
                  }`}
                >
                  {label}
                </button>
              ))}
            </nav>
          </div>

          <div className="flex items-center gap-2">
            <select
              aria-label="Perspective Mode"
              value={roleView}
              onChange={(e) => setRoleView(e.target.value as any)}
              className="hidden rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-[11px] text-slate-200 sm:block"
            >
              <option value="detective">Detective Desk View</option>
              <option value="owner">Owner View</option>
              <option value="finder">Finder View</option>
            </select>

            <button
              type="button"
              onClick={runDemoDetective}
              disabled={demoRunning}
              className="flex items-center gap-1.5 whitespace-nowrap rounded-lg bg-gradient-to-r from-rose-600 to-amber-500 px-3 py-1.5 text-xs font-bold text-white shadow-lg shadow-rose-950/50 transition hover:brightness-110 disabled:opacity-60"
            >
              <Play className="h-3.5 w-3.5 fill-current" />
              <span>{demoRunning ? "Matching..." : "Run Detective Demo"}</span>
            </button>

            <button
              type="button"
              onClick={handleResetDemo}
              title="Reset Demo Data"
              className="hidden items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 p-2 text-xs text-slate-300 hover:border-amber-500/50 sm:flex"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>

            <div className="relative">
              <button
                type="button"
                onClick={() => setNotifOpen((v) => !v)}
                className="relative rounded-lg border border-slate-800 bg-slate-900 p-2 text-slate-300 hover:text-white"
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" />
                {(metrics.unread_notifications || 0) > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-rose-600 px-1 font-mono text-[10px] font-bold text-white">
                    {metrics.unread_notifications}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 overflow-hidden rounded-xl border border-slate-700 bg-[#0e1424] shadow-2xl">
                  <div className="flex items-center justify-between border-b border-slate-800 px-3.5 py-2.5 text-xs">
                    <span className="font-semibold text-white">Notifications</span>
                    <button type="button" onClick={markNotificationsRead} className="text-amber-400 hover:underline">
                      Mark all read
                    </button>
                  </div>
                  <div className="max-h-72 divide-y divide-slate-800/80 overflow-y-auto">
                    {(data?.notifications || []).map((n) => (
                      <button
                        key={n.id}
                        type="button"
                        onClick={() => handleNotificationClick(n)}
                        className={`block w-full p-3 text-left text-xs transition hover:bg-slate-800/50 ${
                          n.is_read ? "opacity-60" : "bg-amber-500/5"
                        }`}
                      >
                        <div className="font-semibold text-white">{n.title}</div>
                        <div className="mt-0.5 text-[11px] text-slate-400">{n.message}</div>
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="flex gap-1 overflow-x-auto border-t border-slate-800 px-4 py-2 lg:hidden">
          {(
            [
              ["hub", "Hub"],
              ["report", "Report"],
              ["matches", `Matches (${metrics.active_matches ?? 0})`],
              ["map", "Map"],
              ["agents", "Agents"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setTab(key)}
              className={`whitespace-nowrap rounded px-3 py-1 text-xs font-semibold ${
                tab === key ? "bg-amber-500/20 text-amber-300" : "text-slate-400"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-5 px-4 py-6">
        {bannerMsg && (
          <div className="flex items-center justify-between gap-3 rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-xs text-emerald-200">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 shrink-0 text-emerald-400" />
              <span>{bannerMsg}</span>
            </div>
            <button type="button" onClick={() => setBannerMsg("")} className="text-emerald-300 underline">
              Dismiss
            </button>
          </div>
        )}
        {errorMsg && (
          <div className="flex items-center justify-between gap-3 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-200">
            <span>{errorMsg}</span>
            <button type="button" onClick={() => setErrorMsg("")} className="underline">
              Dismiss
            </button>
          </div>
        )}

        {/* TAB 1: DETECTIVE HUB */}
        {tab === "hub" && (
          <div className="space-y-6">
            <div className="rounded-2xl border border-slate-800 bg-[radial-gradient(ellipse_at_top_right,_rgba(245,158,11,0.12),_transparent_55%),#0c1122] p-6">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div className="max-w-2xl">
                  <div className="inline-flex items-center gap-2 rounded-full border border-amber-500/30 bg-amber-500/10 px-3 py-1 text-[11px] font-semibold text-amber-300">
                    {roleView === "owner"
                      ? "Owner Mode — Track Lost Reports & Prove Ownership"
                      : roleView === "finder"
                      ? "Finder Mode — Log Found Items with Secret Clues"
                      : "PromptWars × NIAT_SVYASA — The Lost & Found Detective"}
                  </div>
                  <h1 className="mt-3 text-2xl font-extrabold tracking-tight text-white sm:text-3xl">
                    Autonomous Cross-Modal Item Matching &amp; Ownership Verification
                  </h1>
                  <p className="mt-2 text-xs leading-relaxed text-slate-300 sm:text-sm">
                    Report lost or found items with real photos, descriptions, GPS coordinates, and timestamps.
                    Our 5-agent LangGraph swarm matches genuine pairs, quizzes claimants on hidden clues,
                    and issues a Recovery Pickup Pass.
                  </p>
                </div>
                <div className="flex flex-wrap gap-2.5">
                  <button
                    type="button"
                    onClick={() => setTab("report")}
                    className="flex items-center gap-2 rounded-xl bg-cyan-600 px-4 py-2.5 text-xs font-bold text-white hover:bg-cyan-500"
                  >
                    <PlusCircle className="h-4 w-4" />
                    Report Lost / Found Item
                  </button>
                  <button
                    type="button"
                    onClick={() => setTab("matches")}
                    className="rounded-xl border border-amber-500/40 bg-amber-500/15 px-4 py-2.5 text-xs font-bold text-amber-200 hover:bg-amber-500/25"
                  >
                    Inspect AI Matches ({metrics.active_matches ?? 0})
                  </button>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
              {[
                ["Total Reports", metrics.total_items, "text-white"],
                ["Lost Items", metrics.lost_items, "text-rose-400"],
                ["Found Items", metrics.found_items, "text-cyan-400"],
                ["Active AI Matches", metrics.active_matches, "text-amber-400"],
                ["Verified / Recovered", `${metrics.verified_claims ?? 0} / ${metrics.recovered_items ?? 0}`, "text-emerald-400"],
              ].map(([label, val, cls]) => (
                <div key={String(label)} className="rounded-xl border border-slate-800 bg-[#0e1424] p-4">
                  <div className="text-[11px] text-slate-400">{label}</div>
                  <div className={`mt-1 font-mono text-2xl font-bold ${cls}`}>{val ?? 0}</div>
                </div>
              ))}
            </div>

            <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-800 bg-[#0e1424] p-3">
              <div className="flex flex-1 items-center gap-2 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5">
                <Search className="h-3.5 w-3.5 text-slate-400" />
                <input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search headphones, safari bag, wallet, laptop..."
                  className="w-full bg-transparent text-xs text-white focus:outline-none"
                />
              </div>
              <select
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value)}
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-200"
              >
                <option value="all">All (Lost &amp; Found)</option>
                <option value="lost">Lost Reports Only</option>
                <option value="found">Found Items Only</option>
              </select>
              <select
                value={catFilter}
                onChange={(e) => setCatFilter(e.target.value)}
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-200"
              >
                <option value="all">All Categories</option>
                <option value="electronics">Electronics</option>
                <option value="bags">Bags</option>
                <option value="wearables">Wearables</option>
                <option value="accessories">Accessories</option>
                <option value="documents">Documents</option>
                <option value="keys">Keys</option>
                <option value="other">Other</option>
              </select>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {(data?.items || []).map((it) => (
                <div key={it.id} className="flex flex-col justify-between overflow-hidden rounded-xl border border-slate-800 bg-[#0e1424]">
                  <div>
                    <div className="relative h-40 bg-[#090d1b]">
                      {it.image_url ? (
                        <img src={it.image_url} alt={it.title} className="h-full w-full object-cover" />
                      ) : (
                        <div className="flex h-full items-center justify-center text-xs text-slate-500">
                          <Camera className="mr-1.5 h-4 w-4" /> No Photo
                        </div>
                      )}
                      <span
                        className={`absolute left-2.5 top-2.5 rounded px-2 py-0.5 font-mono text-[10px] font-bold uppercase ${
                          it.item_type === "lost" ? "bg-rose-600 text-white" : "bg-cyan-600 text-white"
                        }`}
                      >
                        {it.item_type}
                      </span>
                      <div className="absolute right-2.5 top-2.5">{statusChip(it.status)}</div>
                    </div>
                    <div className="p-3.5">
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-[10px] text-amber-400">
                          {it.item_code} • {it.category.toUpperCase()}
                        </span>
                        {it.image_signature?.dominant_color && (
                          <span className="font-mono text-[10px] text-slate-400">
                            {it.image_signature.dominant_color}
                          </span>
                        )}
                      </div>
                      <h3 className="mt-1 line-clamp-1 text-sm font-bold text-white">{it.title}</h3>
                      <p className="mt-1 line-clamp-2 text-xs text-slate-400">{it.description}</p>
                    </div>
                  </div>
                  <div className="border-t border-slate-800/80 px-3.5 py-2.5 text-[11px] text-slate-400">
                    <div className="flex items-center gap-1 text-slate-300">
                      <MapPin className="h-3 w-3 shrink-0 text-cyan-400" />
                      <span className="truncate">{it.location_name}</span>
                    </div>
                    <div className="mt-1.5 flex items-center justify-between gap-2">
                      <span className="font-mono text-[10px] text-slate-500">
                        {it.event_timestamp.replace("T", " ").slice(0, 16)} UTC
                      </span>
                      <div className="flex items-center gap-1.5">
                        {it.status === "open" && (
                          <button
                            type="button"
                            onClick={() => handleRescanItem(it.id)}
                            className="rounded border border-cyan-500/35 bg-cyan-500/10 px-2 py-0.5 text-[10px] font-semibold text-cyan-300 hover:bg-cyan-500/20"
                          >
                            AI Scan
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => handleDeleteItem(it.id, it.item_code)}
                          title="Delete Report"
                          className="rounded p-1 text-slate-500 hover:bg-rose-500/15 hover:text-rose-300"
                        >
                          <Trash2 className="h-3 w-3" />
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* TAB 2: REPORT LOST / FOUND */}
        {tab === "report" && (
          <form onSubmit={handleReportSubmit} className="mx-auto max-w-3xl space-y-5 rounded-2xl border border-slate-800 bg-[#0e1424] p-6">
            <div>
              <h2 className="text-lg font-bold text-white">Report a Lost or Found Item</h2>
              <p className="text-xs text-slate-400">
                Upload a photo, describe the item, and add private clues. LangGraph Vision &amp; Matchmaker agents run immediately.
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3">
              {(["lost", "found"] as const).map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setForm({ ...form, item_type: t })}
                  className={`rounded-xl border py-3 text-xs font-bold uppercase transition ${
                    form.item_type === t
                      ? t === "lost"
                        ? "border-rose-500 bg-rose-500/20 text-rose-200"
                        : "border-cyan-500 bg-cyan-500/20 text-cyan-200"
                      : "border-slate-800 bg-slate-950 text-slate-400"
                  }`}
                >
                  {t === "lost" ? "I Lost an Item" : "I Found an Item"}
                </button>
              ))}
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs text-slate-300">Item Title *</label>
                <input
                  required
                  minLength={3}
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  placeholder="e.g., Olive Grey Safari Backpack"
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-300">Category</label>
                <select
                  value={form.category}
                  onChange={(e) => setForm({ ...form, category: e.target.value })}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                >
                  <option value="bags">Bags &amp; Backpacks</option>
                  <option value="electronics">Electronics</option>
                  <option value="wearables">Wearables</option>
                  <option value="accessories">Accessories &amp; Wallets</option>
                  <option value="documents">Documents</option>
                  <option value="keys">Keys</option>
                  <option value="other">Other</option>
                </select>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="mb-1 block text-xs text-slate-300">Brand</label>
                  <input
                    value={form.brand}
                    onChange={(e) => setForm({ ...form, brand: e.target.value })}
                    placeholder="Safari / Sony / Apple"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs text-slate-300">Primary Color</label>
                  <input
                    value={form.color}
                    onChange={(e) => setForm({ ...form, color: e.target.value })}
                    placeholder="Olive / Black"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
                  />
                </div>
              </div>

              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs text-slate-300">Detailed Description *</label>
                <textarea
                  required
                  minLength={8}
                  rows={2}
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  placeholder="Describe model, outer color, pockets, stickers, or accessories..."
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs text-slate-300">Location *</label>
                <select
                  value={form.location_preset}
                  onChange={(e) => {
                    const val = e.target.value;
                    const p = LOCATION_PRESETS.find((x) => x.name === val);
                    setForm({
                      ...form,
                      location_preset: val,
                      latitude: p ? p.lat : form.latitude,
                      longitude: p ? p.lng : form.longitude,
                    });
                  }}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                >
                  {LOCATION_PRESETS.map((p) => (
                    <option key={p.name} value={p.name}>
                      {p.name}
                    </option>
                  ))}
                  <option value="__custom__">Custom Location...</option>
                </select>
                {form.location_preset === "__custom__" && (
                  <input
                    required
                    value={form.custom_location}
                    onChange={(e) => setForm({ ...form, custom_location: e.target.value })}
                    placeholder="Type exact location (e.g., Bus Stop Gate 2)"
                    className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                  />
                )}
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-300">Date &amp; Time</label>
                <input
                  type="datetime-local"
                  required
                  value={form.event_timestamp}
                  onChange={(e) => setForm({ ...form, event_timestamp: e.target.value })}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-xs text-white"
                />
              </div>

              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs text-slate-300">Upload Item Photo (Pixel aHash, dHash &amp; Center Color Matching)</label>
                <div className="flex flex-wrap items-center gap-3 rounded-xl border border-dashed border-slate-700 bg-slate-950 p-3">
                  <label className="flex cursor-pointer items-center gap-2 rounded-lg bg-slate-800 px-3 py-2 text-xs font-medium text-white hover:bg-slate-700">
                    <Upload className="h-3.5 w-3.5 text-cyan-400" />
                    <span>Choose Photo</span>
                    <input type="file" accept="image/*" onChange={handleImageUpload} className="hidden" />
                  </label>
                  {form.image_data_url ? (
                    <img src={form.image_data_url} alt="Preview" className="h-14 w-20 rounded object-cover" />
                  ) : (
                    <span className="text-[11px] text-slate-500">Optional — Pillow extracts perceptual hashes &amp; center color</span>
                  )}
                </div>
              </div>

              <div className="sm:col-span-2 rounded-xl border border-amber-500/30 bg-amber-500/5 p-3.5 space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-amber-300">
                    {form.item_type === "found"
                      ? "Private Ownership Questions & Expected Answers (Hidden from Public)"
                      : "Private Item Detail (Optional Ownership Note)"}
                  </span>
                  {form.item_type === "found" && form.clues.length < 3 && (
                    <button
                      type="button"
                      onClick={() => setForm({ ...form, clues: [...form.clues, { q: "", a: "" }] })}
                      className="flex items-center gap-1 text-[11px] font-semibold text-cyan-300 hover:underline"
                    >
                      <Plus className="h-3 w-3" /> Add Question
                    </button>
                  )}
                </div>

                {form.clues.map((c, idx) => (
                  <div key={idx} className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    {form.item_type === "found" && (
                      <input
                        value={c.q}
                        onChange={(e) => {
                          const next = [...form.clues];
                          next[idx] = { ...next[idx], q: e.target.value };
                          setForm({ ...form, clues: next });
                        }}
                        placeholder={`Question ${idx + 1} (e.g., What is inside the front pocket?)`}
                        className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                      />
                    )}
                    <input
                      value={c.a}
                      onChange={(e) => {
                        const next = [...form.clues];
                        next[idx] = { ...next[idx], a: e.target.value };
                        setForm({ ...form, clues: next });
                      }}
                      placeholder={
                        form.item_type === "found"
                          ? `Expected Answer ${idx + 1} (e.g., red powerbank)`
                          : "Private mark or inside item only you know"
                      }
                      className={`rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white ${
                        form.item_type === "lost" ? "sm:col-span-2" : ""
                      }`}
                    />
                  </div>
                ))}
              </div>

              <div>
                <label className="mb-1 block text-xs text-slate-300">Your Name *</label>
                <input
                  required
                  value={form.reporter_name}
                  onChange={(e) => setForm({ ...form, reporter_name: e.target.value })}
                  placeholder="Full Name"
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-300">Email for Match Alerts *</label>
                <input
                  type="email"
                  required
                  value={form.reporter_email}
                  onChange={(e) => setForm({ ...form, reporter_email: e.target.value })}
                  placeholder="you@campus.edu"
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-xl bg-gradient-to-r from-cyan-600 to-blue-600 py-3 text-xs font-bold text-white hover:brightness-110 disabled:opacity-50"
            >
              {submitting ? "Running LangGraph Detective Swarm..." : "Submit Report & Run AI Matching"}
            </button>
          </form>
        )}

        {/* TAB 3: AI MATCHES & VERIFICATION */}
        {tab === "matches" && (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
            <div className="space-y-4 lg:col-span-2">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-bold text-white">Autonomous Cross-Modal Matches</h2>
                <span className="text-xs text-slate-400">
                  Threshold: ≥58% overall with image or text corroboration
                </span>
              </div>
              {visibleMatches.length === 0 ? (
                <div className="rounded-2xl border border-slate-800 bg-[#0e1424] p-8 text-center text-xs text-slate-400">
                  No active matches right now. Click <strong>Run Detective Demo</strong> or report a matching pair.
                </div>
              ) : (
                visibleMatches.map((m) => (
                  <div key={m.id} className="rounded-2xl border border-slate-800 bg-[#0e1424] p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-sm font-bold text-amber-400">{m.match_code}</span>
                        {statusChip(m.status)}
                        <span className="rounded bg-cyan-500/15 px-2 py-0.5 font-mono text-xs font-bold text-cyan-300">
                          {m.overall_score}% Overall Match
                        </span>
                        {m.distance_km !== undefined && (
                          <span className="font-mono text-[11px] text-slate-400">
                            {Math.round(m.distance_km * 1000)}m apart
                          </span>
                        )}
                      </div>
                      <div className="flex items-center gap-2">
                        {m.status === "suggested" && (
                          <button
                            type="button"
                            onClick={() => handleRejectMatch(m.id)}
                            className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs font-medium text-slate-300 hover:border-rose-500/50 hover:text-rose-300"
                          >
                            Dismiss
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => openVerification(m)}
                          className="rounded-lg bg-amber-500 px-3.5 py-1.5 text-xs font-bold text-slate-950 hover:bg-amber-400"
                        >
                          {m.status === "verified" || m.status === "recovered"
                            ? "View Recovery Pass"
                            : m.status === "rejected"
                            ? "Retry Verification →"
                            : "Verify Ownership →"}
                        </button>
                      </div>
                    </div>

                    <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div className="flex gap-3 rounded-xl border border-rose-500/25 bg-[#090d1b] p-3">
                        {m.lost_image && (
                          <img src={m.lost_image} alt={m.lost_title} className="h-16 w-20 shrink-0 rounded object-cover" />
                        )}
                        <div className="text-xs">
                          <div className="flex items-center gap-1.5 font-mono text-[10px] font-bold text-rose-400">
                            <span>LOST • {m.lost_code}</span>
                            {m.lost_rgb && (
                              <span
                                className="inline-block h-2.5 w-2.5 rounded-full border border-white/30"
                                style={{ backgroundColor: `rgb(${m.lost_rgb.join(",")})` }}
                                title={`Extracted center color: ${m.lost_dominant_color}`}
                              />
                            )}
                          </div>
                          <div className="font-semibold text-white">{m.lost_title}</div>
                          <div className="mt-0.5 text-[11px] text-slate-400">{m.lost_location}</div>
                          <div className="text-[10px] text-slate-500">Owner: {m.owner_name}</div>
                        </div>
                      </div>

                      <div className="flex gap-3 rounded-xl border border-cyan-500/25 bg-[#090d1b] p-3">
                        {m.found_image && (
                          <img src={m.found_image} alt={m.found_title} className="h-16 w-20 shrink-0 rounded object-cover" />
                        )}
                        <div className="text-xs">
                          <div className="flex items-center gap-1.5 font-mono text-[10px] font-bold text-cyan-400">
                            <span>FOUND • {m.found_code}</span>
                            {m.found_rgb && (
                              <span
                                className="inline-block h-2.5 w-2.5 rounded-full border border-white/30"
                                style={{ backgroundColor: `rgb(${m.found_rgb.join(",")})` }}
                                title={`Extracted center color: ${m.found_dominant_color}`}
                              />
                            )}
                          </div>
                          <div className="font-semibold text-white">{m.found_title}</div>
                          <div className="mt-0.5 text-[11px] text-slate-400">{m.found_location}</div>
                          <div className="text-[10px] text-slate-500">Finder: {m.finder_name}</div>
                        </div>
                      </div>
                    </div>

                    {m.shared_keywords && m.shared_keywords.length > 0 && (
                      <div className="mt-2.5 flex flex-wrap items-center gap-1.5 text-[10px]">
                        <span className="text-slate-400">Shared Evidence:</span>
                        {m.shared_keywords.slice(0, 8).map((kw) => (
                          <span key={kw} className="rounded bg-slate-800 px-2 py-0.5 font-mono text-cyan-300">
                            {kw}
                          </span>
                        ))}
                      </div>
                    )}

                    <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
                      {[
                        ["Image Match", m.image_similarity, "bg-cyan-500"],
                        ["Text & Attrs", m.text_similarity, "bg-blue-500"],
                        ["Location Geo", m.location_score, "bg-emerald-500"],
                        ["Timestamp", m.timestamp_score, "bg-amber-500"],
                      ].map(([lbl, val, bar]) => (
                        <div key={String(lbl)} className="rounded-lg border border-slate-800 bg-slate-950 p-2 text-[11px]">
                          <div className="flex justify-between text-slate-400">
                            <span>{lbl}</span>
                            <span className="font-mono font-bold text-white">{val}%</span>
                          </div>
                          <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-800">
                            <div className={`h-full ${bar}`} style={{ width: `${val}%` }} />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))
              )}
            </div>

            {/* Ownership Verification & Recovery Panel */}
            <div className="h-fit sticky top-20 rounded-2xl border border-amber-500/35 bg-[#0e1424] p-5">
              <h3 className="flex items-center gap-2 text-sm font-bold text-white">
                <ShieldCheck className="h-4 w-4 text-amber-400" />
                Ownership Verification &amp; Recovery
              </h3>

              {!activeMatch ? (
                <p className="mt-3 text-xs text-slate-400">
                  Select <strong>Verify Ownership →</strong> on any candidate match to answer the AI Detective's
                  private verification questions and unlock the Recovery Pickup Pass.
                </p>
              ) : (
                <div className="mt-3 space-y-4 text-xs">
                  <div className="rounded-lg border border-slate-800 bg-slate-950 p-3">
                    <div className="flex items-center justify-between">
                      <span className="font-mono font-bold text-amber-400">{activeMatch.match_code}</span>
                      {statusChip(activeMatch.status)}
                    </div>
                    <div className="mt-1 font-semibold text-white">{activeMatch.lost_title}</div>
                  </div>

                  {activeMatch.status !== "verified" && activeMatch.status !== "recovered" && (
                    <form onSubmit={submitVerification} className="space-y-3">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-cyan-300">Detective Challenge Questions</span>
                        {activeMatch.has_demo_hint && (
                          <button
                            type="button"
                            onClick={fillJudgeDemoAnswers}
                            className="flex items-center gap-1 text-[11px] text-amber-400 hover:underline"
                          >
                            <HelpCircle className="h-3 w-3" />
                            Judge Demo Hint
                          </button>
                        )}
                      </div>
                      {(activeMatch.questions || []).map((q, idx) => (
                        <div key={idx}>
                          <label className="mb-1 block text-[11px] text-slate-300">
                            Q{idx + 1}. {q}
                          </label>
                          <input
                            required
                            value={answers[idx] || ""}
                            onChange={(e) => {
                              const next = [...answers];
                              next[idx] = e.target.value;
                              setAnswers(next);
                            }}
                            placeholder="Enter authentic item detail..."
                            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                          />
                        </div>
                      ))}
                      <button
                        type="submit"
                        disabled={verifying}
                        className="w-full rounded-xl bg-amber-500 py-2.5 text-xs font-bold text-slate-950 hover:bg-amber-400"
                      >
                        {verifying ? "Evaluating Answers..." : "Submit to Truth Evaluator Agent"}
                      </button>
                    </form>
                  )}

                  {activeMatch.ai_reasoning && (
                    <div
                      className={`rounded-lg border p-3 ${
                        activeMatch.verdict === "verified"
                          ? "border-emerald-500/35 bg-emerald-500/5"
                          : "border-rose-500/35 bg-rose-500/5"
                      }`}
                    >
                      <div
                        className={`font-semibold ${
                          activeMatch.verdict === "verified" ? "text-emerald-300" : "text-rose-300"
                        }`}
                      >
                        AI Verdict: {activeMatch.verdict?.toUpperCase()} ({activeMatch.verification_score}%)
                      </div>
                      <p className="mt-1 text-[11px] text-slate-300">{activeMatch.ai_reasoning}</p>
                    </div>
                  )}

                  {activeMatch.pickup_code && (
                    <div className="space-y-2.5 rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3.5">
                      <div className="flex items-center gap-2 font-bold text-emerald-300">
                        <KeyRound className="h-4 w-4" />
                        Recovery Pass: <span className="font-mono text-sm text-white">{activeMatch.pickup_code}</span>
                      </div>
                      <div className="text-[11px] text-emerald-100">
                        Pickup Desk: {activeMatch.handoff_location}
                      </div>

                      {activeMatch.status !== "recovered" ? (
                        <div className="flex gap-2 pt-1">
                          <input
                            value={pickupInput}
                            onChange={(e) => setPickupInput(e.target.value)}
                            placeholder="Enter REC-XXXX pass"
                            className="flex-1 rounded-lg border border-emerald-500/40 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-white"
                          />
                          <button
                            type="button"
                            onClick={confirmRecovery}
                            className="flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-emerald-500"
                          >
                            <PackageCheck className="h-3.5 w-3.5" />
                            Confirm Recovery
                          </button>
                        </div>
                      ) : (
                        <div className="flex items-center gap-1.5 font-bold text-emerald-300">
                          <CheckCircle2 className="h-4 w-4" />
                          Item Handed Over &amp; Case Recovered!
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        )}

        {/* TAB 4: CAMPUS MAP */}
        {tab === "map" && (
          <div className="space-y-3">
            <div>
              <h2 className="text-lg font-bold text-white">Geospatial Lost &amp; Found Cluster Map</h2>
              <p className="text-xs text-slate-400">
                Visualizing lost report coordinates, found turn-in locations, and AI match links.
              </p>
            </div>
            <DetectiveMap items={data?.items || []} matches={visibleMatches} heightClass="h-[560px]" />
          </div>
        )}

        {/* TAB 5: AGENTIC WORKFLOW & ANALYTICS */}
        {tab === "agents" && (
          <div className="space-y-5">
            <div>
              <h2 className="text-lg font-bold text-white">5-Agent LangGraph Detective Swarm &amp; Analytics</h2>
              <p className="text-xs text-slate-400">
                Autonomous pipeline from multi-modal intake to ownership verification and item recovery.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-3 md:grid-cols-5">
              {[
                ["1. Intake & Vision Analyst", "Extracts 8×8 aHash, dHash, center RGB histogram, and hidden details."],
                ["2. Cross-Modal Matchmaker", "Scores Image (34%), Text (34%), Geo (18%), and Timestamp (14%)."],
                ["3. Verification Interrogator", "Generates non-leading ownership quiz from finder's private clues."],
                ["4. Truth Evaluator", "Grades claimant responses without leaking private attributes."],
                ["5. Recovery Coordinator", "Notifies users, issues REC-XXXX pass, and closes handoff."],
              ].map(([name, desc]) => (
                <div key={name} className="rounded-xl border border-slate-800 bg-[#0e1424] p-4">
                  <div className="flex items-center gap-2 text-xs font-bold text-amber-300">
                    <Cpu className="h-3.5 w-3.5" />
                    {name}
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-slate-300">{desc}</p>
                </div>
              ))}
            </div>

            <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
              <div className="rounded-2xl border border-slate-800 bg-[#0e1424] p-5">
                <h3 className="mb-3 text-sm font-bold text-white">Reports by Category</h3>
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data?.category_breakdown || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="category" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                      <Tooltip contentStyle={{ backgroundColor: "#0e1424", borderColor: "#26314d", fontSize: 12 }} />
                      <Bar dataKey="count" fill="#f59e0b" name="Items" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-800 bg-[#0e1424] p-5">
                <h3 className="mb-3 text-sm font-bold text-white">Live Agent Execution Trace</h3>
                <div className="max-h-56 space-y-2 overflow-y-auto pr-1">
                  {(data?.agent_logs || []).map((log) => (
                    <div key={log.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950 p-3 text-xs">
                      <div>
                        <span className="font-mono text-[10px] text-amber-400">{log.workflow_run_id}</span>{" "}
                        • <strong className="text-cyan-300">{log.agent_name}</strong>{" "}
                        <span className="text-slate-300">— {log.summary}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        {statusChip(log.status)}
                        <span className="font-mono text-[10px] text-slate-500">{log.duration_ms} ms</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
