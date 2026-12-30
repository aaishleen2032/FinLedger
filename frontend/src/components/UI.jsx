import { useEffect, useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { CheckCircle2, Inbox, X } from "lucide-react";
import { baseURL, message } from "../services/api";
import { money } from "../services/format";
import { dismiss } from "../store";

export function Heading({ title, sub, children }) {
  return (
    <div className="heading">
      <div>
        <h1>{title}</h1>
        {sub && <p>{sub}</p>}
      </div>
      <div className="actions">{children}</div>
    </div>
  );
}

export function Loading({ error }) {
  return error ? (
    <p role="alert">{error}</p>
  ) : (
    <div className="skeleton" role="status" aria-label="Loading">
      <span />
      <span />
      <span />
    </div>
  );
}

export function Empty({ children }) {
  return (
    <div className="empty">
      <Inbox />
      {children}
    </div>
  );
}

export function Modal({ title, close, children }) {
  const ref = useRef();
  useEffect(() => {
    const dlg = ref.current;
    dlg.showModal();
    return () => dlg.close();
  }, []);
  return (
    <dialog ref={ref} aria-label={title} onCancel={close}>
      <div className="line">
        <h2>{title}</h2>
        <button className="icon" aria-label="Close" onClick={close}>
          <X />
        </button>
      </div>
      {children}
    </dialog>
  );
}

export function Action({ run, children, variant = "", disabled = false }) {
  const [busy, set] = useState(false);
  const [error, fail] = useState("");
  async function handle() {
    set(true);
    fail("");
    try {
      await run();
    } catch (e) {
      fail(message(e));
    } finally {
      set(false);
    }
  }
  return (
    <>
      <button
        type="button"
        className={variant}
        onClick={handle}
        disabled={disabled || busy}
      >
        {busy ? "Working…" : children}
      </button>
      {error && <span role="alert">{error}</span>}
    </>
  );
}

export function Table({ labels, rows, empty = "No records yet." }) {
  return rows.length ? (
    <div className="table">
      <table>
        <thead>
          <tr>
            {labels.map((x, i) => (
              <th key={i}>{x}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {row.map((x, j) => (
                <td key={j}>{x}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <Empty>{empty}</Empty>
  );
}

export function Progress({ value, warning = 101 }) {
  return (
    <progress
      aria-label="Progress"
      className={Number(value) >= warning ? "warning" : ""}
      max="100"
      value={Math.min(100, Math.max(0, Number(value)))}
    />
  );
}

export function Fields({ fields, values, change }) {
  return (
    <div className="fields">
      {fields.map(([name, label, type = "number", options = {}]) => {
        const props = {
          name,
          required: true,
          value: values[name] ?? "",
          onChange: (e) => change(name, e.target.value),
          ...options,
        };
        return (
          <label key={name}>
            {label}
            {Array.isArray(type) ? (
              <select {...props}>
                {type.map((item) => {
                  const [v, t] = Array.isArray(item) ? item : [item, item];
                  return (
                    <option key={v} value={v}>
                      {t}
                    </option>
                  );
                })}
              </select>
            ) : (
              <input
                type={type}
                {...(type === "number" ? { min: 0, step: "0.01" } : {})}
                {...props}
              />
            )}
          </label>
        );
      })}
    </div>
  );
}

export function Avatar() {
  const user = useSelector((s) => s.user);
  if (!user) return null;
  const initials = [user.first_name, user.last_name]
    .filter(Boolean)
    .map((n) => n[0])
    .join("")
    .toUpperCase();
  return user.avatar_version ? (
    <img
      alt=""
      className="avatar"
      src={baseURL + "/auth/avatar?v=" + user.avatar_version}
    />
  ) : (
    <span aria-hidden="true" className="avatar">
      {initials}
    </span>
  );
}

export function ComparisonBars({ rows }) {
  const scale = Math.max(1, ...rows.map(([, n]) => Math.abs(Number(n))));
  return (
    <div className="comparisonBars">
      {rows.map(([label, value]) => (
        <div key={label}>
          <div className="line">
            <span>{label}</span>
            <strong>{money(value)}</strong>
          </div>
          <progress
            aria-label={label}
            max={scale}
            value={Math.abs(Number(value))}
          />
        </div>
      ))}
    </div>
  );
}

export function Toast() {
  const toast = useSelector((s) => s.toast);
  const dispatch = useDispatch();
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => dispatch(dismiss()), 3200);
    return () => clearTimeout(timer);
  }, [toast, dispatch]);
  return toast ? (
    <div className="toast" role="status">
      <CheckCircle2 />
      {toast.text}
      <button
        className="icon"
        aria-label="Dismiss"
        onClick={() => dispatch(dismiss())}
      >
        <X />
      </button>
    </div>
  ) : null;
}
