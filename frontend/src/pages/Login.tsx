import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";
import { ApiError } from "../api";

const DEMO = [
  { label: "Admin", email: "admin@hawaiianelectric.com" },
  { label: "ECM (Buyer Lead)", email: "ecm@hawaiianelectric.com" },
  { label: "Buyer Rep", email: "buyer@hawaiianelectric.com" },
  { label: "Independent Observer", email: "observer@puc.hawaii.gov" },
  { label: "Independent Engineer", email: "engineer@stantec.com" },
  { label: "Proposer — Sun Pacific", email: "lana@sunpacific.com" },
  { label: "Proposer — Island Grid", email: "kai@islandstorage.com" },
];

export function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [mfaRequired, setMfaRequired] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const { mfaRequired: needsMfa } = await login(email, password, mfaCode || undefined);
      if (needsMfa) {
        setMfaRequired(true);
      } else {
        navigate("/dashboard");
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Login failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid min-h-screen place-items-center bg-heco-blue p-4">
      <div className="w-full max-w-4xl overflow-hidden rounded-xl bg-white shadow-2xl md:grid md:grid-cols-2">
        <div className="hidden flex-col justify-between bg-heco-bluedark p-8 text-white md:flex">
          <div>
            <div className="text-2xl font-extrabold">
              HECO <span className="text-heco-orange">Procurement</span>
            </div>
            <div className="mt-1 text-sm text-blue-200">Renewable Acquisition Division</div>
          </div>
          <div className="space-y-3 text-sm text-blue-100">
            <p className="font-semibold text-white">Sealed-bid electronic procurement</p>
            <p>
              Competitive bidding for utility-scale renewable energy under the Hawaiʻi PUC
              Competitive Bidding Framework.
            </p>
            <p className="rounded bg-white/10 p-3 text-xs">
              🔒 Sealed-bid integrity is enforced server-side. HECO cannot access any proposal
              before the submission deadline — and the Independent Observer can prove it.
            </p>
          </div>
          <div className="text-[11px] text-blue-300">© Hawaiian Electric Company</div>
        </div>

        <div className="p-8">
          <h1 className="text-xl font-bold text-slate-800">Sign in</h1>
          <p className="mb-5 text-sm text-slate-500">Access your procurement events.</p>
          <form onSubmit={submit} className="space-y-4">
            <div>
              <label className="label">Email</label>
              <input
                className="input"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                autoFocus
              />
            </div>
            <div>
              <label className="label">Password</label>
              <input
                className="input"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            {mfaRequired && (
              <div>
                <label className="label">MFA Code (TOTP)</label>
                <input
                  className="input"
                  value={mfaCode}
                  onChange={(e) => setMfaCode(e.target.value)}
                  placeholder="6-digit code"
                />
              </div>
            )}
            {error && (
              <div className="rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>
            )}
            <button className="btn-primary w-full" disabled={busy}>
              {busy ? "Signing in…" : "Sign In"}
            </button>
          </form>
          <div className="mt-3 text-center text-sm text-slate-500">
            New proposer?{" "}
            <Link to="/register" className="font-semibold text-heco-blue hover:underline">
              Register
            </Link>
          </div>

          <div className="mt-6 rounded-lg border border-slate-200 bg-slate-50 p-3">
            <div className="mb-1 text-xs font-bold uppercase tracking-wide text-slate-500">
              Demo accounts · password{" "}
              <code className="rounded bg-slate-200 px-1">Password1!</code>
            </div>
            <div className="grid grid-cols-1 gap-1 text-xs sm:grid-cols-2">
              {DEMO.map((d) => (
                <button
                  key={d.email}
                  type="button"
                  onClick={() => {
                    setEmail(d.email);
                    setPassword("Password1!");
                  }}
                  className="rounded px-2 py-1 text-left hover:bg-white"
                >
                  <span className="font-semibold text-slate-700">{d.label}</span>
                  <br />
                  <span className="text-slate-400">{d.email}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
