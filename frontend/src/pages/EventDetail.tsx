import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { useAuth, isBuyerSide } from "../auth";
import { StatusBadge } from "../components/StatusBadge";
import { fmtHST, ISLAND_LABELS } from "../format";
import type { RFPEvent } from "../types";
import { DocumentsTab } from "../tabs/DocumentsTab";
import { SubmittalsTab } from "../tabs/SubmittalsTab";
import { StatusTab } from "../tabs/StatusTab";
import { MessagingTab } from "../tabs/MessagingTab";
import { AuditTab } from "../tabs/AuditTab";
import { SetupTab } from "../tabs/SetupTab";

interface TabDef {
  key: string;
  label: string;
  show: (role: string) => boolean;
}

const AUDIT_ROLES = ["ADMIN", "ECM", "IO"];

export function EventDetail() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const [event, setEvent] = useState<RFPEvent | null>(null);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("documents");

  const reload = useCallback(() => {
    if (!id) return;
    api
      .get<RFPEvent>(`/api/events/${id}`)
      .then(setEvent)
      .catch((e) => setError(e.message));
  }, [id]);

  useEffect(() => {
    reload();
  }, [reload]);

  if (error)
    return (
      <div className="card p-6">
        <p className="text-red-600">{error}</p>
        <Link to="/dashboard" className="btn-ghost mt-4">
          ← Back to Dashboard
        </Link>
      </div>
    );
  if (!event || !user) return <div className="text-slate-400">Loading event…</div>;

  const role = user.role_type;
  const proposer = role === "PROPOSER";

  const tabs: TabDef[] = [
    { key: "setup", label: "Setup", show: (r: string) => r === "ADMIN" || r === "ECM" },
    {
      key: "documents",
      label: proposer ? "1. Download Documents" : "RFx Documents",
      show: () => true,
    },
    {
      key: "submittals",
      label: proposer ? "2. Upload Documents" : "Submittals",
      show: () => true,
    },
    { key: "status", label: "Status", show: () => true },
    { key: "messaging", label: "Messaging", show: () => true },
    { key: "audit", label: "Audit Trail", show: (r: string) => AUDIT_ROLES.includes(r) },
  ].filter((t) => t.show(role));

  return (
    <div>
      <Link to="/dashboard" className="text-sm text-heco-blue hover:underline">
        ← Dashboard
      </Link>

      <div className="card mt-2 p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="text-xs font-bold text-heco-blue">{event.event_number}</div>
            <h1 className="text-xl font-bold text-slate-800">{event.title}</h1>
            <div className="mt-1 flex flex-wrap gap-x-5 gap-y-1 text-xs text-slate-500">
              <span>Island: <b className="text-slate-700">{ISLAND_LABELS[event.island] ?? event.island}</b></span>
              <span>Docket: <b className="text-slate-700">{event.docket_number ?? "—"}</b></span>
              <span>Opens: <b className="text-slate-700">{fmtHST(event.event_open_datetime)}</b></span>
              <span>Closes: <b className="text-slate-700">{fmtHST(event.event_close_datetime)}</b></span>
            </div>
          </div>
          <div className="flex flex-col items-end gap-2">
            <StatusBadge status={event.effective_status ?? event.status} />
            {event.bids_sealed ? (
              <span className="rounded bg-heco-orange/10 px-2 py-1 text-xs font-semibold text-heco-orange">
                🔒 Sealed — bids locked until close
              </span>
            ) : (
              <span className="rounded bg-heco-green/10 px-2 py-1 text-xs font-semibold text-green-700">
                Bids unsealed
              </span>
            )}
          </div>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap gap-1 border-b border-slate-200">
        {tabs.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`tab ${
              tab === t.key
                ? "border-heco-orange text-heco-blue"
                : "border-transparent text-slate-500 hover:text-slate-700"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div className="py-5">
        {tab === "setup" && <SetupTab event={event} onChange={reload} />}
        {tab === "documents" && <DocumentsTab event={event} />}
        {tab === "submittals" && <SubmittalsTab event={event} buyerSide={isBuyerSide(role)} />}
        {tab === "status" && <StatusTab event={event} />}
        {tab === "messaging" && <MessagingTab />}
        {tab === "audit" && <AuditTab event={event} />}
      </div>
    </div>
  );
}
