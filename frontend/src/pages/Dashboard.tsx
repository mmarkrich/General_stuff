import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth";
import { StatusBadge } from "../components/StatusBadge";
import { countdown, fmtHST, ISLAND_LABELS } from "../format";
import type { RFPEvent } from "../types";

function EventCard({ e }: { e: RFPEvent }) {
  const eff = e.effective_status ?? e.status;
  return (
    <Link
      to={`/events/${e.id}`}
      className="card block p-4 transition hover:border-heco-blue hover:shadow-md"
    >
      <div className="flex items-start justify-between gap-2">
        <div className="text-xs font-bold text-heco-blue">{e.event_number}</div>
        <StatusBadge status={eff} />
      </div>
      <div className="mt-1 line-clamp-2 font-semibold text-slate-800">{e.title}</div>
      <div className="mt-3 grid grid-cols-2 gap-y-1 text-xs text-slate-500">
        <div>Island</div>
        <div className="text-right font-medium text-slate-700">
          {ISLAND_LABELS[e.island] ?? e.island}
        </div>
        <div>Docket</div>
        <div className="text-right font-medium text-slate-700">{e.docket_number ?? "—"}</div>
        <div>Closes</div>
        <div className="text-right font-medium text-slate-700">
          {fmtHST(e.event_close_datetime)}
        </div>
      </div>
      <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-2">
        {e.bids_sealed ? (
          <span className="text-xs font-semibold text-heco-orange">🔒 Bids sealed</span>
        ) : (
          <span className="text-xs font-semibold text-heco-green">Bids unsealed</span>
        )}
        <span className="text-xs text-slate-400">
          {eff === "OPEN" ? `Closes in ${countdown(e.event_close_datetime)}` : ""}
        </span>
      </div>
    </Link>
  );
}

const GROUPS: { key: string; label: string; match: (s: string) => boolean }[] = [
  { key: "open", label: "Open Events", match: (s) => s === "OPEN" || s === "PRE_BID" },
  { key: "pending", label: "Pending Events", match: (s) => s === "PENDING" || s === "DRAFT" },
  { key: "postbid", label: "Post Bid / BAFO", match: (s) => s === "POST_BID" || s === "BAFO" },
  { key: "closed", label: "Closed Events", match: (s) => s === "CLOSED" },
  { key: "completed", label: "Completed Events", match: (s) => s === "COMPLETED" },
  { key: "canceled", label: "Canceled Events", match: (s) => s === "CANCELED" },
];

export function Dashboard() {
  const { user } = useAuth();
  const [events, setEvents] = useState<RFPEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [q, setQ] = useState("");

  useEffect(() => {
    api
      .get<RFPEvent[]>("/api/events")
      .then(setEvents)
      .finally(() => setLoading(false));
  }, []);

  const filtered = useMemo(() => {
    const term = q.toLowerCase();
    return events.filter(
      (e) =>
        !term ||
        e.title.toLowerCase().includes(term) ||
        e.event_number.toLowerCase().includes(term) ||
        (e.docket_number ?? "").toLowerCase().includes(term)
    );
  }, [events, q]);

  const canCreate = user?.role_type === "ADMIN" || user?.role_type === "ECM";

  return (
    <div>
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Dashboard</h1>
          <p className="text-sm text-slate-500">
            {user?.role_type === "PROPOSER"
              ? "Your invited solicitations"
              : "Procurement solicitations"}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input
            className="input w-64"
            placeholder="Search title, number, docket…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          {canCreate && (
            <Link to="/events/new" className="btn-orange whitespace-nowrap">
              + Create Event
            </Link>
          )}
        </div>
      </div>

      {loading ? (
        <div className="text-slate-400">Loading events…</div>
      ) : filtered.length === 0 ? (
        <div className="card p-8 text-center text-slate-400">No events to display.</div>
      ) : (
        <div className="space-y-6">
          {GROUPS.map((g) => {
            const items = filtered.filter((e) => g.match(e.effective_status ?? e.status));
            if (items.length === 0) return null;
            return (
              <section key={g.key}>
                <h2 className="mb-2 text-sm font-bold uppercase tracking-wide text-slate-500">
                  {g.label} <span className="text-slate-400">({items.length})</span>
                </h2>
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {items.map((e) => (
                    <EventCard key={e.id} e={e} />
                  ))}
                </div>
              </section>
            );
          })}
        </div>
      )}
    </div>
  );
}
