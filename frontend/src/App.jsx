import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  useLocation,
} from "react-router-dom";
import { useSelector, useDispatch } from "react-redux";
import { useEffect, useState, lazy, Suspense } from "react";
import api, { message } from "./services/api";
import { sessionReceived } from "./store";
import Navbar from "./components/Navbar";
import Home from "./pages/Home";
import Login from "./pages/Login";
import Profile from "./pages/Profile";
import CTC from "./pages/CTC";
import EMI from "./pages/EMI";
import Tax from "./pages/Tax";
import Growth from "./pages/Growth";
import OfferComparator from "./pages/OfferComparator";
import Records from "./pages/Records";
import Transactions from "./pages/Transactions";
import Scenarios from "./pages/Scenarios";
import { Missing } from "./pages/Info";
import { Loading, Toast } from "./components/UI";
const Dashboard = lazy(() => import("./pages/Dashboard"));
const titles = {
  dashboard: "Overview",
  tools: "Calculators",
  offer: "Offer comparator",
  ctc: "CTC calculator",
  emi: "EMI calculator",
  growth: "SIP & compound growth",
  tax: "Income tax",
  rules: "Recurring",
  scenarios: "Saved scenarios",
  profile: "My Profile",
  signup: "Sign up",
  login: "Log in",
};
const records = [
  "accounts",
  "budgets",
  "rules",
  "goals",
  "loans",
  "investments",
];
function Workspace() {
  const dispatch = useDispatch();
  const user = useSelector((s) => s.user),
    loading = useSelector((s) => s.loading);
  const [error, setError] = useState("");
  const { pathname } = useLocation();
  useEffect(() => {
    const lost = () => dispatch(sessionReceived(null));
    window.addEventListener("signedout", lost);
    let live = true;
    api
      .get("/auth/session")
      .then((r) => {
        if (live) dispatch(sessionReceived(r.data));
      })
      .catch((e) => {
        if (live) {
          lost();
          if (e.response?.status !== 401) setError(message(e));
        }
      });
    return () => {
      live = false;
      window.removeEventListener("signedout", lost);
    };
  }, [dispatch]);
  useEffect(() => {
    const system = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => {
      const choice = user?.appearance || "system";
      document.documentElement.dataset.theme =
        choice === "system" ? (system.matches ? "dark" : "light") : choice;
    };
    apply();
    system.addEventListener("change", apply);
    return () => system.removeEventListener("change", apply);
  }, [user?.appearance]);
  useEffect(() => {
    window.scrollTo(0, 0);
    const slug = pathname.slice(1);
    const title =
      titles[slug] ||
      ([...records, "transactions"].includes(slug)
        ? slug[0].toUpperCase() + slug.slice(1)
        : "Page not found");
    document.title = slug
      ? title + " · FinLedger"
      : "FinLedger — Personal Finance Dashboard";
  }, [pathname]);
  if (loading) return <Loading />;
  const auth = async (action, body) => {
    const { data } = await api.post("/auth/" + action, body);
    dispatch(sessionReceived(data));
    setError("");
  };
  const home = <Home user={user} auth={auth} />;
  const protectedPage = (page) =>
    user ? page : <Navigate to="/login" replace />;
  return (
    <div className={user ? "workspace" : "public"}>
      <Navbar key={"nav-" + (user?.id || "public")} />
      <main key={user?.id || "public"}>
        {error && <p role="alert">{error}</p>}
        <Suspense fallback={<Loading />}>
          <Routes>
            <Route
              path="/"
              element={user ? <Navigate to="/dashboard" replace /> : home}
            />
            <Route path="/tools" element={home} />
            {Object.entries({
              ctc: CTC,
              tax: Tax,
              emi: EMI,
              offer: OfferComparator,
              growth: Growth,
            }).map(([path, Page]) => (
              <Route
                key={path}
                path={"/" + path}
                element={<Page user={user} />}
              />
            ))}
            <Route
              path="/login"
              element={
                user ? (
                  <Navigate replace to="/dashboard" />
                ) : (
                  <Login auth={auth} />
                )
              }
            />
            <Route
              path="/signup"
              element={
                user ? (
                  <Navigate replace to="/dashboard" />
                ) : (
                  <Login auth={auth} signup />
                )
              }
            />
            <Route
              path="/dashboard"
              element={protectedPage(<Dashboard user={user} />)}
            />
            <Route
              path="/transactions"
              element={protectedPage(<Transactions user={user} />)}
            />
            <Route
              path="/settings"
              element={<Navigate to="/profile" replace />}
            />
            <Route
              path="/profile"
              element={protectedPage(<Profile user={user} />)}
            />
            <Route
              path="/scenarios"
              element={protectedPage(<Scenarios user={user} />)}
            />
            {records.map((path) => (
              <Route
                key={path}
                path={"/" + path}
                element={protectedPage(
                  <Records key={path} page={path} user={user} />,
                )}
              />
            ))}
            <Route path="*" element={<Missing />} />
          </Routes>
        </Suspense>
      </main>
      <footer className="siteFooter">
        <span>Made by Aaishleen Sinha</span>
        <nav aria-label="Author links">
          <a
            href="https://github.com/aaishleen2032/"
            target="_blank"
            rel="noreferrer"
          >
            GitHub
          </a>
          <a
            href="https://www.linkedin.com/in/aaishleensinha/"
            target="_blank"
            rel="noreferrer"
          >
            LinkedIn
          </a>
          <a href="mailto:aaishleensinha2032@gmail.com">
            aaishleensinha2032@gmail.com
          </a>
        </nav>
      </footer>
      <Toast />
    </div>
  );
}
export default function App() {
  return (
    <BrowserRouter>
      <Workspace />
    </BrowserRouter>
  );
}
