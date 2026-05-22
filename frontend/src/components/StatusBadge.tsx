const COLORS: Record<string, string> = {
  DRAFT: "bg-slate-200 text-slate-700",
  PENDING: "bg-amber-100 text-amber-800",
  PRE_BID: "bg-sky-100 text-sky-800",
  OPEN: "bg-heco-green/20 text-green-800",
  CLOSED: "bg-slate-700 text-white",
  POST_BID: "bg-indigo-100 text-indigo-800",
  BAFO: "bg-purple-100 text-purple-800",
  COMPLETED: "bg-blue-100 text-blue-800",
  CANCELED: "bg-red-100 text-red-700",
};

export function StatusBadge({ status }: { status: string }) {
  return (
    <span
      className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-bold ${
        COLORS[status] ?? "bg-slate-200 text-slate-700"
      }`}
    >
      {status.replace("_", " ")}
    </span>
  );
}
