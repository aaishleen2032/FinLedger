import { Link } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  PieChart,
  Pie,
} from "recharts";
import {
  ArrowDownLeft,
  ArrowUpRight,
  Wallet,
  ChevronLeft,
  ChevronRight,
  CalendarDays,
  Plus,
  ArrowRight,
} from "lucide-react";
import { periodSelected, anchorSelected, customDatesSelected } from "../store";
import { useData } from "../services/api";
import { dateText, range, nextMonth, today, pct } from "../services/format";
import { Empty, Progress, Loading, Table } from "../components/UI";
import Category from "../components/Category";

const colors = [
  "#3868d8",
  "#74a3f5",
  "#489b97",
  "#e9ad59",
  "#939ad7",
  "#e58e7e",
  "#b6c9e8",
];
function Metric({ title, value, sub, icon: Icon }) {
  return (
    <div className="metric">
      <span>
        <Icon />
        {title}
      </span>
      <strong>{value}</strong>
      {sub && <small>{sub}</small>}
    </div>
  );
}
function Flow({ history, format, compact }) {
  const data = history.map((m) => ({
    ...m,
    income: Number(m.income),
    expense: Number(m.expense),
    label: dateText(m.month, { month: "short", year: "2-digit" }),
  }));
  return (
    <section className="panel flow">
      <div className="line">
        <h2>Monthly cash flow</h2>
        <div className="legend">
          <span>
            <i />
            Income
          </span>
          <span>
            <i />
            Expenses
          </span>
        </div>
      </div>
      {data.some((d) => d.income || d.expense) ? (
        <div className="chart">
          <ResponsiveContainer
            initialDimension={{ width: 350, height: 200 }}
            width="100%"
            height="100%"
          >
            <AreaChart
              data={data}
              margin={{ left: 2, right: 18, top: 15, bottom: 2 }}
            >
              <defs>
                {["income", "expense"].map((k) => (
                  <linearGradient key={k} id={k} x1="0" y1="0" x2="0" y2="1">
                    <stop
                      offset="0%"
                      stopColor={"var(--" + k + ")"}
                      stopOpacity={0.2}
                    />
                    <stop
                      offset="100%"
                      stopColor={"var(--" + k + ")"}
                      stopOpacity={0.01}
                    />
                  </linearGradient>
                ))}
              </defs>
              <CartesianGrid
                vertical={false}
                strokeDasharray="4 4"
                stroke="var(--line)"
              />
              <XAxis
                tick={{ fill: "var(--muted)" }}
                dataKey="label"
                axisLine={false}
                tickLine={false}
                tickMargin={10}
                minTickGap={12}
              />
              <YAxis
                tick={{ fill: "var(--muted)" }}
                axisLine={false}
                tickLine={false}
                width={62}
                tickFormatter={compact}
              />
              <Tooltip
                formatter={(v) => format(v)}
                contentStyle={{
                  background: "var(--paper)",
                  borderColor: "var(--line)",
                  borderRadius: 8,
                }}
              />
              {["income", "expense"].map((key, i) => (
                <Area
                  key={key}
                  name={i ? "Expenses" : "Income"}
                  dataKey={key}
                  type="monotone"
                  stroke={"var(--" + key + ")"}
                  strokeWidth={2.5}
                  dot={
                    data.length <= 12
                      ? { r: 3, fill: "var(--paper)", strokeWidth: 2 }
                      : false
                  }
                  fill={"url(#" + key + ")"}
                  isAnimationActive={false}
                />
              ))}
            </AreaChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <Empty>Record your first income or expense to see the trend.</Empty>
      )}
      <details>
        <summary>Monthly figures</summary>
        <Table
          labels={["Month", "Income", "Expenses", "Savings"]}
          rows={data.map((m) => [
            m.label,
            format(m.income),
            format(m.expense),
            format(m.income - m.expense),
          ])}
        />
      </details>
    </section>
  );
}
function Spending({ spending, total, format }) {
  const rows = Object.entries(spending);
  const group =
    rows.length > 7
      ? [
          ...rows.slice(0, 6),
          [
            "Other",
            rows.slice(6).reduce((sum, r) => sum + Number(r[1]), 0),
          ],
        ]
      : rows;
  const data = group.map(([name, value], i) => ({
    name,
    value: Number(value),
    fill: colors[i],
  }));
  return (
    <section className="panel">
      <h2>Spending by category</h2>
      {!data.length ? (
        <Empty>No expenses for this period.</Empty>
      ) : (
        <div className="split">
          <div className="donut">
            <ResponsiveContainer
              initialDimension={{ width: 175, height: 175 }}
              width="100%"
              height="100%"
            >
              <PieChart>
                <Pie
                  nameKey="name"
                  dataKey="value"
                  data={data}
                  innerRadius="74%"
                  outerRadius="97%"
                  stroke="var(--paper)"
                  strokeWidth={2}
                  isAnimationActive={false}
                  startAngle={90}
                  endAngle={-270}
                />
                <Tooltip
                  formatter={(v) => format(v)}
                  contentStyle={{
                    background: "var(--paper)",
                    borderColor: "var(--line)",
                  }}
                  itemStyle={{ color: "var(--text)" }}
                />
              </PieChart>
            </ResponsiveContainer>
            <div>
              <small>Total</small>
              <b>{format(total)}</b>
            </div>
          </div>
          <div className="slices">
            {data.map((d, i) => (
              <div key={i} className="line">
                <span>
                  <i style={{ background: d.fill }} />
                  {d.name}
                </span>
                <b>{format(d.value)}</b>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
function List({ title, path, items, empty, children, filters }) {
  return (
    <section className={"panel " + path}>
      <div className="line">
        <h2>{title}</h2>
        <Link to={"/" + path} state={filters} className="inline">
          View all <ArrowRight />
        </Link>
      </div>
      {items.length ? (
        items.map(children)
      ) : (
        <Empty>
          {empty}
          <Link to={"/" + path} state={filters}>
            Open {path}
          </Link>
        </Empty>
      )}
    </section>
  );
}
function Overview({ data, start, end, user }) {
  const { currency, inr_per_unit: rate } = user;
  const formatter = new Intl.NumberFormat(
    currency === "INR" ? "en-IN" : "en-GB",
    {
      style: "currency",
      currency,
      minimumFractionDigits: 0,
      maximumFractionDigits: 2,
    },
  );
  const brief = new Intl.NumberFormat(currency === "INR" ? "en-IN" : "en-GB", {
    style: "currency",
    currency,
    notation: "compact",
    maximumFractionDigits: 1,
  });
  const format = (value) => formatter.format(value / rate);
  return (
    <>
      <div className="metrics">
        <Metric
          title="Income"
          value={format(data.income)}
          icon={ArrowDownLeft}
        />
        <Metric
          title="Expenses"
          value={format(data.expense)}
          icon={ArrowUpRight}
        />
        <Metric
          title="Savings"
          value={format(data.savings)}
          icon={Wallet}
          sub={data.rate !== null ? pct(data.rate) + " saved" : null}
        />
      </div>
      {currency !== "INR" && (
        <small className="rateNote">
          Estimated in {currency} at ₹{Number(rate)} per {currency}.{" "}
          <Link to="/profile">Change rate</Link>
        </small>
      )}
      <div className="dashgrid">
        <Flow
          history={data.history}
          format={format}
          compact={(v) => brief.format(v / rate)}
        />
        <Spending
          spending={data.spending}
          total={data.expense}
          format={format}
        />
        <List
          title="Recent transactions"
          path="transactions"
          filters={{ start, end }}
          items={data.recent.slice(0, 4)}
          empty="Add your first transaction to start your ledger."
        >
          {(r) => (
            <div className="entry" key={r.kind + r.id}>
              <Category name={r.category} />
              <div>
                <b>{r.description || r.category}</b>
                <small>
                  {r.category} · {dateText(r.date)}
                </small>
              </div>
              <b className={r.kind}>
                {r.kind === "income" ? "+" : "−"}
                {format(r.amount)}
              </b>
            </div>
          )}
        </List>
        <List
          title={"Budgets · " + dateText(end, { month: "short" })}
          path="budgets"
          filters={{ month: end.slice(0, 7) }}
          items={data.budgets.slice(0, 4)}
          empty="Set a monthly category limit to track spending."
        >
          {(b) => (
            <div className="meter" key={b.category}>
              <div className="line">
                <b>
                  <Category name={b.category} />
                  {b.category}
                </b>
                <small>
                  {format(b.spent)} of {format(b.amount)}
                </small>
              </div>
              <Progress
                value={b.utilization}
                warning={user.budget_warnings ? b.warning : Infinity}
              />
              <small>
                {pct(b.utilization)} used{" "}
                {user.budget_warnings && Number(b.utilization) >= b.warning
                  ? "· Warning"
                  : ""}
              </small>
            </div>
          )}
        </List>
      </div>
    </>
  );
}
export default function Dashboard({ user }) {
  const mode = useSelector((s) => s.period),
    dispatch = useDispatch();
  const anchor = useSelector((s) => s.anchor) || today();
  const custom = useSelector((s) => s.customDates) || range("Month", anchor);
  const [start, end] = mode === "Custom" ? custom : range(mode, anchor);
  const { data, error } = useData(
    start && end ? "/dashboard?start=" + start + "&end=" + end : null,
  );
  const step = { Month: 1, Quarter: 3, Year: 12 }[mode];
  const hour = new Date().getHours();
  const greeting =
    hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
  return (
    <>
      <div className="heading welcome">
        <div>
          <h1>
            {greeting}, {user.first_name.split(" ")[0]}
          </h1>
          <p>
            {user.demo
              ? "Demo workspace"
              : dateText(today(), {
                  weekday: "long",
                  day: "numeric",
                  month: "long",
                  year: "numeric",
                })}
          </p>
        </div>
        <div className="filters period">
          <div className="tabs">
            {["Month", "Quarter", "Year", "Custom"].map((m) => (
              <button
                key={m}
                aria-pressed={mode === m}
                onClick={() => dispatch(periodSelected(m))}
              >
                {m}
              </button>
            ))}
          </div>
          {mode === "Custom" ? (
            <div className="actions">
              {custom.map((d, i) => (
                <input
                  key={i}
                  aria-label={i ? "End date" : "Start date"}
                  type="date"
                  value={d}
                  onChange={(e) =>
                    dispatch(
                      customDatesSelected(
                        custom.map((x, j) => (i === j ? e.target.value : x)),
                      ),
                    )
                  }
                />
              ))}
            </div>
          ) : (
            <div className="dateNav">
              <button
                className="icon"
                aria-label="Previous period"
                onClick={() =>
                  dispatch(anchorSelected(nextMonth(start, -step)))
                }
              >
                <ChevronLeft />
              </button>
              <CalendarDays />
              {mode === "Month"
                ? dateText(start, { month: "long", year: "numeric" })
                : mode === "Quarter"
                  ? "Q" +
                    (1 + Math.floor((+start.slice(5, 7) - 1) / 3)) +
                    " " +
                    start.slice(0, 4)
                  : start.slice(0, 4)}
              <button
                className="icon"
                aria-label="Next period"
                onClick={() => dispatch(anchorSelected(nextMonth(start, step)))}
              >
                <ChevronRight />
              </button>
            </div>
          )}
          {!user.demo && (
            <Link
              to="/transactions?add=1"
              className="button quickAdd"
              title="Add transaction"
            >
              <Plus />
              Add transaction
            </Link>
          )}
        </div>
      </div>
      {!start || !end ? (
        <p>Select both dates.</p>
      ) : data ? (
        <Overview data={data} start={start} end={end} user={user} />
      ) : (
        <Loading error={error} />
      )}
    </>
  );
}
