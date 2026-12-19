import { act } from "react";
import { createRoot } from "react-dom/client";
import { InspectorCard } from "../components/InspectorCard";
import { RequestActions } from "../components/RequestActions";

const mockRun = jest.fn(() => Promise.resolve(true));
jest.mock("../hooks/usePortalAction", () => ({
  usePortalAction: () => ({ run: mockRun, busy: null }),
}));

let container;
let root;
beforeEach(() => {
  mockRun.mockClear();
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});
afterEach(() => {
  act(() => root.unmount());
  container.remove();
});
const render = (el) => act(() => root.render(el));

const makeEntry = (overrides = {}) => ({
  hospital_id: "H-01",
  name: "Synthetic Hospital A (Parel)",
  locality: "Parel",
  participating: true,
  display_state: "ACKNOWLEDGED",
  decision_state: "ACKNOWLEDGED",
  label: "Acknowledged",
  rule_id: "E-REC-7",
  basis: "reception",
  explanation: "Reception acknowledged by hospital for incident INC-0002 (v1, via hospital portal).",
  source: "PORTAL",
  version: 1,
  verified_at: "2026-01-01T10:00:00Z",
  age_min: 1,
  incident_scope: "INC-0002",
  arrival_window: { earliest_at: "2026-01-01T10:10:00Z", latest_at: "2026-01-01T10:20:00Z" },
  arrival_window_covered: true,
  valid_until: "2026-01-01T11:00:00Z",
  expired: false,
  revoked: null,
  limitations: [],
  conflicts: [],
  dimensions: {
    capability: { state: "REPORTED", rule_id: "E-CAP-1", explanation: "Declares cath lab in the synthetic registry." },
    reception: { state: "ACKNOWLEDGED", rule_id: "E-REC-7", explanation: "Reception acknowledged by hospital." },
    temporal: { state: "ACKNOWLEDGED", rule_id: "E-TMP-5", explanation: "Covers expected arrival." },
    integrity: { state: "REPORTED", rule_id: "E-INT-3", explanation: "Version chain consistent." },
  },
  ...overrides,
});

test("InspectorCard displays all four dimensions separately with rule ids and no guarantee wording", () => {
  render(<ul><InspectorCard e={makeEntry()} focused /></ul>);
  for (const dim of ["capability", "reception", "temporal", "integrity"]) {
    expect(container.querySelector(`[data-testid=dim-${dim}-H-01]`)).not.toBeNull();
  }
  expect(container.querySelector("[data-testid=inspector-explanation-H-01]").textContent).toContain("rule E-REC-7");
  expect(container.textContent.toLowerCase()).not.toMatch(/guaranteed|reserved|confirmed bed/);
});

test("InspectorCard distinguishes EXPIRED, CONFLICTING, REVOKED and uncovered arrival window", () => {
  const uncovered = makeEntry({ display_state: "ACKNOWLEDGED", decision_state: "REPORTED", arrival_window_covered: false });
  render(<ul><InspectorCard e={uncovered} /></ul>);
  expect(container.querySelector("[data-testid=inspector-overall-H-01]").textContent).toContain("arrival window not covered");
  expect(container.querySelector("[data-testid=inspector-coverage-H-01]").textContent).toContain("Not covered");

  const expired = makeEntry({ display_state: "EXPIRED", decision_state: "EXPIRED", expired: true, rule_id: "E-REC-4" });
  render(<ul><InspectorCard e={expired} /></ul>);
  expect(container.querySelector("[data-testid=inspector-overall-H-01]").dataset.state).toBe("EXPIRED");
  expect(container.querySelector("[data-testid=inspector-expiry-H-01]").textContent).toContain("Expired at");

  const conflicting = makeEntry({ display_state: "CONFLICTING", decision_state: "CONFLICTING", rule_id: "E-REC-6", conflicts: ["Restriction v1 disagrees."] });
  render(<ul><InspectorCard e={conflicting} /></ul>);
  expect(container.querySelector("[data-testid=inspector-overall-H-01]").dataset.state).toBe("CONFLICTING");
  expect(container.querySelector("[data-testid=inspector-conflicts-H-01]").textContent).toContain("Restriction v1 disagrees.");

  const revoked = makeEntry({ display_state: "REVOKED", decision_state: "REVOKED", rule_id: "E-REC-2", revoked: { at_version: 2, reason: "ED diverted" } });
  render(<ul><InspectorCard e={revoked} /></ul>);
  expect(container.querySelector("[data-testid=inspector-overall-H-01]").dataset.state).toBe("REVOKED");
  expect(container.querySelector("[data-testid=inspector-revoked-H-01]").textContent).toContain("Revoked at v2 · ED diverted");
});

test("RequestActions lets coordinator choose 2 min short validity and sends valid_minutes", () => {
  const req = { incident_id: "INC-0002", hospital_id: "H-01", response_version: 0, latest_response: null };
  render(<RequestActions request={req} />);
  const select = container.querySelector("[data-testid=validity-select-INC-0002]");
  expect(select).not.toBeNull();
  expect(select.value).toBe("60");
  act(() => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
    setter.call(select, "2");
    select.dispatchEvent(new Event("change", { bubbles: true }));
  });
  expect(select.value).toBe("2");
  act(() => {
    container.querySelector("[data-testid=ack-button-INC-0002]").click();
  });
  expect(mockRun).toHaveBeenCalledTimes(1);
  const [, path, body] = mockRun.mock.calls[0];
  expect(path).toBe("/acknowledgements");
  expect(body.valid_minutes).toBe(2);
  expect(body.response_type).toBe("ACK");
});
