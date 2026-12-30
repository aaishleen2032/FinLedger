import Calculator from "../components/Calculator";
import { Fields } from "../components/UI";
import { money } from "../services/format";
function Form(props) {
  return (
    <>
      <Fields
        {...props}
        fields={[
          ["initial", "Starting value (₹)"],
          ["monthly", "Monthly SIP (₹)"],
          ["rate", "Assumed annual return (%)", "number", { max: 100 }],
          ["years", "Years", "number", { min: 1, max: 50, step: 1 }],
        ]}
      />
      <p>
        Constant return compounded monthly, excluding taxes, fees, and
        inflation.
      </p>
    </>
  );
}
function Result({ result }) {
  return (
    <>
      <h2>Hypothetical value · {money(result.value)}</h2>
      <p>
        Contributed {money(result.invested)} · Projected growth{" "}
        {money(result.gain)}
      </p>
    </>
  );
}
export default function Growth({ user }) {
  return (
    <Calculator
      user={user}
      title="SIP & compound growth"
      sub="Explore a lump sum, monthly contributions or both."
      kind="growth"
      button="Calculate growth"
      form={Form}
      result={Result}
      initial={{ initial: 10000, monthly: 5000, rate: 6, years: 10 }}
    />
  );
}
