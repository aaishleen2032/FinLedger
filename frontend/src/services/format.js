const rupees = new Intl.NumberFormat("en-IN", {
  currency: "INR",
  style: "currency",
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
});
export const money = (n) => rupees.format(Number(n));
export const pct = (n) =>
  n == null
    ? "—"
    : Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 }) + "%";
export const iso = (d = new Date()) =>
  [
    d.getFullYear(),
    String(d.getMonth() + 1).padStart(2, "0"),
    String(d.getDate()).padStart(2, "0"),
  ].join("-");
export const today = () => iso();
export const dateText = (
  day,
  opts = { day: "numeric", month: "short", year: "numeric" },
) => new Date(day + "T12:00:00").toLocaleDateString("en-IN", opts);
export function range(mode, day) {
  const d = new Date(day + "T12:00:00"),
    year = d.getFullYear(),
    month = d.getMonth(),
    span = { Month: 1, Quarter: 3, Year: 12 }[mode];
  const first = month - (month % span);
  return [iso(new Date(year, first, 1)), iso(new Date(year, first + span, 0))];
}
export function nextMonth(day, diff) {
  const d = new Date(day + "T12:00:00");
  return iso(new Date(d.getFullYear(), d.getMonth() + diff, 1));
}
