import { useState } from "react";
import { Link } from "react-router-dom";
import { message } from "../services/api";
export default function Login({ auth, signup = false }) {
  const [busy, set] = useState(false),
    [error, fail] = useState("");
  async function submit(e) {
    e.preventDefault();
    set(true);
    fail("");
    try {
      await auth(
        signup ? "signup" : "login",
        Object.fromEntries(new FormData(e.target)),
      );
    } catch (err) {
      fail(message(err));
    } finally {
      set(false);
    }
  }
  return (
    <section className="panel auth">
      <h1>{signup ? "Create your account" : "Welcome back"}</h1>
      <p>
        {signup
          ? "Start tracking your finances in INR."
          : "Log in to your FinLedger workspace."}
      </p>
      <form onSubmit={submit}>
        {signup && (
          <label>
            First name
            <input
              required
              maxLength="80"
              autoComplete="given-name"
              name="first_name"
            />
          </label>
        )}
        <label>
          Email
          <input type="email" required name="email" autoComplete="email" />
        </label>
        <label>
          Password
          <input
            type="password"
            required
            name="password"
            minLength={signup ? 12 : 1}
            autoComplete={signup ? "new-password" : "current-password"}
          />
        </label>
        {signup && <small>At least 12 characters.</small>}
        {error && <span role="alert">{error}</span>}
        <button disabled={busy}>
          {busy ? "Please wait…" : signup ? "Create account" : "Log in"}
        </button>
      </form>
      <p>
        {signup ? "Already registered?" : "New here?"}{" "}
        <Link to={signup ? "/login" : "/signup"}>
          {signup ? "Log in" : "Sign up"}
        </Link>
      </p>
    </section>
  );
}
