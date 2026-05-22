import { useEffect, useRef, useState } from "react";
import { api, downloadFile, uploadDocument, ApiError } from "../api";
import { useAuth } from "../auth";
import { fmtBytes, fmtHST } from "../format";
import type { DocumentItem, RFPEvent } from "../types";

const SUBMITTAL_CATS = ["BID_SUBMITTAL", "BAFO_SUBMITTAL"];
const RFP_CATEGORIES = [
  ["RFP_PACKAGE", "RFP Package"],
  ["PRE_BID", "Pre-Bid"],
  ["POST_BID", "Post-Bid"],
  ["BUYER_COLLABORATION", "Buyer Collaboration (internal)"],
];

export function DocumentsTab({ event }: { event: RFPEvent }) {
  const { user } = useAuth();
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const canUpload = user?.role_type === "ADMIN" || user?.role_type === "ECM";

  const fileRef = useRef<HTMLInputElement>(null);
  const [cat, setCat] = useState("RFP_PACKAGE");
  const [docType, setDocType] = useState("RFP Body");
  const [busy, setBusy] = useState(false);

  function load() {
    setLoading(true);
    api
      .get<DocumentItem[]>(`/api/events/${event.id}/documents`)
      .then((d) => setDocs(d.filter((x) => !SUBMITTAL_CATS.includes(x.document_category))))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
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
      form.append("document_category", cat);
      form.append("document_type", docType);
      await uploadDocument(event.id, form);
      if (fileRef.current) fileRef.current.value = "";
      load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: string) {
    if (!confirm("Delete this document?")) return;
    try {
      await api.del(`/api/events/${event.id}/documents/${id}`);
      load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Delete failed");
    }
  }

  return (
    <div className="space-y-4">
      {canUpload && (
        <form onSubmit={upload} className="card flex flex-wrap items-end gap-3 p-4">
          <div>
            <label className="label">Category</label>
            <select className="input w-48" value={cat} onChange={(e) => setCat(e.target.value)}>
              {RFP_CATEGORIES.map(([v, l]) => (
                <option key={v} value={v}>
                  {l}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Document Type</label>
            <input className="input w-48" value={docType} onChange={(e) => setDocType(e.target.value)} />
          </div>
          <div>
            <label className="label">File</label>
            <input ref={fileRef} type="file" className="text-sm" required />
          </div>
          <button className="btn-primary" disabled={busy}>
            {busy ? "Uploading…" : "Upload RFP Document"}
          </button>
        </form>
      )}

      {error && <div className="rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
            <tr>
              <th className="px-4 py-2">Document Name</th>
              <th className="px-4 py-2">Type</th>
              <th className="px-4 py-2">Category</th>
              <th className="px-4 py-2">Size</th>
              <th className="px-4 py-2">Uploaded</th>
              <th className="px-4 py-2"></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {loading ? (
              <tr><td colSpan={6} className="px-4 py-6 text-center text-slate-400">Loading…</td></tr>
            ) : docs.length === 0 ? (
              <tr><td colSpan={6} className="px-4 py-6 text-center text-slate-400">No documents available.</td></tr>
            ) : (
              docs.map((d) => (
                <tr key={d.id} className="hover:bg-slate-50">
                  <td className="px-4 py-2 font-medium text-slate-700">{d.file_name}</td>
                  <td className="px-4 py-2 text-slate-500">{d.document_type}</td>
                  <td className="px-4 py-2 text-slate-500">{d.document_category.replace("_", " ")}</td>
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
                    {canUpload && (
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
