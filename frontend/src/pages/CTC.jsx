import Calculator from "../components/Calculator";
import { ComparisonBars, Fields, Table } from "../components/UI";
import { money } from "../services/format";

function CTCForm(props) {
  return (
    <>
      <Fields
        {...props}
        fields={[
          [
            "regime",
            "Tax regime",
            [
              ["new", "New"],
              ["old", "Old"],
            ],
          ],
          ["ctc", "Annual recurring CTC (₹)", "number", { min: 0.01 }],
          ["variable", "Variable pay within CTC (₹)"],
          ["employerPF", "Employer contributions (₹)"],
          ["gratuity", "Gratuity provision (₹)"],
          ["employeePF", "Employee PF (₹)"],
          ["otherDeductions", "Other payroll deductions (₹)"],
          ["joiningBonus", "One-time joining bonus (₹)"],
        ]}
      />
      <details>
        <summary>Calculation assumptions</summary>
        <p>
          Enter annual amounts. Joining bonus is excluded from CTC; employer PF
          and gratuity are treated as exempt non-cash items.
        </p>
      </details>
    </>
  );
}

function CTCResult({ result: r, values: v }) {
  const rows = [
    ["Recurring CTC", v.ctc],
    ["Employer contributions", v.employerPF],
    ["Gratuity", v.gratuity],
    ["Fixed gross pay", r.fixed],
    ["Variable pay", v.variable],
    ["Gross salary", r.grossSalary],
    ["Employee PF", v.employeePF],
    ["Other deductions", v.otherDeductions],
    ["Estimated tax", r.tax],
    ["Take-home pay", r.annualSalary],
  ];
  return (
    <>
      <h2>Estimated monthly take-home · {money(r.monthlyIncome)}</h2>
      <ComparisonBars
        rows={[
          ["Gross cash", r.grossSalary],
          ["Take-home", r.annualSalary],
          ["Tax", r.tax],
        ]}
      />
      <Table
        labels={["Component", "Annual", "Monthly average"]}
        rows={rows.map(([label, value]) => [
          label,
          money(value),
          money(+value / 12),
        ])}
      />
      <p>
        First year including {money(v.joiningBonus)} joining bonus ·{" "}
        {money(r.firstYear)} take-home after {money(r.firstTax)} tax.
      </p>
    </>
  );
}

export default function CTC({ user }) {
  return (
    <Calculator
      user={user}
      title="CTC calculator"
      sub="Separate employer costs, cash salary and one-time compensation."
      kind="ctc"
      button="Calculate salary"
      form={CTCForm}
      result={CTCResult}
      initial={{
        year: "2025-26",
        regime: "new",
        ctc: 1200000,
        variable: 0,
        joiningBonus: 0,
        employerPF: 0,
        gratuity: 0,
        employeePF: 0,
        otherDeductions: 0,
      }}
    />
  );
}
