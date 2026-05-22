import { useState } from "react";
import { Link } from "react-router-dom";
import { api, ApiError } from "../api";

export function Register() {
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    phone: "",
    company_name: "",
    duns_number: "",
    website_url: "",
    password: "",
    confirm_password: "",
  });
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm({ ...form, [k]: e.target.value });

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await api.post("/api/auth/register", form);
      setDone(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Registration failed");
    } finally {
      setBusy(false);
    }
  }

  if (done)
    return (
      <div className="grid min-h-screen place-items-center bg-heco-blue p-4">
        <div className="max-w-md rounded-xl bg-white p-8 text-center shadow-2xl">
          <div className="mb-2 text-4xl">✅</div>
          <h1 className="text-lg font-bold text-slate-800">Registration received</h1>
          <p className="mt-2 text-sm text-slate-600">
            Your proposer account is <b>pending approval</b> by a HECO administrator. You will be
            notified once approved.
          </p>
          <Link to="/login" className="btn-primary mt-5">
            Back to Sign In
          </Link>
        </div>
      </div>
    );

  return (
    <div className="grid min-h-screen place-items-center bg-heco-blue p-4">
      <div className="w-full max-w-2xl rounded-xl bg-white p-8 shadow-2xl">
        <h1 className="text-xl font-bold text-slate-800">Proposer Registration</h1>
        <p className="mb-5 text-sm text-slate-500">
          HECO internal users are created by an administrator. Proposers self-register here.
        </p>
        <form onSubmit={submit} className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="label">First Name *</label>
            <input className="input" value={form.first_name} onChange={set("first_name")} required />
          </div>
          <div>
            <label className="label">Last Name *</label>
            <input className="input" value={form.last_name} onChange={set("last_name")} required />
          </div>
          <div>
            <label className="label">Email *</label>
            <input className="input" type="email" value={form.email} onChange={set("email")} required />
          </div>
          <div>
            <label className="label">Phone</label>
            <input className="input" value={form.phone} onChange={set("phone")} />
          </div>
          <div>
            <label className="label">Company Name *</label>
            <input className="input" value={form.company_name} onChange={set("company_name")} required />
          </div>
          <div>
            <label className="label">DUNS Number</label>
            <input className="input" value={form.duns_number} onChange={set("duns_number")} />
          </div>
          <div className="sm:col-span-2">
            <label className="label">Website</label>
            <input className="input" value={form.website_url} onChange={set("website_url")} />
          </div>
          <div>
            <label className="label">Password *</label>
            <input className="input" type="password" value={form.password} onChange={set("password")} required />
          </div>
          <div>
            <label className="label">Confirm Password *</label>
            <input
              className="input"
              type="password"
              value={form.confirm_password}
              onChange={set("confirm_password")}
              required
            />
          </div>
          <p className="sm:col-span-2 text-xs text-slate-400">
            Password: 8+ characters, with at least 2 of: letters, numbers, symbols.
          </p>
          {error && (
            <div className="sm:col-span-2 rounded bg-red-50 px-3 py-2 text-sm text-red-700">
              {error}
            </div>
          )}
          <div className="sm:col-span-2 flex items-center justify-between">
            <Link to="/login" className="text-sm text-heco-blue hover:underline">
              ← Back to Sign In
            </Link>
            <button className="btn-primary" disabled={busy}>
              {busy ? "Submitting…" : "Register"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
