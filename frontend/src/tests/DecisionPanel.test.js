import { act } from "react";
import { createRoot } from "react-dom/client";
import { DecisionPanelView } from "../components/DecisionPanel";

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

const incident = { incident_id: "INC-0002", current_destination_id: "H-02" };
const candidates = [
  { hospital_id: "H-02", name: "Synthetic Hospital B", route: { eta_min_low: 17, eta_min_high: 25 } },
  { hospital_id: "H-03", name: "Synthetic Hospital C", route: { eta_min_low: 20, eta_min_high: 30 } },
];

const proposedData = {
  stability: {
    state: "REASSESSMENT_PROPOSED",
    reason: "Route ETA worsened. Reassessment proposed to H-03. Destination does not change automatically.",
  },
  proposals: [
    {
      proposal_id: "PROP-123",
      trigger: "ETA_WORSENED",
      candidate_hospital_id: "H-03",
      status: "PENDING",
      consequences: {
        candidate_hospital_name: "Synthetic Hospital C",
        trigger_summary: "Route ETA worsened by +12 min.",
        eta_delta_min: -5,
        evidence_delta: "UNKNOWN -> ACKNOWLEDGED",
        pre_alert_resend_needed: true,
        previous_hospital_notice_needed: true,
      },
    },
  ],
};

test("DecisionPanel shows proposal consequences and Accept/Decline buttons before confirming", () => {
  const onAccept = jest.fn();
  const onDecline = jest.fn();
  render(
    <DecisionPanelView
      incident={incident}
      data={proposedData}
      candidates={candidates}
      canDecide
      busy={null}
      onAcceptProposal={onAccept}
      onDeclineProposal={onDecline}
      onManualDecision={() => {}}
      onEscalate={() => {}}
      onSimulateDisruption={() => {}}
    />
  );
  expect(container.querySelector("[data-testid=stability-state-badge]").dataset.state).toBe("REASSESSMENT_PROPOSED");
  expect(container.querySelector("[data-testid=proposal-eta-delta]").textContent).toBe("-5 min");
  expect(container.querySelector("[data-testid=proposal-evidence-delta]").textContent).toBe("UNKNOWN -> ACKNOWLEDGED");
  expect(container.textContent.toLowerCase()).not.toMatch(/guaranteed|reserved|confirmed bed/);

  act(() => {
    container.querySelector("[data-testid=proposal-decline-PROP-123]").click();
  });
  expect(onDecline).toHaveBeenCalledTimes(1);

  act(() => {
    container.querySelector("[data-testid=proposal-accept-PROP-123]").click();
  });
  expect(onAccept).toHaveBeenCalledTimes(1);
});
