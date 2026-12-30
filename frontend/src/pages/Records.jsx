import { useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { Play } from "lucide-react";
import { Heading, Loading, Progress, Action } from "../components/UI";
import { Collection } from "../components/Editor";
import { dateText, money, pct, today, nextMonth } from "../services/format";
import api, { useData } from "../services/api";
const name = ["name", "Name", "text", { maxLength: 80 }];
const category = ["category", "Category", "text"];
const positive = { min: 0.01 };
const amount = ["amount", "Amount (₹)", "number", positive];
const day = (key = "date", label = "Date", initial = today()) => [
  key,
  label,
  "date",
  { initial },
];
function definitions(accounts, loans, month) {
  const options = accounts.map((a) => [a.id, a.name]);
  const account = [
    "account_id",
    "Account",
    options,
    { initial: options[0]?.[0] },
  ];
  const lookup = (id) => accounts.find((a) => a.id === id)?.name || "External";
  const loanName = (id) => loans?.find((a) => a.id === id)?.name;
  return {
    accounts: {
      title: "Account balances",
      noun: "account",
      fields: [
        name,
        [
          "kind",
          "Type",
          ["Bank", "Cash", "Savings", "Credit"],
          { initial: "Bank" },
        ],
        [
          "opening",
          "Opening balance (₹)",
          "number",
          { min: undefined, initial: 0 },
        ],
      ],
      columns: ["Account", "Type", "Opening", "Balance today"],
      render: (r) => [r.name, r.kind, money(r.opening), money(r.balance)],
    },
    transfers: {
      title: "Internal transfers",
      noun: "transfer",
      fields: [
        account,
        ["destination_id", "To account", options, { initial: options[1]?.[0] }],
        amount,
        day(),
      ],
      columns: ["From", "To", "Date", "Amount"],
      render: (r) => [
        lookup(r.account_id),
        lookup(r.destination_id),
        dateText(r.date),
        money(r.amount),
      ],
    },
    rules: {
      title: "Recurring schedules",
      noun: "schedule",
      fields: [
        ["kind", "Type", ["expense", "income"], { initial: "expense" }],
        category,
        account,
        amount,
        day("next_due", "Next date"),
        [
          "frequency",
          "Repeat",
          ["Weekly", "Monthly", "Yearly"],
          { initial: "Monthly" },
        ],
      ],
      columns: [
        "Category",
        "Type",
        "Account",
        "Interval",
        "Next date",
        "Amount",
      ],
      render: (r) => [
        r.category,
        r.kind,
        lookup(r.account_id),
        r.frequency,
        dateText(r.next_due),
        money(r.amount),
      ],
    },
    budgets: {
      title: "Monthly limits",
      noun: "budget",
      fields: [
        category,
        amount,
        ["month", "Budget month", "month", { initial: month }],
        [
          "warning",
          "Warn at (%)",
          "number",
          { initial: 80, min: 1, max: 100, step: 1 },
        ],
      ],
    },
    investments: {
      title: "Contributions",
      noun: "investment",
      fields: [
        name,
        ["investment_type", "Category", "text"],
        ["amount", "Invested principal (₹)", "number", positive],
        ["valuation", "Current valuation (₹)"],
        day("investment_date", "Contribution date"),
        [
          "account_id",
          "Funded from",
          [["", "External"], ...options],
          { required: false },
        ],
      ],
      columns: [
        "Investment",
        "Category",
        "Date",
        "Source",
        "Invested",
        "Value",
      ],
      render: (r) => [
        r.name,
        r.investment_type,
        dateText(r.investment_date),
        lookup(r.account_id),
        money(r.amount),
        money(r.valuation),
      ],
    },
    goals: {
      title: "Savings targets",
      noun: "goal",
      fields: [
        name,
        ["target_amount", "Target (₹)", "number", positive],
        ["current_amount", "Saved so far (₹)", "number", { initial: 0 }],
        day("target_date", "Target date", nextMonth(today(), 12)),
      ],
    },
    loans: {
      title: "Tracked loans",
      noun: "loan",
      fields: [
        name,
        ["loan_type", "Loan type", "text"],
        ["principal_amount", "Original principal (₹)", "number", positive],
        ["outstanding_amount", "Opening debt (₹)"],
        ["interest_rate", "Annual rate (%)", "number", { max: 100 }],
        day("start_date", "Start date"),
        day("end_date", "End date", nextMonth(today(), 36)),
      ],
      columns: [
        "Loan",
        "Original",
        "Rate",
        "Term",
        "Est. EMI",
        "Outstanding",
        "Projection",
      ],
      render: (r) => [
        r.name,
        money(r.principal_amount),
        pct(r.interest_rate),
        r.months + " mo",
        money(r.emi),
        money(r.remaining),
        <Link
          to="/emi"
          state={{
            inputs: {
              principal: r.principal_amount,
              annualRate: r.interest_rate,
              months: r.months,
            },
          }}
        >
          Schedule →
        </Link>,
      ],
    },
    payments: {
      title: "Actual repayments",
      noun: "repayment",
      fields: [
        [
          "loan_id",
          "Loan",
          (loans || []).map((l) => [l.id, l.name]),
          { initial: loans?.[0]?.id },
        ],
        account,
        day(),
        ["principal", "Principal paid (₹)"],
        ["interest", "Interest paid (₹)"],
      ],
      columns: ["Loan", "Account", "Date", "Principal", "Interest"],
      render: (r) => [
        loanName(r.loan_id),
        lookup(r.account_id),
        dateText(r.date),
        money(r.principal),
        money(r.interest),
      ],
    },
  };
}
function Portfolio({ refresh }) {
  const { data } = useData("/investments", refresh);
  if (!data?.length) return null;
  const groups = new Map();
  let principal = 0,
    total = 0;
  for (const r of data) {
    total += +r.valuation;
    principal += +r.amount;
    groups.set(
      r.investment_type,
      (groups.get(r.investment_type) || 0) + Number(r.valuation),
    );
  }
  return (
    <div className="panel collection">
      <div className="line">
        <h2>Allocation by value</h2>
        <Link to="/growth">SIP calculator →</Link>
      </div>
      <p>
        Principal {money(principal)} · Current value {money(total)}
      </p>
      {[...groups].map(([key, value]) => (
        <div className="meter" key={key}>
          <div className="line">
            <b>{key}</b>
            {pct(total ? (value * 100) / total : 0)} · {money(value)}
          </div>
          <Progress value={total ? (value * 100) / total : 0} />
        </div>
      ))}
    </div>
  );
}
export default function Records({ page, user }) {
  const { state } = useLocation();
  const [refresh, set] = useState(0),
    [month, choose] = useState(
      () => state?.month || (user.demo_month || today()).slice(0, 7),
    ),
    [notice, tell] = useState("");
  const { data, error } = useData("/accounts", refresh);
  const loans = useData(page === "loans" ? "/loans" : null, refresh);
  const reload = () => set((v) => v + 1);
  if (!data || (page === "loans" && !loans.data))
    return <Loading error={error || loans.error} />;
  const specs = definitions(data, loans.data, month);
  const title =
    page === "rules" ? "Recurring" : page[0].toUpperCase() + page.slice(1);
  const extra = ["accounts", "investments", "loans", "rules"];
  const child = { accounts: "transfers", loans: "payments" }[page];
  const props = { user, refresh, reload };
  return (
    <>
      <Heading
        title={title}
        sub={user.demo ? "Demo workspace · Read-only" : notice}
      >
        {page === "budgets" && (
          <input
            aria-label="View month"
            type="month"
            value={month}
            onChange={(e) => choose(e.target.value)}
          />
        )}
        {page === "rules" && !user.demo && (
          <Action
            run={async () => {
              const { data } = await api.post("/rules/run");
              tell(data.posted + " entries posted");
              reload();
            }}
          >
            <Play />
            Post due entries
          </Action>
        )}
      </Heading>
      {extra.includes(page) && (
        <nav aria-label="Other records" className="recordLinks">
          {extra.map((slug) => (
            <NavLink key={slug} to={"/" + slug}>
              {slug === "rules"
                ? "Recurring"
                : slug[0].toUpperCase() + slug.slice(1)}
            </NavLink>
          ))}
        </nav>
      )}
      {page === "investments" && <Portfolio refresh={refresh} />}
      <Collection
        {...props}
        slug={page}
        spec={specs[page]}
        filter={(r) => page !== "budgets" || r.month.startsWith(month)}
        onMonth={choose}
      />
      {child && (page !== "loans" || loans.data.length > 0) && (
        <Collection {...props} slug={child} spec={specs[child]} />
      )}
    </>
  );
}
