import {
  store,
  sessionReceived,
  periodSelected,
  anchorSelected,
  customDatesSelected,
  notify,
} from "../store";
import { it, expect, afterEach } from "vitest";
import { render, screen, cleanup, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import CTC from "../pages/CTC";
import OfferComparator from "../pages/OfferComparator";
import { range, money, nextMonth } from "../services/format";
import { Progress } from "./UI";
afterEach(cleanup);
it("handles leap years, quarters and year rollover", () => {
  expect(range("Month", "2024-02-01")).toEqual(["2024-02-01", "2024-02-29"]);
  expect(range("Quarter", "2025-11-03")).toEqual(["2025-10-01", "2025-12-31"]);
  expect(nextMonth("2025-12-31", 1)).toBe("2026-01-01");
  expect(money("123456.78")).toBe("₹1,23,456.78");
});
it("caps the progress meter and marks over-budget spending", () => {
  render(<Progress value={130} warning={80} />);
  const el = screen.getByRole("progressbar");
  expect(el.value).toBe(100);
  expect(el.className).toBe("warning");
});
it("keeps salary assumptions explicit", () => {
  render(
    <MemoryRouter>
      <CTC />
    </MemoryRouter>,
  );
  expect(screen.getByLabelText("Employee PF (₹)").value).toBe("0");
  expect(screen.getByText("Calculate salary").disabled).toBe(false);
});
it("allows a third offer and reports total weights", () => {
  render(
    <MemoryRouter>
      <OfferComparator />
    </MemoryRouter>,
  );
  fireEvent.click(screen.getByText("Third offer"));
  expect(screen.getAllByLabelText("Offer name")).toHaveLength(3);
  fireEvent.change(screen.getByLabelText("Growth (%)"), {
    target: { value: "30" },
  });
  expect(screen.getByText(/110.00% of 100%/)).toBeTruthy();
});

it("keeps a temporary period across profile edits and clears it on sign-out", () => {
  const user = { id: 1, dashboard_range: "Year", notifications: true };
  store.dispatch(sessionReceived(user));
  expect(store.getState().period).toBe("Year");
  store.dispatch(periodSelected("Quarter"));
  store.dispatch(anchorSelected("2026-04-01"));
  store.dispatch(customDatesSelected(["2026-04-03", "2026-04-10"]));
  store.dispatch(sessionReceived({ ...user, first_name: "Test" }));
  expect(store.getState().period).toBe("Quarter");
  expect(store.getState().anchor).toBe("2026-04-01");
  store.dispatch(notify("Updated"));
  expect(store.getState().toast.text).toBe("Updated");
  store.dispatch(sessionReceived(null));
  expect(store.getState()).toMatchObject({
    user: null,
    period: "Month",
    anchor: null,
    customDates: null,
    toast: null,
  });
});
