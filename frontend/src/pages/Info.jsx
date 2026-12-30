import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";

export function Missing() {
  return (
    <section className="info">
      <small>404</small>
      <h1>Page not found</h1>
      <p>Check the address or return to FinLedger.</p>
      <Link className="button" to="/">
        <ArrowLeft />
        Back home
      </Link>
    </section>
  );
}
