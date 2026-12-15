import { act } from "react";
import { createRoot } from "react-dom/client";
import { EvidenceBadge, EVIDENCE_STATES } from "../components/EvidenceBadge";

const EXPECTED = {
  UNKNOWN: "Unknown",
  REPORTED: "Reported (unverified)",
  ACKNOWLEDGED: "Acknowledged",
  EXPIRED: "Expired",
  CONFLICTING: "Conflicting",
  REVOKED: "Revoked",
  CACHED: "Cached",
};

let container;
let root;

beforeEach(() => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
});

const render = (el) => act(() => root.render(el));

test("all seven states are defined", () => {
  expect(Object.keys(EVIDENCE_STATES).sort()).toEqual(Object.keys(EXPECTED).sort());
});

test.each(Object.entries(EXPECTED))("%s shows its text label and a glyph", (state, label) => {
  render(<EvidenceBadge state={state} />);
  const badge = container.querySelector(`[data-state="${state}"]`);
  expect(badge).not.toBeNull();
  expect(badge.textContent).toContain(label);
  const glyph = badge.querySelector("svg");
  expect(glyph).not.toBeNull();
  expect(glyph.getAttribute("aria-hidden")).toBe("true");
});

test("ACKNOWLEDGED shows limits detail", () => {
  render(<EvidenceBadge state="ACKNOWLEDGED" detail="1 limitation" />);
  expect(container.textContent).toBe("Acknowledged · 1 limitation");
});

test("CACHED always shows an age", () => {
  render(<EvidenceBadge state="CACHED" />);
  expect(container.textContent).toBe("Cached · age unknown");
  render(<EvidenceBadge state="CACHED" detail="age 6 min" />);
  expect(container.textContent).toBe("Cached · age 6 min");
});

test("no state uses mint", () => {
  Object.values(EVIDENCE_STATES).forEach((s) => expect(s.cls).not.toMatch(/mint/));
});

test("each state has a unique fill/border combination (distinguishable without hue)", () => {
  const combos = Object.values(EVIDENCE_STATES).map((s) => s.cls);
  expect(new Set(combos).size).toBe(combos.length);
});

test("unrecognised state falls back to UNKNOWN", () => {
  render(<EvidenceBadge state="AVAILABLE" />);
  expect(container.querySelector("[data-state]").getAttribute("data-state")).toBe("UNKNOWN");
});
