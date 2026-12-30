import { useState } from "react";
import { Link } from "react-router-dom";
import { Heading, Action, Table, Loading } from "../components/UI";
import { RowActions } from "../components/Editor";
import api, { useData } from "../services/api";
import { money } from "../services/format";
export default function Scenarios({ user }) {
  const [refresh, set] = useState(0),
    [selection, choose] = useState([]),
    [results, show] = useState();
  const { data, error } = useData("/scenarios", refresh);
  if (!data) return <Loading error={error} />;
  const salaries = data.filter((r) => selection.includes(r.id));
  async function compare() {
    const rows = await Promise.all(
      salaries.map(async ({ name, inputs }) => {
        const { data } = await api.post("/calculate-ctc", inputs);
        return [
          name,
          inputs.year,
          inputs.regime,
          money(inputs.ctc),
          money(data.annualSalary),
          money(data.monthlyIncome),
          money(data.firstYear),
        ];
      }),
    );
    show(rows);
  }
  return (
    <>
      <Heading
        title="Saved scenarios"
        sub="Open any estimate to adjust its assumptions, or select salary scenarios to compare."
      >
        <Link className="button" to="/tools">
          Calculators
        </Link>
      </Heading>
      <div className="panel">
        <Table
          labels={["Scenario", "Calculator", "Compare", "Inputs", ""]}
          rows={data.map((r) => [
            r.name,
            r.kind.toUpperCase(),
            r.kind === "ctc" && r.inputs.year === "2025-26" && (
              <input
                type="checkbox"
                aria-label={"Compare " + r.name}
                checked={selection.includes(r.id)}
                onChange={(e) => {
                  show(null);
                  choose(
                    e.target.checked
                      ? [...selection, r.id]
                      : selection.filter((id) => id !== r.id),
                  );
                }}
              />
            ),
            r.inputs.year && r.inputs.year !== "2025-26" ? (
              <Link
                to={"/" + r.kind}
                state={{ inputs: { ...r.inputs, year: "2025-26" } }}
              >
                Reuse FY {r.inputs.year} inputs for FY 2025–26 →
              </Link>
            ) : (
              <Link to={"/" + r.kind} state={{ inputs: r.inputs }}>
                Open →
              </Link>
            ),
            !user.demo && (
              <RowActions
                remove={async () => {
                  await api.delete("/scenarios/" + r.id);
                  show(null);
                  set((x) => x + 1);
                }}
              />
            ),
          ])}
        />
        {salaries.length > 1 && <Action run={compare}>Compare salaries</Action>}
        {results && (
          <Table
            labels={[
              "Scenario",
              "FY",
              "Regime",
              "CTC",
              "Annual net",
              "Monthly net",
              "First year",
            ]}
            rows={results}
          />
        )}
      </div>
    </>
  );
}
