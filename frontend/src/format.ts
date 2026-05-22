// All timestamps display in Hawaii Standard Time (HST = UTC-10, no DST).
const HST = "Pacific/Honolulu";

export function fmtHST(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso.endsWith("Z") || iso.includes("+") ? iso : iso + "Z");
  return new Intl.DateTimeFormat("en-US", {
    timeZone: HST,
    year: "numeric",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  }).format(d) + " HST";
}

export function fmtBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 ** 2) return `${(n / 1024).toFixed(1)} KB`;
  if (n < 1024 ** 3) return `${(n / 1024 ** 2).toFixed(2)} MB`;
  return `${(n / 1024 ** 3).toFixed(2)} GB`;
}

export function countdown(iso?: string | null): string {
  if (!iso) return "—";
  const target = new Date(iso.endsWith("Z") || iso.includes("+") ? iso : iso + "Z").getTime();
  const diff = target - Date.now();
  if (diff <= 0) return "Closed";
  const d = Math.floor(diff / 86400000);
  const h = Math.floor((diff % 86400000) / 3600000);
  const m = Math.floor((diff % 3600000) / 60000);
  if (d > 0) return `${d}d ${h}h`;
  if (h > 0) return `${h}h ${m}m`;
  return `${m}m`;
}

export const ISLAND_LABELS: Record<string, string> = {
  OAHU: "Oʻahu",
  MAUI: "Maui",
  MOLOKAI: "Molokaʻi",
  LANAI: "Lānaʻi",
  HAWAII_ISLAND: "Hawaiʻi Island",
};
