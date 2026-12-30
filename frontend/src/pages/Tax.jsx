import Calculator from "../components/Calculator";
import { ComparisonBars, Fields, Table } from "../components/UI";
import { money } from "../services/format";

function TaxForm(props) {
  return (
    <>
      <Fields
        {...props}
        fields={[
          ["salary", "Annual gross salary (₹)"],
          ["otherIncome", "Ordinary interest (₹)"],
          ["deduction80C", "Eligible 80C (₹)"],
          ["deduction80D", "Health premium 80D (₹)"],
          ["nps", "Additional NPS 80CCD(1B) (₹)"],
        ]}
      />
      <details>
        <summary>Calculation assumptions</summary>
        <p>
          Old regime caps: ₹1,50,000 (80C), ₹25,000 (80D), and ₹50,000 (NPS).
        </p>
      </details>
    </>
  );
}

function TaxResult({ result }) {
  const rows = {
    standard: "Standard deduction",
    additional: "Other deductions applied",
    taxable: "Taxable income",
    slabTax: "Tax before relief",
    rebate: "Section 87A rebate",
    surcharge: "Surcharge before relief",
    relief: "Marginal relief",
    cess: "Health and education cess",
    total: "Estimated tax",
  };
  return (
    <>
      <h2>Regime comparison</h2>
      <ComparisonBars
        rows={[
          ["Old regime", result.old.total],
          ["New regime", result.new.total],
        ]}
      />
      <Table
        labels={["Annual calculation", "Old regime", "New regime"]}
        rows={Object.entries(rows).map(([k, label]) => [
          label,
          money(result.old[k]),
          money(result.new[k]),
        ])}
      />
      <p>
        {+result.saving === 0
          ? "Equal tax in both regimes"
          : (+result.new.total < +result.old.total ? "New" : "Old") +
            " regime is lower by " +
            money(result.saving)}
        . Taxable income and final tax are rounded to ₹10.
      </p>
    </>
  );
}

export default function Tax({ user }) {
  return (
    <Calculator
      user={user}
      title="Income tax calculator"
      kind="tax"
      sub="Compare old and new Indian tax regimes for the same income."
      button="Calculate tax"
      form={TaxForm}
      result={TaxResult}
      initial={{
        year: "2025-26",
        salary: 1500000,
        otherIncome: 0,
        deduction80C: 0,
        deduction80D: 0,
        nps: 0,
      }}
    />
  );
}
