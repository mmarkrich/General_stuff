import { useEffect, useState } from "react";
import { api } from "../api";
import type { Participant, RFPEvent } from "../types";

const PROPOSER_ROLES = ["PROPOSER_PRIMARY", "PROPOSER_MEMBER"];

const INTENTION_COLORS: Record<string, string> = {
  BIDDING: "text-green-700",
  TENTATIVE: "text-amber-700",
  DECLINED: "text-red-600",
};

export function StatusTab({ event }: { event: RFPEvent }) {
  const [parts, setParts] = useState<Participant[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get<Participant[]>(`/api/events/${event.id}/participants`)
      .then(setParts)
      .catch((e) => setError(e.message));
  }, [event.id]);

  const proposers = parts.filter((p) => PROPOSER_ROLES.includes(p.participant_role));
  const buyers = parts.filter((p) => !PROPOSER_ROLES.includes(p.participant_role));

  if (error) return <div className="rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>;

  return (
    <div className="space-y-5">
      <Section title="Bidding Teams">
        <table className="w-full text-sm">
          <thead className="text-left text-xs uppercase text-slate-400">
            <tr>
              <th className="px-4 py-2">Team</th>
              <th className="px-4 py-2">Primary Contact</th>
              <th className="px-4 py-2">Approval</th>
              <th className="px-4 py-2">Bid Intention</th>
              <th className="px-4 py-2">Last Visited</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {proposers.length === 0 ? (
              <tr><td colSpan={5} className="px-4 py-6 text-center text-slate-400">No bidding teams.</td></tr>
            ) : (
              proposers.map((p) => (
                <tr key={p.id} className="hover:bg-slate-50">
                  <td className="px-4 py-2 font-medium text-slate-700">{p.team_name ?? "—"}</td>
                  <td className="px-4 py-2 text-slate-600">
                    {p.user ? `${p.user.first_name} ${p.user.last_name}` : "—"}
                    {p.user && <div className="text-xs text-slate-400">{p.user.email}</div>}
                  </td>
                  <td className="px-4 py-2">
                    <ApprovalPill status={p.approval_status} />
                  </td>
                  <td className={`px-4 py-2 font-semibold ${INTENTION_COLORS[p.bid_intention ?? ""] ?? "text-slate-400"}`}>
                    {p.bid_intention ?? "—"}
                  </td>
                  <td className="px-4 py-2 text-slate-400">—</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </Section>

      <Section title="Buyer Team">
        <table className="w-full text-sm">
          <thead className="text-left text-xs uppercase text-slate-400">
            <tr>
              <th className="px-4 py-2">Name</th>
              <th className="px-4 py-2">Role</th>
              <th className="px-4 py-2">Email</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {buyers.map((p) => (
              <tr key={p.id} className="hover:bg-slate-50">
                <td className="px-4 py-2 font-medium text-slate-700">
                  {p.user ? `${p.user.first_name} ${p.user.last_name}` : "—"}
                </td>
                <td className="px-4 py-2 text-slate-500">{p.participant_role.replace(/_/g, " ")}</td>
                <td className="px-4 py-2 text-slate-500">{p.user?.email ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Section>
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="card overflow-hidden">
      <div className="border-b border-slate-100 bg-slate-50 px-4 py-2 text-xs font-bold uppercase text-slate-500">
        {title}
      </div>
      {children}
    </div>
  );
}

function ApprovalPill({ status }: { status: string }) {
  const map: Record<string, string> = {
    APPROVED: "bg-heco-green/20 text-green-800",
    PENDING_APPROVAL: "bg-amber-100 text-amber-800",
    NOT_APPROVED: "bg-red-100 text-red-700",
  };
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${map[status] ?? "bg-slate-100"}`}>
      {status.replace(/_/g, " ")}
    </span>
  );
}
