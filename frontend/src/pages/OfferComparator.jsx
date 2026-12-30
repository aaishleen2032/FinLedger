import { Minus, Plus } from "lucide-react";
import Calculator from "../components/Calculator";
import { Fields, Table } from "../components/UI";
import { money } from "../services/format";

const sample = {
  name: "Offer A",
  fixed: 1500000,
  variable: 150000,
  realization: 80,
  joiningBonus: 100000,
  esops: 200000,
  vest: 25,
  city: "Pune",
  arrangement: "Hybrid",
  rent: 24000,
  commute: 3000,
  benefitScore: 8,
  growth: 7,
  fit: 8,
};

const rating = { step: 1, max: 10 };
const fields = [
  ["name", "Offer name", "text"],
  ["fixed", "Fixed gross salary (₹)", "number", { min: 0.01 }],
  ["variable", "Target variable pay (₹)"],
  ["realization", "Expected payout (%)", "number", { max: 100 }],
  ["joiningBonus", "Joining bonus (₹)"],
  ["esops", "Equity grant (₹)"],
  ["vest", "First year vesting (%)", "number", { max: 100 }],
  ["city", "Location", "text"],
  ["arrangement", "Work arrangement", ["Office", "Hybrid", "Remote"]],
  ["rent", "Monthly rent (₹)"],
  ["commute", "Monthly commuting (₹)"],
  ["growth", "Career growth (0–10)", "number", rating],
  ["fit", "Work & location fit (0–10)", "number", rating],
  ["benefitScore", "Benefits (0–10)", "number", rating],
];

const factors = {
  cash: "Available cash",
  growth: "Career growth",
  fit: "Work fit",
  benefits: "Benefits",
};

function OfferForm({ values, change }) {
  const { offers, weights } = values;
  return (
    <>
      <div className="line">
        <h2>Offer details</h2>
        {offers.length === 2 ? (
          <button
            type="button"
            className="secondary"
            onClick={() =>
              change("offers", [...offers, { ...offers[1], name: "Offer C" }])
            }
          >
            <Plus />
            Third offer
          </button>
        ) : (
          <button
            type="button"
            className="secondary"
            onClick={() => change("offers", offers.slice(0, 2))}
          >
            <Minus />
            Remove third
          </button>
        )}
      </div>
      <p>
        Enter annual fixed cash before bonuses and equity. Rate each role from 0
        to 10 based on your priorities.
      </p>
      <div className={"offers count" + offers.length}>
        {offers.map((offer, i) => (
          <section key={i}>
            <h3>{offer.name}</h3>
            <Fields
              fields={fields}
              values={offer}
              change={(k, v) =>
                change(
                  "offers",
                  offers.map((o, j) => (j === i ? { ...o, [k]: v } : o)),
                )
              }
            />
          </section>
        ))}
      </div>
      <h3>
        Comparison weights ·{" "}
        {Object.values(weights)
          .reduce((s, v) => s + Number(v), 0)
          .toFixed(2)}
        % of 100%
      </h3>
      <Fields
        fields={Object.entries({
          cash: "Available cash",
          growth: "Growth",
          fit: "Work fit",
          benefits: "Benefits",
        }).map(([k, l]) => [k, l + " (%)", "number", { max: 100 }])}
        values={weights}
        change={(k, v) => change("weights", { ...weights, [k]: v })}
      />
    </>
  );
}

function reason(offers) {
  const [first, next] = [...offers].sort(
    (a, b) => Number(b.score) - Number(a.score),
  );
  const gap = Number(first.score) - Number(next.score);
  if (!gap)
    return "The top scores are equal. Adjust the weights to see what would change the ranking.";
  const gains = Object.keys(factors)
    .map((key) => [factors[key], first.points[key] - next.points[key]])
    .sort((a, b) => b[1] - a[1]);
  return (
    first.name +
    " leads " +
    next.name +
    " by " +
    gap.toFixed(2) +
    " points. " +
    gains[0][0] +
    " contributes the largest advantage (+" +
    gains[0][1].toFixed(2) +
    ")."
  );
}

function OfferResult({ result, values }) {
  const { offers, winners, sensitivity } = result;
  const labels = ["Factor", ...offers.map((o) => o.name)];
  const rows = {
    annual: "Recurring gross cash",
    first: "First-year gross cash",
    vested: "Assumed vested equity (non-cash)",
    firstNet: "First-year after tax",
    net: "Recurring after tax",
    available: "After annual rent & commute",
  };
  return (
    <>
      <div className="decision">
        <div>
          <span className="kicker">
            {winners.length > 1 ? "Tied" : "Highest weighted score"}
          </span>
          <h2>{winners.join(", ")}</h2>
          <p>{reason(offers)}</p>
        </div>
        <div>
          {offers.map((o) => (
            <div key={o.name}>
              <div className="line">
                <b>{o.name}</b>
                <b>{o.score} / 100</b>
              </div>
              <progress
                value={o.score}
                max={100}
                aria-label={o.name + " score"}
              />
            </div>
          ))}
        </div>
      </div>
      <h2>Annual financial comparison</h2>
      <Table
        labels={labels}
        rows={[
          [
            "Work location",
            ...values.offers.map((o) => o.city + " · " + o.arrangement),
          ],
          ...Object.entries(rows).map(([k, label]) => [
            label,
            ...offers.map((o) => money(o[k])),
          ]),
        ]}
      />
      <p>
        New regime tax on expected cash pay only. Equity is shown separately.
      </p>
      <h2>Weighted points</h2>
      <Table
        labels={labels}
        rows={[
          ...Object.entries(factors).map(([k, t]) => [
            t,
            ...offers.map((o) => o.points[k]),
          ]),
          ["Total / 100", ...offers.map((o) => o.score)],
        ]}
      />
      <p>
        Cash is scaled relative to the largest offer; ratings scale linearly
        from 0 to 10.
      </p>
      <h2>Sensitivity analysis</h2>
      <p>Available cash and score under alternate assumptions.</p>
      <Table
        labels={labels}
        rows={Object.entries({ Baseline: offers, ...sensitivity }).map(
          ([k, group]) => [
            k,
            ...group.map((r) => (
              <span
                className={
                  +r.score === Math.max(...group.map((o) => +o.score))
                    ? "best"
                    : ""
                }
              >
                {money(r.available)} · {r.score}
              </span>
            )),
          ],
        )}
      />
    </>
  );
}

export default function OfferComparator({ user }) {
  return (
    <Calculator
      user={user}
      title="Offer comparator"
      sub="Compare recurring cash, first-year compensation and career priorities."
      kind="offer"
      button="Compare offers"
      form={OfferForm}
      result={OfferResult}
      initial={{
        year: "2025-26",
        offers: [
          sample,
          {
            ...sample,
            name: "Offer B",
            fixed: 1700000,
            variable: 100000,
            city: "Mumbai",
            arrangement: "Office",
            rent: 38000,
            commute: 4500,
            growth: 9,
            fit: 6,
          },
        ],
        weights: { cash: 50, growth: 20, fit: 20, benefits: 10 },
      }}
    />
  );
}
