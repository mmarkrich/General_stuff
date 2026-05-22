import { useEffect, useState } from "react";
import { api, ApiError } from "../api";
import { fmtHST } from "../format";
import type { Participant, RFPEvent, User } from "../types";

const PROPOSER_ROLES = ["PROPOSER_PRIMARY", "PROPOSER_MEMBER"];

export function SetupTab({ event, onChange }: { event: RFPEvent; onChange: () => void }) {
  const [parts, setParts] = useState<Participant[]>([]);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  function loadParts() {
    api.get<Participant[]>(`/api/events/${event.id}/participants`).then(setParts).catch(() => undefined);
  }
  useEffect(loadParts, [event.id]);

  async function setStatus(status: string) {
    setError("");
    setMsg("");
    try {
      await api.put(`/api/events/${event.id}`, { status });
      setMsg(`Event status set to ${status}.`);
      onChange();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed");
    }
  }

  async function toggleLate() {
    try {
      await api.put(`/api/events/${event.id}`, {
        accept_late_submissions: !event.accept_late_submissions,
      });
      onChange();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed");
    }
  }

  async function decide(p: Participant, approval_status: string) {
    try {
      await api.put(`/api/events/${event.id}/participants/${p.id}`, { approval_status });
      loadParts();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed");
    }
  }

  const proposers = parts.filter((p) => PROPOSER_ROLES.includes(p.participant_role));
  const eff = event.effective_status ?? event.status;

  return (
    <div className="space-y-5">
      {msg && <div className="rounded bg-green-50 px-3 py-2 text-sm text-green-700">{msg}</div>}
      {error && <div className="rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}

      <div className="card p-5">
        <h3 className="mb-1 font-bold text-slate-800">Lifecycle & Schedule</h3>
        <p className="mb-3 text-sm text-slate-500">
          Events auto-open and auto-close on the server clock. You can also force a transition.
          Current: <b>{eff}</b> · Opens {fmtHST(event.event_open_datetime)} · Closes{" "}
          {fmtHST(event.event_close_datetime)}
        </p>
        <div className="flex flex-wrap gap-2">
          {event.status === "DRAFT" && (
            <button className="btn-primary" onClick={() => setStatus("PENDING")}>
              Advance to PENDING
            </button>
          )}
          <button className="btn-ghost" onClick={() => setStatus("OPEN")}>
            Force Open
          </button>
          <button className="btn-ghost" onClick={() => setStatus("CLOSED")}>
            Force Close
          </button>
          <button
            className="btn-ghost"
            onClick={() => {
              if (confirm("Cancel this event?")) setStatus("CANCELED");
            }}
          >
            Cancel Event
          </button>
        </div>
        <label className="mt-4 flex items-center gap-2 text-sm">
          <input type="checkbox" checked={event.accept_late_submissions} onChange={toggleLate} />
          Accept late submissions (uploads after close are flagged in red)
        </label>
      </div>

      <div className="card overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-100 bg-slate-50 px-4 py-2">
          <span className="text-xs font-bold uppercase text-slate-500">Proposers</span>
        </div>
        <table className="w-full text-sm">
          <thead className="text-left text-xs uppercase text-slate-400">
            <tr>
              <th className="px-4 py-2">Team</th>
              <th className="px-4 py-2">Contact</th>
              <th className="px-4 py-2">Approval</th>
              <th className="px-4 py-2"></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {proposers.length === 0 ? (
              <tr><td colSpan={4} className="px-4 py-6 text-center text-slate-400">No proposers invited yet.</td></tr>
            ) : (
              proposers.map((p) => (
                <tr key={p.id} className="hover:bg-slate-50">
                  <td className="px-4 py-2 font-medium text-slate-700">{p.team_name ?? "—"}</td>
                  <td className="px-4 py-2 text-slate-600">
                    {p.user ? `${p.user.first_name} ${p.user.last_name}` : "—"}
                    {p.user && <div className="text-xs text-slate-400">{p.user.email}</div>}
                  </td>
                  <td className="px-4 py-2 text-slate-600">{p.approval_status.replace(/_/g, " ")}</td>
                  <td className="px-4 py-2 text-right">
                    {p.approval_status !== "APPROVED" && (
                      <button className="text-green-700 hover:underline" onClick={() => decide(p, "APPROVED")}>
                        Approve
                      </button>
                    )}
                    {p.approval_status !== "NOT_APPROVED" && (
                      <button className="ml-3 text-red-500 hover:underline" onClick={() => decide(p, "NOT_APPROVED")}>
                        Deny
                      </button>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <InvitePanel event={event} onInvited={loadParts} />
    </div>
  );
}

function InvitePanel({ event, onInvited }: { event: RFPEvent; onInvited: () => void }) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState<User[]>([]);
  const [side, setSide] = useState("proposer");
  const [error, setError] = useState("");

  async function search() {
    setError("");
    try {
      setResults(await api.get<User[]>(`/api/users?side=${side}&q=${encodeURIComponent(q)}`));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Search failed");
    }
  }

  async function invite(u: User) {
    const role =
      u.role_type === "PROPOSER"
        ? "PROPOSER_PRIMARY"
        : u.role_type === "IO"
        ? "INDEPENDENT_OBSERVER"
        : u.role_type === "IE"
        ? "INDEPENDENT_ENGINEER"
        : u.role_type === "ECM"
        ? "ECM_SUPPORT"
        : "BUYER_REP";
    try {
      await api.post(`/api/events/${event.id}/participants`, {
        user_id: u.id,
        participant_role: role,
        team_name: u.role_type === "PROPOSER" ? `${u.first_name} ${u.last_name}` : null,
      });
      setResults(results.filter((r) => r.id !== u.id));
      onInvited();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Invite failed");
    }
  }

  return (
    <div className="card p-5">
      <h3 className="mb-2 font-bold text-slate-800">Invite Participant</h3>
      <div className="flex flex-wrap items-end gap-2">
        <div>
          <label className="label">Directory</label>
          <select className="input w-40" value={side} onChange={(e) => setSide(e.target.value)}>
            <option value="proposer">Proposers</option>
            <option value="buyer">Buyer / Observers</option>
          </select>
        </div>
        <div className="flex-1">
          <label className="label">Search name or email</label>
          <input
            className="input"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && search()}
          />
        </div>
        <button className="btn-ghost" onClick={search}>
          Search
        </button>
      </div>
      {error && <div className="mt-2 rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}
      {results.length > 0 && (
        <ul className="mt-3 divide-y divide-slate-100 rounded border border-slate-200">
          {results.map((u) => (
            <li key={u.id} className="flex items-center justify-between px-3 py-2 text-sm">
              <span>
                <b className="text-slate-700">
                  {u.first_name} {u.last_name}
                </b>{" "}
                <span className="text-slate-400">
                  · {u.role_type} · {u.email}
                </span>
              </span>
              <button className="text-heco-blue hover:underline" onClick={() => invite(u)}>
                + Add
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
