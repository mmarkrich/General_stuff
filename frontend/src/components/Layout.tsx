import type { ReactNode } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

function Logo() {
  return (
    <Link to="/dashboard" className="flex items-center gap-2">
      <span className="grid h-9 w-9 place-items-center rounded bg-white font-extrabold text-heco-blue">
        H<span className="text-heco-orange">E</span>
      </span>
      <div className="leading-tight">
        <div className="text-base font-bold text-white">HECO Procurement Portal</div>
        <div className="text-[10px] uppercase tracking-widest text-blue-200">
          Renewable Acquisition Division
        </div>
      </div>
    </Link>
  );
}

const ROLE_LABELS: Record<string, string> = {
  ADMIN: "Administrator",
  ECM: "Event/Category Manager",
  BUYER_REP: "Buyer Representative",
  PROPOSER: "Proposer",
  IO: "Independent Observer",
  IE: "Independent Engineer",
};

export function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="flex min-h-screen flex-col">
      <header className="bg-heco-blue shadow">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-2.5">
          <Logo />
          {user && (
            <div className="flex items-center gap-4 text-sm text-white">
              <div className="text-right leading-tight">
                <div className="font-semibold">
                  {user.first_name} {user.last_name}
                </div>
                <div className="text-[11px] text-blue-200">
                  {ROLE_LABELS[user.role_type] ?? user.role_type}
                </div>
              </div>
              <button
                onClick={() => {
                  logout();
                  navigate("/login");
                }}
                className="rounded border border-blue-300 px-3 py-1 text-xs hover:bg-white/10"
              >
                Logout
              </button>
            </div>
          )}
        </div>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6">{children}</main>

      <footer className="border-t border-slate-200 bg-white py-3 text-center text-xs text-slate-500">
        © Hawaiian Electric Company — Renewable Acquisition Division
        <span className="mx-2">·</span>
        All times Hawaii Standard Time (HST / UTC-10)
      </footer>
    </div>
  );
}
