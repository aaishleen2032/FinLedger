import { Link, useLocation } from "react-router-dom";
import {
  ArrowRight,
  ArrowUpRight,
  Bookmark,
  BriefcaseBusiness,
  Calculator,
  Landmark,
  ReceiptText,
} from "lucide-react";
import SavingsPreview from "../components/SavingsPreview";
import { Action } from "../components/UI";
import { useData } from "../services/api";

const tools = [
  [
    "CTC calculator",
    "Estimate your monthly take-home pay.",
    "/ctc",
    Calculator,
  ],
  ["Income tax", "Compare the old and new tax regimes.", "/tax", ReceiptText],
  [
    "EMI calculator",
    "See monthly payments and total interest.",
    "/emi",
    Landmark,
  ],
  [
    "Offer comparator",
    "Compare pay, living costs and benefits.",
    "/offer",
    BriefcaseBusiness,
  ],
];

function Intro({ auth }) {
  const { data, error } = useData("/demo/preview");
  const demo = data?.length > 1;
  const loading = !error && !data;
  return (
    <section className={"intro" + (!loading && !demo ? " solo" : "")}>
      <div className="introText">
        <h1>
          See where your <span>money goes.</span>
        </h1>
        <p>
          Track spending, set budgets and plan your next salary move. All in one
          personal finance dashboard.
        </p>
        <div className="actions">
          <Link className="button" to="/signup">
            Create account <ArrowRight />
          </Link>
          {demo && (
            <Action variant="secondary" run={() => auth("demo")}>
              Explore demo
            </Action>
          )}
        </div>
      </div>
      {demo && <SavingsPreview months={data} />}
      {loading && (
        <div
          className="sample pending"
          aria-label="Loading preview"
          role="status"
        />
      )}
    </section>
  );
}

export default function Home({ user, auth }) {
  const landing = useLocation().pathname === "/";
  const Title = landing ? "h2" : "h1";
  return (
    <>
      {landing && <Intro auth={auth} />}
      <section className="toolList">
        <div className="heading">
          <Title>Financial calculators</Title>
          {user && !user.demo && (
            <Link className="inline" to="/scenarios">
              <Bookmark />
              Saved scenarios
            </Link>
          )}
          {!user && <small>No sign-up required</small>}
        </div>
        <div className="features">
          {tools.map(([title, description, link, Icon]) => (
            <Link key={link} to={link} className="feature">
              <div className="line">
                <span className="toolIcon">
                  <Icon />
                </span>
                <ArrowUpRight />
              </div>
              <h3>{title}</h3>
              <p>{description}</p>
            </Link>
          ))}
        </div>
      </section>
    </>
  );
}
