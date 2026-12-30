import { useState } from "react";
import { ArrowDownLeft, ArrowUpRight } from "lucide-react";
import { dateText, money } from "../services/format";

export default function SavingsPreview({ months }) {
  const [selected, select] = useState(months.length - 1);
  const current = months[selected];
  const values = months.map((m) => m.income - m.expense);
  const min = Math.min(...values);
  const span = Math.max(1, Math.max(...values) - min);
  const points = values.map((value, i) => ({
    x: 8 + (84 * i) / (values.length - 1),
    y: 77 - (60 * (value - min)) / span,
  }));
  let line = "M" + points[0].x + " " + points[0].y;
  for (let i = 1; i < points.length; i++) {
    const { x, y } = points[i],
      prev = points[i - 1];
    const mid = (prev.x + x) / 2;
    line += " C" + mid + " " + prev.y + " " + mid + " " + y + " " + x + " " + y;
  }
  return (
    <section className="sample" aria-label="Demo savings history">
      <div className="line">
        <span>Monthly savings</span>
        <span className="sampleTag">Demo data</span>
      </div>
      <div className="sampleAmount" aria-live="polite">
        <strong>{money(values[selected])}</strong>
        <span>
          {dateText(current.month, { month: "short", year: "numeric" })}
        </span>
      </div>
      <div className="sampleChart">
        <svg
          aria-hidden="true"
          viewBox="0 0 100 100"
          preserveAspectRatio="none"
        >
          <defs>
            <linearGradient id="sample-fill" x1="0" y1="0" x2="0" y2="1">
              <stop stopColor="currentColor" stopOpacity=".16" />
              <stop offset="1" stopColor="currentColor" stopOpacity=".01" />
            </linearGradient>
          </defs>
          {[18, 50, 82].map((y) => (
            <path
              key={y}
              d={"M0 " + y + "H100"}
              stroke="var(--line)"
              strokeDasharray="3 4"
              vectorEffect="non-scaling-stroke"
            />
          ))}
          <path d={line + " V100 H8 Z"} fill="url(#sample-fill)" />
          <path
            d={line}
            fill="none"
            stroke="currentColor"
            strokeWidth="2.7"
            strokeLinecap="round"
            vectorEffect="non-scaling-stroke"
          />
        </svg>
        {months.map(({ month }, i) => (
          <button
            key={month}
            type="button"
            style={{ left: points[i].x + "%", "--point": points[i].y + "%" }}
            onClick={() => select(i)}
            onPointerEnter={() => select(i)}
            aria-pressed={selected === i}
            aria-label={dateText(month, { month: "long", year: "numeric" })}
          >
            <span>{dateText(month, { month: "short" })}</span>
          </button>
        ))}
      </div>
      <div className="sampleTotals">
        <div>
          <ArrowDownLeft />
          <span>Income</span>
          <b>{money(current.income)}</b>
        </div>
        <div>
          <ArrowUpRight />
          <span>Expenses</span>
          <b>{money(current.expense)}</b>
        </div>
      </div>
    </section>
  );
}
