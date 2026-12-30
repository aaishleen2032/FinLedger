import { Link, NavLink, useLocation } from "react-router-dom";
import { useEffect, useRef, useState } from "react";
import { useSelector } from "react-redux";
import {
  ChevronDown,
  LogOut,
  Menu,
  X,
  UserRound,
  Landmark,
} from "lucide-react";
import api, { message } from "../services/api";
import { Avatar } from "./UI";

const pages = [
  ["/dashboard", "Overview"],
  ["/transactions", "Transactions"],
  ["/budgets", "Budgets"],
  ["/goals", "Goals"],
  ["/tools", "Calculators"],
];
const publicPages = [
  ["/", "Home"],
  ["/tools", "Calculators"],
  ["/growth", "SIP & Growth"],
];
const tools = ["/offer", "/tax", "/emi", "/growth", "/ctc", "/scenarios"];

export default function Navbar() {
  const user = useSelector((s) => s.user);
  const { pathname } = useLocation();
  const [open, setOpen] = useState(null);
  const [error, fail] = useState("");
  const header = useRef(null);
  const trigger = useRef(null);

  function toggle(event, which) {
    trigger.current = event.currentTarget;
    setOpen(open === which ? null : which);
  }
  useEffect(() => {
    if (!open) return;
    function close(event) {
      if (!header.current?.contains(event.target)) setOpen(null);
    }
    function escape(event) {
      if (event.key === "Escape") {
        setOpen(null);
        trigger.current?.focus();
      }
    }
    document.addEventListener("pointerdown", close);
    document.addEventListener("focusin", close);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", close);
      document.removeEventListener("focusin", close);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);

  async function logout() {
    try {
      await api.post("/auth/logout");
      window.location.replace("/");
    } catch (e) {
      fail(message(e));
    }
  }

  return (
    <header
      className="top"
      ref={header}
      onClick={(event) => {
        if (event.target.closest("a")) setOpen(null);
      }}
    >
      <div className="topInner">
        <Link className="brand" to="/" aria-label="FinLedger">
          <img width="32" height="32" src="/favicon.svg" alt="" />
          FinLedger
        </Link>
        <button
          className="icon menuToggle"
          aria-expanded={open === "nav"}
          aria-controls="primary-nav"
          aria-label={open === "nav" ? "Close menu" : "Open menu"}
          onClick={(e) => toggle(e, "nav")}
        >
          {open === "nav" ? <X /> : <Menu />}
        </button>
        <nav
          id="primary-nav"
          className={open === "nav" ? "links open" : "links"}
          aria-label="Main"
        >
          {(user ? pages : publicPages).map(([to, title]) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                isActive ||
                (to === "/tools" &&
                  tools.includes(pathname) &&
                  (user || pathname !== "/growth"))
                  ? "active"
                  : ""
              }
            >
              {title}
            </NavLink>
          ))}
        </nav>
        {user ? (
          <div className="accountMenu">
            <button
              className="accountToggle plain"
              aria-label="Account menu"
              aria-expanded={open === "account"}
              onClick={(e) => toggle(e, "account")}
            >
              <Avatar />
              <ChevronDown />
            </button>
            {open === "account" && (
              <div className="dropdown">
                <strong>{user.name}</strong>
                <Link to="/profile">
                  <UserRound />
                  My Profile
                </Link>
                <Link to="/accounts">
                  <Landmark />
                  Other records
                </Link>
                <button className="plain" onClick={logout}>
                  <LogOut />
                  {user.demo ? "Exit demo" : "Log out"}
                </button>
                {error && <p role="alert">{error}</p>}
              </div>
            )}
          </div>
        ) : (
          <div className="actions">
            <Link className="plain" to="/login">
              Log in
            </Link>
            <Link className="button" to="/signup">
              Sign up
            </Link>
          </div>
        )}
      </div>
    </header>
  );
}
