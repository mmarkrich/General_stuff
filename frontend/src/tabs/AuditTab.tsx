import { useEffect, useState } from "react";
import { api, downloadFile } from "../api";
import { useAuth } from "../auth";
import { fmtHST } from "../format";
import type { ActivityLogItem, RFPEvent } from "../types";

const ACTION_STYLES: Record<string, string> = {
  ACCESS_DENIED_SEALED_BID: "bg-red-100 text-red-700",
  DOCUMENT_DOWNLOADED: "bg-blue-50 text-blue-700",
  DOCUMENT_UPLOADED: "bg-green-50 text-green-700",
  EVENT_CLOSED: "bg-slate-200 text-slate-700",
  EVENT_OPENED: "bg-green-50 text-green-700",
  SUPPLIER_APPROVED: "bg-green-50 text-green-700",
};

export function AuditTab({ event }: { event: RFPEvent }) {
  const { user } = useAuth();
  const [logs, setLogs] = useState<ActivityLogItem[]>([]);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("");
  const canExport = user?.role_type === "ADMIN" || user?.role_type === "IO";

  useEffect(() => {
    api
      .get<ActivityLogItem[]>(`/api/events/${event.id}/audit-log`)
      .then(setLogs)
      .catch((e) => setError(e.message));
  }, [event.id]);

  const shown = filter ? logs.filter((l) => l.action === filter) : logs;
  const actions = Array.from(new Set(logs.map((l) => l.action))).sort();
  const deniedCount = logs.filter((l) => l.action === "ACCESS_DENIED_SEALED_BID").length;

  return (
    <div className="space-y-4">
      <div className="card flex flex-wrap items-center justify-between gap-3 border-heco-blue/30 bg-heco-blue/5 p-4">
        <div>
          <h3 className="font-bold text-slate-800">Sealed Bid Integrity</h3>
          <p className="text-sm text-slate-600">
            {deniedCount > 0 ? (
              <>
                <b className="text-red-600">{deniedCount}</b> buyer-side access attempt(s) to sealed
                bids were <b>blocked</b> and recorded.
              </>
            ) : (
              "No blocked access attempts recorded."
            )}{" "}
            The integrity report proves zero buyer-side access to bid content before close.
          </p>
        </div>
        {canExport && (
          <div className="flex gap-2">
            <button
              className="btn-ghost"
              onClick={() => downloadFile(`/api/events/${event.id}/audit-log/export`)}
            >
              Export CSV
            </button>
            <button
              className="btn-primary"
              onClick={() =>
                downloadFile(`/api/events/${event.id}/audit-log/sealed-bid-report`)
              }
            >
              Sealed Bid Integrity Report (PDF)
            </button>
          </div>
        )}
      </div>

      <div className="flex items-center gap-2">
        <label className="text-xs font-semibold uppercase text-slate-500">Filter action</label>
        <select className="input w-64" value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option value="">All actions</option>
          {actions.map((a) => (
            <option key={a} value={a}>
              {a.replace(/_/g, " ")}
            </option>
          ))}
        </select>
      </div>

      {error && <div className="rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
            <tr>
              <th className="px-4 py-2">Timestamp (HST)</th>
              <th className="px-4 py-2">User</th>
              <th className="px-4 py-2">Action</th>
              <th className="px-4 py-2">Target</th>
              <th className="px-4 py-2">IP</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {shown.length === 0 ? (
              <tr><td colSpan={5} className="px-4 py-6 text-center text-slate-400">No activity.</td></tr>
            ) : (
              shown.map((l) => (
                <tr key={l.id} className="hover:bg-slate-50">
                  <td className="whitespace-nowrap px-4 py-2 text-slate-500">{fmtHST(l.timestamp)}</td>
                  <td className="px-4 py-2 text-slate-700">{l.actor_name ?? "—"}</td>
                  <td className="px-4 py-2">
                    <span
                      className={`rounded px-2 py-0.5 text-xs font-semibold ${
                        ACTION_STYLES[l.action] ?? "bg-slate-100 text-slate-600"
                      }`}
                    >
                      {l.action.replace(/_/g, " ")}
                    </span>
                  </td>
                  <td className="px-4 py-2 text-slate-500">
                    {l.target_type ?? "—"}
                    {l.activity_metadata?.file_name ? (
                      <span className="text-slate-400"> · {String(l.activity_metadata.file_name)}</span>
                    ) : null}
                  </td>
                  <td className="px-4 py-2 text-slate-400">{l.ip_address ?? "—"}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
