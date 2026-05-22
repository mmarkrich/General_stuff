import { useEffect, useRef, useState } from "react";
import { api, downloadFile, getToken, uploadDocument, ApiError } from "../api";
import { fmtBytes, fmtHST } from "../format";
import type { DocumentItem, RFPEvent, SealedTeamSummary } from "../types";

const SUBMITTAL_CATS = ["BID_SUBMITTAL", "BAFO_SUBMITTAL"];

export function SubmittalsTab({ event, buyerSide }: { event: RFPEvent; buyerSide: boolean }) {
  if (buyerSide) return <BuyerSubmittals event={event} />;
  return <ProposerSubmittals event={event} />;
}

/* ----------------------------- BUYER SIDE ----------------------------- */
function BuyerSubmittals({ event }: { event: RFPEvent }) {
  const sealed = event.bids_sealed;
  const [summary, setSummary] = useState<SealedTeamSummary[]>([]);
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [error, setError] = useState("");

  useEffect(() => {
    setError("");
    if (sealed) {
      api
        .get<SealedTeamSummary[]>(`/api/events/${event.id}/documents/sealed-summary`)
        .then(setSummary)
        .catch((e) => setError(e.message));
    } else {
      api
        .get<DocumentItem[]>(`/api/events/${event.id}/documents`)
        .then((d) => setDocs(d.filter((x) => SUBMITTAL_CATS.includes(x.document_category))))
        .catch((e) => setError(e.message));
    }
  }, [event.id, sealed]);

  if (sealed) {
    return (
      <div className="space-y-4">
        <div className="card border-heco-orange/40 bg-heco-orange/5 p-6">
          <div className="flex items-start gap-4">
            <div className="text-4xl">🔒</div>
            <div>
              <h3 className="text-lg font-bold text-slate-800">Submittals are sealed</h3>
              <p className="mt-1 max-w-2xl text-sm text-slate-600">
                Bid content is <b>locked at the server level</b> until the close deadline
                (<b>{fmtHST(event.event_close_datetime)}</b>). No HECO buyer-side role can view or
                download any proposal before then. Only the metadata below is visible. Every access
                attempt is recorded in the immutable audit trail for the Independent Observer.
              </p>
            </div>
          </div>
        </div>

        <div className="card overflow-hidden">
          <div className="border-b border-slate-100 bg-slate-50 px-4 py-2 text-xs font-bold uppercase text-slate-500">
            Sealed submission status (metadata only)
          </div>
          <table className="w-full text-sm">
            <thead className="text-left text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-2">Proposer Team</th>
                <th className="px-4 py-2">Files Uploaded</th>
                <th className="px-4 py-2">Last Upload (HST)</th>
                <th className="px-4 py-2">Content</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {summary.length === 0 ? (
                <tr><td colSpan={4} className="px-4 py-6 text-center text-slate-400">No submissions yet.</td></tr>
              ) : (
                summary.map((s) => (
                  <tr key={s.team_name}>
                    <td className="px-4 py-2 font-medium text-slate-700">{s.team_name}</td>
                    <td className="px-4 py-2 text-slate-600">{s.file_count}</td>
                    <td className="px-4 py-2 text-slate-600">{fmtHST(s.last_upload_timestamp)}</td>
                    <td className="px-4 py-2"><span className="text-heco-orange">🔒 Locked</span></td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        {error && <div className="rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}
      </div>
    );
  }

  // Unsealed (event closed): group by team.
  const teams = Array.from(new Set(docs.map((d) => d.team_name ?? "(unnamed)")));
  const toggle = (id: string) => {
    const next = new Set(selected);
    next.has(id) ? next.delete(id) : next.add(id);
    setSelected(next);
  };

  async function downloadZip() {
    if (selected.size === 0) return;
    const token = getToken();
    const res = await fetch(`/api/events/${event.id}/documents/download-zip`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(Array.from(selected)),
    });
    if (!res.ok) {
      setError("Download failed");
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${event.event_number}_submittals.zip`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div className="rounded bg-heco-green/10 px-3 py-1.5 text-sm font-semibold text-green-700">
          Event closed — {docs.length} submittal(s) unsealed and available.
        </div>
        <button className="btn-primary" disabled={selected.size === 0} onClick={downloadZip}>
          Download Selected ({selected.size}) as .zip
        </button>
      </div>
      {error && <div className="rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}

      {teams.map((team) => (
        <div key={team} className="card overflow-hidden">
          <div className="border-b border-slate-100 bg-slate-50 px-4 py-2 font-semibold text-slate-700">
            {team}
          </div>
          <table className="w-full text-sm">
            <thead className="text-left text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-2 w-8"></th>
                <th className="px-4 py-2">Document</th>
                <th className="px-4 py-2">Type</th>
                <th className="px-4 py-2">Size</th>
                <th className="px-4 py-2">Uploaded (HST)</th>
                <th className="px-4 py-2"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {docs
                .filter((d) => (d.team_name ?? "(unnamed)") === team)
                .map((d) => (
                  <tr key={d.id} className={d.is_late ? "bg-red-50" : "hover:bg-slate-50"}>
                    <td className="px-4 py-2">
                      <input type="checkbox" checked={selected.has(d.id)} onChange={() => toggle(d.id)} />
                    </td>
                    <td className="px-4 py-2 font-medium text-slate-700">
                      {d.file_name}
                      {d.is_late && (
                        <span className="ml-2 rounded bg-red-600 px-1.5 py-0.5 text-[10px] font-bold text-white">
                          LATE
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-2 text-slate-500">{d.document_type}</td>
                    <td className="px-4 py-2 text-slate-500">{fmtBytes(d.file_size_bytes)}</td>
                    <td className={`px-4 py-2 ${d.is_late ? "font-semibold text-red-600" : "text-slate-500"}`}>
                      {fmtHST(d.upload_timestamp)}
                    </td>
                    <td className="px-4 py-2 text-right">
                      <button
                        className="text-heco-blue hover:underline"
                        onClick={() =>
                          downloadFile(`/api/events/${event.id}/documents/${d.id}/download`, d.file_name)
                        }
                      >
                        Download
                      </button>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      ))}
    </div>
  );
}

/* --------------------------- PROPOSER SIDE --------------------------- */
function ProposerSubmittals({ event }: { event: RFPEvent }) {
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const [docType, setDocType] = useState("Proposal");
  const [refId, setRefId] = useState("");

  const open = (event.effective_status ?? event.status) === "OPEN" || event.accept_late_submissions;

  function load() {
    api
      .get<DocumentItem[]>(`/api/events/${event.id}/documents`)
      .then((d) => setDocs(d.filter((x) => SUBMITTAL_CATS.includes(x.document_category))))
      .catch((e) => setError(e.message));
  }
  useEffect(load, [event.id]);

  async function upload(e: React.FormEvent) {
    e.preventDefault();
    const file = fileRef.current?.files?.[0];
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("document_category", "BID_SUBMITTAL");
      form.append("document_type", docType);
      if (refId) form.append("reference_id", refId);
      await uploadDocument(event.id, form);
      if (fileRef.current) fileRef.current.value = "";
      setRefId("");
      load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: string) {
    if (!confirm("Delete this submittal?")) return;
    try {
      await api.del(`/api/events/${event.id}/documents/${id}`);
      load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Delete failed");
    }
  }

  return (
    <div className="space-y-4">
      <div className="card bg-blue-50/50 p-4 text-sm text-slate-600">
        Your submittals are <b>sealed</b>: HECO cannot view them until the deadline
        (<b>{fmtHST(event.event_close_datetime)}</b>). You may add, replace, or delete files while
        the event is open. File names must be unique and may not contain <code>* &amp; #</code>.
      </div>

      {open ? (
        <form onSubmit={upload} className="card flex flex-wrap items-end gap-3 p-4">
          <div>
            <label className="label">Document Type</label>
            <input className="input w-48" value={docType} onChange={(e) => setDocType(e.target.value)} />
          </div>
          <div>
            <label className="label">Reference ID (optional)</label>
            <input className="input w-40" value={refId} onChange={(e) => setRefId(e.target.value)} />
          </div>
          <div>
            <label className="label">File (.zip supported)</label>
            <input ref={fileRef} type="file" className="text-sm" required />
          </div>
          <button className="btn-orange" disabled={busy}>
            {busy ? "Uploading…" : "Submit Document"}
          </button>
        </form>
      ) : (
        <div className="rounded bg-amber-50 px-4 py-3 text-sm text-amber-800">
          This event is not currently accepting submittals.
        </div>
      )}

      {error && <div className="rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}

      <div className="card overflow-hidden">
        <div className="border-b border-slate-100 bg-slate-50 px-4 py-2 text-xs font-bold uppercase text-slate-500">
          Your Bid Submissions
        </div>
        <table className="w-full text-sm">
          <thead className="text-left text-xs uppercase text-slate-400">
            <tr>
              <th className="px-4 py-2">Document</th>
              <th className="px-4 py-2">Type</th>
              <th className="px-4 py-2">Ref ID</th>
              <th className="px-4 py-2">Size</th>
              <th className="px-4 py-2">Uploaded (HST)</th>
              <th className="px-4 py-2"></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {docs.length === 0 ? (
              <tr><td colSpan={6} className="px-4 py-6 text-center text-slate-400">No submittals yet.</td></tr>
            ) : (
              docs.map((d) => (
                <tr key={d.id} className={d.is_late ? "bg-red-50" : "hover:bg-slate-50"}>
                  <td className="px-4 py-2 font-medium text-slate-700">
                    {d.file_name}
                    {d.is_late && (
                      <span className="ml-2 rounded bg-red-600 px-1.5 py-0.5 text-[10px] font-bold text-white">
                        LATE
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-2 text-slate-500">{d.document_type}</td>
                  <td className="px-4 py-2 text-slate-500">{d.reference_id ?? "—"}</td>
                  <td className="px-4 py-2 text-slate-500">{fmtBytes(d.file_size_bytes)}</td>
                  <td className="px-4 py-2 text-slate-500">{fmtHST(d.upload_timestamp)}</td>
                  <td className="px-4 py-2 text-right">
                    <button
                      className="text-heco-blue hover:underline"
                      onClick={() =>
                        downloadFile(`/api/events/${event.id}/documents/${d.id}/download`, d.file_name)
                      }
                    >
                      Download
                    </button>
                    {open && (
                      <button className="ml-3 text-red-500 hover:underline" onClick={() => remove(d.id)}>
                        Delete
                      </button>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
