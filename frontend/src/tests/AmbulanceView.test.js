import { act } from "react";
import { createRoot } from "react-dom/client";
import { AmbulanceView } from "../components/AmbulanceView";
import { ResponseSummary } from "../components/ResponseSummary";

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

const full = {
  ambulance_id: "AMB-07",
  incident: { incident_id: "INC-0007", priority: "P1", locality: "Kurla", capability_requirements: ["CATH_LAB"] },
  destination: { hospital_id: "H-01", name: "Synthetic Hospital A (Parel)", locality: "Parel", participating: true },
  route: { eta_min_low: 12, eta_min_high: 19, method: "STORED_STRAIGHT_LINE_ESTIMATE" },
  reception: { state: "ACKNOWLEDGED", response_type: "ACK_LIMITED", limitations: ["No neurosurgeon until 22:00"] },
  restrictions: [{ version: 1, scope: "CT scanner out of service" }],
  updates: [{ type: "ACK_LIMITED", hospital_id: "H-01", version: 1, received_at: "2026-01-01T10:00:00Z", text: "Hospital acknowledged reception with limitations" }],
};
const CONTROLS = "input, select, textarea, button, form, [contenteditable='true']";

test("ambulance view renders no form controls in any state", () => {
  for (const [data, connectivity, age] of [[full, "online", null], [full, "offline", 4], [{ ...full, incident: null }, "reconnecting", null], [undefined, "online", null]]) {
    render(<AmbulanceView ambulanceId="AMB-07" data={data} connectivity={connectivity} cachedAge={age} />);
    expect(container.querySelectorAll(CONTROLS)).toHaveLength(0);
    expect(container.textContent.toLowerCase()).not.toMatch(/reserved|guarantee/);
  }
});

test("ambulance view shows destination, ETA and reception with evidence badge", () => {
  render(<AmbulanceView ambulanceId="AMB-07" data={full} connectivity="online" cachedAge={null} />);
  expect(container.querySelector("[data-testid=amb-destination-name]").textContent).toContain("Synthetic Hospital A");
  expect(container.querySelector("[data-testid=amb-eta]").textContent).toBe("12–19 min");
  expect(container.querySelector("[data-testid=evidence-badge-acknowledged]")).not.toBeNull();
  expect(container.querySelector("[data-testid=connectivity-badge]").dataset.status).toBe("online");
});

test("offline view labels reception as CACHED with its age, never as current", () => {
  render(<AmbulanceView ambulanceId="AMB-07" data={full} connectivity="offline" cachedAge={4} />);
  expect(container.querySelector("[data-testid=evidence-badge-acknowledged]")).toBeNull();
  const cached = container.querySelector("[data-testid=amb-reception] [data-testid=evidence-badge-cached]");
  expect(cached.textContent).toContain("age 4 min");
  expect(container.querySelector("[data-testid=amb-cached-badge]").textContent).toContain("age 4 min");
  expect(container.querySelector("[data-testid=connectivity-badge]").textContent).toBe("Offline");
});

test("revoked response is labelled revoked with its version", () => {
  const r = { ack_id: "A", response_type: "ACK", status: "REVOKED", version: 1, revoked_at_version: 2, limitations: [], evidence_source: "PORTAL", state: "REVOKED" };
  render(<ResponseSummary response={r} id="resp" />);
  expect(container.querySelector("[data-testid=evidence-badge-revoked]")).not.toBeNull();
  expect(container.textContent).toContain("revoked at v2");
});
