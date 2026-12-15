import { act } from "react";
import { createRoot } from "react-dom/client";
import { IncidentCard } from "../components/IncidentCard";
import { CandidateCard } from "../components/CandidateCard";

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

const incident = {
  incident_id: "INC-0001", priority: "UNKNOWN", completeness_pct: 0, scenario: "Unknown collapse",
  ambulance_id: "AMB-01", current_destination_id: null, location: { locality: "Goregaon" },
};

const candidate = {
  hospital_id: "H-05", name: "Synthetic Hospital E (Chembur)", locality: "Chembur", data_source: "PUBLIC",
  participating: false, is_current_destination: false, declared_capabilities: ["EMERGENCY_GENERAL", "BURNS_UNIT"],
  route: { eta_min_low: 4, eta_min_high: 7 }, evidence: { state: "UNKNOWN", age_min: null },
};

test("IncidentCard shows temporary ID, unknown priority, completeness and no destination", () => {
  const onSelect = jest.fn();
  render(<IncidentCard incident={incident} selected={false} onSelect={onSelect} />);
  const text = container.textContent;
  expect(text).toContain("INC-0001");
  expect(text).toContain("Priority unknown");
  expect(text).toContain("Info 0%");
  expect(text).toContain("No authorised destination");
  act(() => container.querySelector("button").click());
  expect(onSelect).toHaveBeenCalledWith("INC-0001");
});

test("CandidateCard shows ETA, declared capability, evidence label and age, never readiness or mint", () => {
  render(<ul><CandidateCard candidate={candidate} required={["BURNS_UNIT"]} /></ul>);
  const text = container.textContent;
  expect(text).toContain("4–7 min");
  expect(text).toContain("Burns unit");
  expect(text).toContain("Unknown");
  expect(text).toContain("Not evaluated");
  expect(text).toContain("Not on portal");
  expect(text.toLowerCase()).not.toMatch(/readiness|%|guarantee|bed reserved|available beds/);
  expect(container.innerHTML).not.toMatch(/mint/);
  expect(container.querySelector("button[disabled]")).toBeNull();
});
