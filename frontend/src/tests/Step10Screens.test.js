import { act } from "react";
import { createRoot } from "react-dom/client";
import { SimulationDashboardView } from "../pages/SimulationDashboard";
import { OutcomeReconciliationView } from "../pages/OutcomeReconciliation";

jest.mock("../api/client", () => ({
  useApi: () => jest.fn(() => Promise.resolve({})),
  apiErrorMessage: (e) => String(e),
}));
jest.mock("../components/auth/AuthGate", () => ({
  useMe: () => ({ role: "DISPATCHER" }),
}));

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

test("SimulationDashboardView renders accessible comparison table, text summary, and Limitations panel", () => {
  const run = {
    seed: 42,
    scenario_count: 14,
    strategies: [
      {
        strategy: "B5",
        name: "B5 — Verify all",
        avoidable_mismatches: 2,
        communication_workload: 52,
        verification_request_count: 65,
        software_imposed_departure_delay_min: 0,
        unauthorised_destination_changes: 0,
        invalid_evidence_usage: 0,
        decision_changes: 4,
        time_to_care_proxy_min: 22.1,
        computation_latency_ms: 1.4,
        worst_case_outcome: "AVOIDABLE_MISMATCH (SCEN-03)",
      },
      {
        strategy: "PROPOSED",
        name: "PROPOSED — UERP 2.0",
        avoidable_mismatches: 2,
        communication_workload: 16,
        verification_request_count: 29,
        software_imposed_departure_delay_min: 0,
        unauthorised_destination_changes: 0,
        invalid_evidence_usage: 0,
        decision_changes: 5,
        time_to_care_proxy_min: 21.5,
        computation_latency_ms: 1.9,
        worst_case_outcome: "AVOIDABLE_MISMATCH (SCEN-03)",
      },
    ],
  };
  render(
    <SimulationDashboardView
      injectors={[{ id: "unknown_condition", description: "All unknown" }]}
      latestRun={run}
      limitations={["Synthetic data only.", "Not clinically validated."]}
      canRun
      onRun={() => {}}
      running={false}
    />
  );
  expect(container.querySelector("[data-testid=limitations-panel]").textContent).toContain("Not clinically validated");
  expect(container.querySelectorAll("thead th[scope=col]").length).toBeGreaterThanOrEqual(10);
  expect(container.querySelector("[data-testid=simulation-text-summary]").textContent).toContain("16 non-mandatory");
  expect(container.textContent.toLowerCase()).not.toMatch(/guaranteed|reserved|confirmed bed/);
});

test("OutcomeReconciliationView renders form and recorded reconciliation rows", () => {
  render(
    <OutcomeReconciliationView
      outcomes={[
        {
          incident_id: "INC-0001",
          outcome_source: "DISPATCHER_RECORDED",
          capability_mismatch: false,
          further_transfer: false,
          reconciliation: {
            reconciliation_status: "RECONCILED_AS_EXPECTED",
            mismatch: false,
            summary: "Handover proceeded as expected.",
          },
        },
      ]}
      incidents={[{ incident_id: "INC-0001", scenario: "Unknown condition" }]}
      canRecord
      onSubmit={() => {}}
      saving={false}
    />
  );
  expect(container.querySelector("[data-testid=outcome-form]")).not.toBeNull();
  expect(container.querySelector("[data-testid=outcome-row-INC-0001]").textContent).toContain("RECONCILED_AS_EXPECTED");
});
