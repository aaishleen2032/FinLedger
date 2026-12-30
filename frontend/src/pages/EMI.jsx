import Calculator from "../components/Calculator";
import { ComparisonBars, Fields, Table } from "../components/UI";
import { money } from "../services/format";
function EMIForm(props) {
  return (
    <>
      <Fields
        {...props}
        fields={[
          ["principal", "Loan amount (₹)", "number", { min: 0.01 }],
          ["annualRate", "Annual interest (%)", "number", { max: 100 }],
          ["months", "Term in months", "number", { min: 1, max: 600, step: 1 }],
          [
            "scheduleType",
            "Amortization view",
            [
              [1, "Monthly"],
              [6, "Half-yearly"],
              [12, "Annual"],
            ],
          ],
          ["extra", "Extra each month (₹)"],
          ["lumpSum", "One-time prepayment (₹)"],
          [
            "lumpMonth",
            "Prepayment month",
            "number",
            { min: 1, step: 1, max: props.values.months },
          ],
        ]}
      />
      <p>
        Fixed rate, monthly reducing balance. Extra payments shorten the term.
      </p>
    </>
  );
}
function EMIResult({ result: r }) {
  return (
    <>
      <h2>Projected monthly EMI · {money(r.emi)}</h2>
      <p>
        Total repayment {money(r.totalPayment)} · Interest{" "}
        {money(r.totalInterest)} · Paid off in {r.months} months
      </p>
      <ComparisonBars
        rows={[
          ["Principal", r.totalPayment - r.totalInterest],
          ["Total interest", r.totalInterest],
        ]}
      />
      <h3>Amortization schedule</h3>
      <Table
        labels={[
          "Through month",
          "Paid",
          "Principal",
          "Interest",
          "Outstanding",
        ]}
        rows={r.schedule.map((row) => [
          row.label,
          ...[row.emiPaid, row.principal, row.interest, row.balance].map(money),
        ])}
      />
    </>
  );
}
export default function EMI({ user }) {
  return (
    <Calculator
      user={user}
      title="EMI calculator"
      sub="Project your instalments and test early repayment."
      kind="emi"
      button="Calculate EMI"
      form={EMIForm}
      result={EMIResult}
      initial={{
        principal: 500000,
        annualRate: 8.5,
        months: 36,
        scheduleType: 1,
        extra: 0,
        lumpSum: 0,
        lumpMonth: 1,
      }}
    />
  );
}
