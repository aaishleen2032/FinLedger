import { useState, useEffect, useRef } from "react";
import { Link, useLocation } from "react-router-dom";
import { Bookmark, ArrowLeft } from "lucide-react";
import { Heading, Action, Modal } from "./UI";
import api, { message } from "../services/api";

export function Scope() {
  return (
    <small className="note">
      Estimates for Indian residents under 60 (salary and ordinary interest, FY
      2025–26).
    </small>
  );
}
export default function Calculator({
  title,
  sub,
  kind,
  user,
  initial,
  form: Form,
  result: Result,
  button,
}) {
  const { state } = useLocation();
  const output = useRef();
  const [values, set] = useState({ ...initial, ...state?.inputs });
  const [result, show] = useState(),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [saving, save] = useState(false),
    [name, rename] = useState(""),
    [saved, done] = useState(false);
  useEffect(() => {
    if (result) output.current?.scrollIntoView({ block: "start" });
  }, [result]);
  function change(key, value) {
    set({ ...values, [key]: value });
    show(null);
    done(false);
    fail("");
  }
  const inputs =
    kind === "emi" ? { ...values, scheduleType: +values.scheduleType } : values;
  async function calculate(e) {
    e.preventDefault();
    wait(true);
    fail("");
    try {
      const { data } = await api.post(
        kind === "offer" ? "/compare-offers" : "/calculate-" + kind,
        inputs,
      );
      show(data);
    } catch (err) {
      fail(message(err));
    } finally {
      wait(false);
    }
  }
  return (
    <div className="tool">
      <Link className="inline back" to="/tools">
        <ArrowLeft />
        Finance tools
      </Link>
      <Heading title={title} sub={sub}>
        {initial.year && <span className="chip">FY 2025–26 · India</span>}
      </Heading>
      <form onSubmit={calculate} className="panel">
        <fieldset disabled={busy}>
          <Form values={values} change={change} />
        </fieldset>
        {error && <span role="alert">{error}</span>}
        <div className="actions">
          <button disabled={busy}>{busy ? "Calculating…" : button}</button>
          {result &&
            (user && !user.demo ? (
              <button
                className="secondary"
                type="button"
                onClick={() => save(true)}
              >
                <Bookmark />
                Save scenario
              </button>
            ) : user ? (
              <small>Demo is read-only</small>
            ) : (
              <Link to="/login">Log in to save</Link>
            ))}
          {saved && <Link to="/scenarios">View saved scenarios</Link>}
        </div>
      </form>
      {result && (
        <div
          ref={output}
          style={{ scrollMarginTop: 90 }}
          className={"panel results " + kind}
          aria-live="polite"
        >
          <Result result={result} values={values} />
        </div>
      )}
      {kind !== "emi" && kind !== "growth" && <Scope />}
      {saving && (
        <Modal title="Save scenario" close={() => save(false)}>
          <label>
            Scenario name
            <input
              value={name}
              maxLength={80}
              onChange={(e) => rename(e.target.value)}
            />
          </label>
          <Action
            disabled={!name.trim()}
            run={async () => {
              await api.post("/scenarios", { inputs, name, kind });
              done(true);
              save(false);
            }}
          >
            Save
          </Action>
        </Modal>
      )}
    </div>
  );
}
