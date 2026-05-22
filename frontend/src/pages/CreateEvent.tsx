import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, ApiError } from "../api";
import type { RFPEvent } from "../types";

// datetime-local values are entered as HST wall-clock; convert to a UTC instant
// for the server-authoritative clock.
function hstToUtcISO(local: string): string | null {
  if (!local) return null;
  const withSec = local.length === 16 ? `${local}:00` : local;
  return new Date(`${withSec}-10:00`).toISOString();
}

const ISLANDS = [
  ["OAHU", "Oʻahu"],
  ["MAUI", "Maui"],
  ["MOLOKAI", "Molokaʻi"],
  ["LANAI", "Lānaʻi"],
  ["HAWAII_ISLAND", "Hawaiʻi Island"],
];

export function CreateEvent() {
  const navigate = useNavigate();
  const [f, setF] = useState({
    title: "",
    event_number: "",
    docket_number: "",
    island: "OAHU",
    description: "",
    pre_bid_enabled: false,
    event_open_datetime: "",
    event_close_datetime: "",
    post_bid_enabled: false,
    accept_late_submissions: false,
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const ev = await api.post<RFPEvent>("/api/events", {
        title: f.title,
        event_number: f.event_number,
        docket_number: f.docket_number || null,
        island: f.island,
        description: f.description || null,
        pre_bid_enabled: f.pre_bid_enabled,
        event_open_datetime: hstToUtcISO(f.event_open_datetime),
        event_close_datetime: hstToUtcISO(f.event_close_datetime),
        post_bid_enabled: f.post_bid_enabled,
        accept_late_submissions: f.accept_late_submissions,
      });
      navigate(`/events/${ev.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create event");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl">
      <h1 className="mb-1 text-2xl font-bold text-slate-800">Create Event</h1>
      <p className="mb-5 text-sm text-slate-500">
        New solicitations are created as <b>DRAFT</b>. Set the schedule, then advance to PENDING —
        the event auto-opens and auto-closes on the server clock.
      </p>

      <form onSubmit={submit} className="card space-y-5 p-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label className="label">Event Title *</label>
            <input
              className="input"
              value={f.title}
              onChange={(e) => setF({ ...f, title: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="label">Event Number *</label>
            <input
              className="input"
              placeholder="IGP-2026-OAHU-001"
              value={f.event_number}
              onChange={(e) => setF({ ...f, event_number: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="label">Bid Format</label>
            <input className="input bg-slate-100" value="Sealed Bid" disabled />
          </div>
          <div>
            <label className="label">Docket Number</label>
            <input
              className="input"
              placeholder="2024-0258"
              value={f.docket_number}
              onChange={(e) => setF({ ...f, docket_number: e.target.value })}
            />
          </div>
          <div>
            <label className="label">Island</label>
            <select
              className="input"
              value={f.island}
              onChange={(e) => setF({ ...f, island: e.target.value })}
            >
              {ISLANDS.map(([v, l]) => (
                <option key={v} value={v}>
                  {l}
                </option>
              ))}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="label">Description</label>
            <textarea
              className="input min-h-[80px]"
              value={f.description}
              onChange={(e) => setF({ ...f, description: e.target.value })}
            />
          </div>
          <div>
            <label className="label">Event Open (HST)</label>
            <input
              className="input"
              type="datetime-local"
              value={f.event_open_datetime}
              onChange={(e) => setF({ ...f, event_open_datetime: e.target.value })}
            />
            <p className="mt-1 text-xs text-slate-400">When proposers can download RFP docs.</p>
          </div>
          <div>
            <label className="label">Event Close (HST)</label>
            <input
              className="input"
              type="datetime-local"
              value={f.event_close_datetime}
              onChange={(e) => setF({ ...f, event_close_datetime: e.target.value })}
            />
            <p className="mt-1 text-xs text-slate-400">Proposal deadline (typically 2:00 PM HST).</p>
          </div>
        </div>

        <div className="space-y-2 border-t border-slate-100 pt-4">
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={f.pre_bid_enabled}
              onChange={(e) => setF({ ...f, pre_bid_enabled: e.target.checked })}
            />
            Enable Pre-Bid Document Exchange
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={f.post_bid_enabled}
              onChange={(e) => setF({ ...f, post_bid_enabled: e.target.checked })}
            />
            Enable Post-Bid Collaboration
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={f.accept_late_submissions}
              onChange={(e) => setF({ ...f, accept_late_submissions: e.target.checked })}
            />
            Accept late submissions (flagged after close)
          </label>
        </div>

        {error && <div className="rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}

        <div className="flex items-center justify-end gap-2">
          <button type="button" className="btn-ghost" onClick={() => navigate("/dashboard")}>
            Cancel
          </button>
          <button className="btn-primary" disabled={busy}>
            {busy ? "Creating…" : "Create Event"}
          </button>
        </div>
      </form>
    </div>
  );
}
