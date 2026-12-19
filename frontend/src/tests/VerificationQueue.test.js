import { act } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { VerificationQueueView } from "../components/VerificationQueue";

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
const render = (el) =>
  act(() =>
    root.render(<QueryClientProvider client={new QueryClient()}>{el}</QueryClientProvider>)
  );

const sampleData = {
  broad_set: false,
  broad_set_note: null,
  no_participating_hospitals: false,
  abstain: null,
  communication_workload: 2,
  response_versions: { "H-01": 0, "H-02": 0, "H-03": 0 },
  mandatory_pre_alert: {
    hospital_id: "H-01",
    hospital_name: "Synthetic Hospital A (Parel)",
    participating: true,
    eta_min: 10,
    output: "MANDATORY_PRE_ALERT",
    rule_id: "R1",
    mandatory: true,
    reason: "Mandatory pre-alert to destination H-01 is always sent outside selective verification ranking (SI-8).",
  },
  queue: [
    {
      hospital_id: "H-01",
      hospital_name: "Synthetic Hospital A (Parel)",
      participating: true,
      is_destination: true,
      eta_min: 10,
      display_state: "UNKNOWN",
      output: "VERIFY_FIRST",
      rule_id: "R3",
      reason: "Destination H-01 reception evidence is UNKNOWN. Verify destination first; departure never waits (SI-2).",
    },
    {
      hospital_id: "H-02",
      hospital_name: "Synthetic Hospital B (Dadar)",
      participating: true,
      is_destination: false,
      eta_min: 14,
      display_state: "REPORTED",
      output: "OPTIONAL_FOLLOW_UP",
      rule_id: "R4",
      reason: "Alternate H-02 is within ETA threshold (+4 min <= 5 min), adds capability advantage (icu).",
    },
  ],
  outputs: [
    {
      hospital_id: "H-01",
      hospital_name: "Synthetic Hospital A (Parel)",
      participating: true,
      is_destination: true,
      eta_min: 10,
      display_state: "UNKNOWN",
      output: "VERIFY_FIRST",
      rule_id: "R3",
      reason: "Destination H-01 reception evidence is UNKNOWN. Verify destination first; departure never waits (SI-2).",
    },
    {
      hospital_id: "H-02",
      hospital_name: "Synthetic Hospital B (Dadar)",
      participating: true,
      is_destination: false,
      eta_min: 14,
      display_state: "REPORTED",
      output: "OPTIONAL_FOLLOW_UP",
      rule_id: "R4",
      reason: "Alternate H-02 is within ETA threshold (+4 min <= 5 min), adds capability advantage (icu).",
    },
    {
      hospital_id: "H-03",
      hospital_name: "Synthetic Hospital C (Sion)",
      participating: true,
      is_destination: false,
      eta_min: 22,
      display_state: "UNKNOWN",
      output: "NO_ROUTINE_VERIFICATION",
      rule_id: "R5",
      reason: "Alternate H-03 has no declared capability advantage over H-01. Skip routine verification.",
    },
  ],
};

test("VerificationQueue shows R1 pre-alert, decision-relevant queue, workload, and never disables dispatch (SI-2)", () => {
  const onDispatch = jest.fn();
  render(
    <VerificationQueueView
      data={sampleData}
      incidentId="INC-0002"
      canDispatch
      onDispatch={onDispatch}
      dispatching={false}
    />
  );
  expect(container.querySelector("[data-testid=vq-workload]").textContent).toContain("2 non-mandatory requests");
  expect(container.querySelector("[data-testid=vq-r1-badge]").textContent).toContain("R1");
  expect(container.querySelector("[data-testid=vq-row-H-01]")).not.toBeNull();
  expect(container.querySelector("[data-testid=vq-row-H-02]")).not.toBeNull();
  expect(container.querySelector("[data-testid=vq-row-H-03]")).toBeNull(); // R5 hidden until toggled
  const btn = container.querySelector("[data-testid=dispatch-verification-button]");
  expect(btn.disabled).toBe(false);
  expect(container.textContent.toLowerCase()).not.toMatch(/guaranteed|reserved|confirmed bed/);
});

test("VerificationQueue reveals R5 skipped hospitals and opens Record phone verification form", () => {
  render(
    <VerificationQueueView
      data={sampleData}
      incidentId="INC-0002"
      canDispatch
      onDispatch={() => {}}
      dispatching={false}
    />
  );
  act(() => {
    container.querySelector("[data-testid=vq-toggle-skipped]").click();
  });
  expect(container.querySelector("[data-testid=vq-row-H-03]").dataset.rule).toBe("R5");

  act(() => {
    container.querySelector("[data-testid=record-phone-btn-H-01]").click();
  });
  expect(container.querySelector("[data-testid=phone-form-H-01]")).not.toBeNull();
  expect(container.querySelector("[data-testid=phone-responder-H-01]")).not.toBeNull();
});
