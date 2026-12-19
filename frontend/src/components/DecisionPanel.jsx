import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { useApi, apiErrorMessage } from "../api/client";
import { useMe } from "./auth/AuthGate";
import { PrimaryButton, SecondaryButton } from "./PrimaryButton";
import { SectionHeader } from "./SectionHeader";
import { LoadingState, ErrorState } from "./StateViews";
import { inputCls, selectCls } from "../constants/saarthi";

const DECIDERS = ["DISPATCHER", "MEDICAL_CONTROL"];

const STATE_BADGE = {
  PRESERVE: "border border-sa-ink bg-sa-white text-sa-ink",
  ELIGIBLE_FOR_REASSESSMENT: "border border-sa-ink bg-sa-peach text-sa-ink",
  REASSESSMENT_PROPOSED: "border-2 border-sa-ink bg-sa-peach text-sa-ink",
  ESCALATED: "bg-sa-ink text-sa-white",
  ABSTAINED: "bg-sa-ink text-sa-white",
};

const ProposalCard = ({ proposal, canDecide, busy, onAccept, onDecline }) => {
  const c = proposal.consequences || {};
  const delta = c.eta_delta_min == null ? "—" : `${c.eta_delta_min > 0 ? "+" : ""}${c.eta_delta_min} min`;
  return (
    <div
      className="rounded-sa-card border-2 border-sa-ink bg-sa-peach p-5"
      data-testid={`proposal-card-${proposal.proposal_id}`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sa-section font-semibold">
          Reassessment proposed → {c.candidate_hospital_name || proposal.candidate_hospital_id} ({proposal.candidate_hospital_id})
        </p>
        <span className="rounded-sa-small bg-sa-ink px-2.5 py-1 text-sa-caption font-semibold text-sa-white">
          {proposal.trigger}
        </span>
      </div>
      {c.trigger_summary && <p className="mt-2 text-sa-label">{c.trigger_summary}</p>}
      <dl className="mt-4 grid grid-cols-2 gap-3 rounded-sa-small bg-sa-white p-4 text-sa-label md:grid-cols-4" data-testid="proposal-consequences">
        <div>
          <dt className="text-sa-caption text-sa-muted-strong">ETA delta</dt>
          <dd className="font-semibold" data-testid="proposal-eta-delta">{delta}</dd>
        </div>
        <div>
          <dt className="text-sa-caption text-sa-muted-strong">Evidence delta</dt>
          <dd className="font-semibold" data-testid="proposal-evidence-delta">{c.evidence_delta || "—"}</dd>
        </div>
        <div>
          <dt className="text-sa-caption text-sa-muted-strong">Pre-alert re-send</dt>
          <dd className="font-semibold">{c.pre_alert_resend_needed ? "Required (R1)" : "No"}</dd>
        </div>
        <div>
          <dt className="text-sa-caption text-sa-muted-strong">Previous hospital notice</dt>
          <dd className="font-semibold">{c.previous_hospital_notice_needed ? "Required" : "Not needed"}</dd>
        </div>
      </dl>
      <p className="mt-3 text-sa-caption text-sa-ink">
        Destination does not change automatically. Review consequences above before accepting or declining (SI-1).
      </p>
      {canDecide && (
        <div className="mt-4 flex flex-wrap gap-3">
          <PrimaryButton
            onClick={() => onAccept(proposal)}
            loading={busy === `accept-${proposal.proposal_id}`}
            disabled={!!busy}
            data-testid={`proposal-accept-${proposal.proposal_id}`}
          >
            Accept and authorise destination
          </PrimaryButton>
          <SecondaryButton
            onClick={() => onDecline(proposal)}
            disabled={!!busy}
            data-testid={`proposal-decline-${proposal.proposal_id}`}
          >
            Decline (preserve destination)
          </SecondaryButton>
        </div>
      )}
    </div>
  );
};

export const DecisionPanelView = ({
  incident,
  data,
  candidates,
  canDecide,
  busy,
  onAcceptProposal,
  onDeclineProposal,
  onManualDecision,
  onEscalate,
  onSimulateDisruption,
}) => {
  const [selectedHospital, setSelectedHospital] = useState(
    candidates?.[0]?.hospital_id || ""
  );
  const [rationale, setRationale] = useState("");
  const [escalateReason, setEscalateReason] = useState("");
  const [showEscalate, setShowEscalate] = useState(false);

  const stability = data.stability;
  const pendingProposals = (data.proposals || []).filter((p) => p.status === "PENDING");
  const badgeCls = STATE_BADGE[stability.state] || STATE_BADGE.PRESERVE;

  return (
    <div className="flex flex-col gap-4" data-testid="decision-panel">
      <div className="rounded-sa-card border border-sa-line bg-sa-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-sa-label font-semibold">Decision stability status</p>
          <span
            className={`inline-flex items-center rounded-sa-small px-2.5 py-1 text-sa-caption font-semibold ${badgeCls}`}
            data-testid="stability-state-badge"
            data-state={stability.state}
          >
            {stability.state}
          </span>
        </div>
        <p className="mt-2 text-sa-body" data-testid="stability-reason">{stability.reason}</p>
        {canDecide && (
          <div className="mt-4 flex flex-wrap gap-2">
            {incident.current_destination_id && (
              <SecondaryButton
                onClick={onSimulateDisruption}
                disabled={!!busy}
                data-testid="simulate-disruption-button"
              >
                Simulate traffic disruption (+10 min)
              </SecondaryButton>
            )}
            <SecondaryButton
              onClick={() => setShowEscalate((v) => !v)}
              disabled={!!busy}
              data-testid="escalate-toggle-button"
            >
              Escalate to medical control
            </SecondaryButton>
          </div>
        )}
        {canDecide && showEscalate && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (!escalateReason.trim()) return;
              onEscalate(escalateReason.trim(), () => {
                setEscalateReason("");
                setShowEscalate(false);
              });
            }}
            className="mt-4 flex flex-col gap-3 rounded-sa-small border border-sa-ink p-4"
            data-testid="escalate-form"
          >
            <label className="flex flex-col gap-1 text-sa-label font-medium">
              Reason for escalating to medical control (required)
              <input
                type="text"
                required
                value={escalateReason}
                onChange={(e) => setEscalateReason(e.target.value)}
                placeholder="For example: current destination revoked, no clear alternate"
                className={inputCls}
                data-testid="escalate-reason-input"
              />
            </label>
            <div className="flex flex-wrap gap-2">
              <PrimaryButton type="submit" disabled={!escalateReason.trim()} loading={busy === "escalate"} data-testid="escalate-submit-button">
                Send escalation
              </PrimaryButton>
              <SecondaryButton onClick={() => setShowEscalate(false)}>Cancel</SecondaryButton>
            </div>
          </form>
        )}
      </div>

      {pendingProposals.map((p) => (
        <ProposalCard
          key={p.proposal_id}
          proposal={p}
          canDecide={canDecide}
          busy={busy}
          onAccept={onAcceptProposal}
          onDecline={onDeclineProposal}
        />
      ))}

      {canDecide && candidates && candidates.length > 0 && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (!selectedHospital || !rationale.trim()) return;
            onManualDecision(selectedHospital, rationale.trim(), () => setRationale(""));
          }}
          className="rounded-sa-card border border-sa-line bg-sa-white p-5"
          data-testid="manual-decision-form"
        >
          <p className="text-sa-label font-semibold">Authorise destination decision (human authority · SI-1)</p>
          <p className="mt-1 text-sa-caption text-sa-muted-strong">
            Only a dispatcher or medical control may set or change a destination. Departure never waits on hospital acknowledgement (SI-2).
          </p>
          <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
            <label className="flex flex-col gap-1 text-sa-label font-medium">
              Destination hospital
              <select
                value={selectedHospital}
                onChange={(e) => setSelectedHospital(e.target.value)}
                className={selectCls}
                data-testid="decision-hospital-select"
              >
                {candidates.map((c) => (
                  <option key={c.hospital_id} value={c.hospital_id}>
                    {c.name} ({c.hospital_id}) · ETA {c.route?.eta_min_low}–{c.route?.eta_min_high} min
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1 text-sa-label font-medium">
              Decision rationale (required)
              <input
                type="text"
                required
                value={rationale}
                onChange={(e) => setRationale(e.target.value)}
                placeholder="For example: nearest permissible hospital with cath lab"
                className={inputCls}
                data-testid="decision-rationale-input"
              />
            </label>
          </div>
          <div className="mt-4">
            <PrimaryButton
              type="submit"
              disabled={!selectedHospital || !rationale.trim()}
              loading={busy === "manual"}
              data-testid="decision-submit-button"
            >
              Authorise destination
            </PrimaryButton>
          </div>
        </form>
      )}
    </div>
  );
};

export const DecisionPanel = ({ incident }) => {
  const api = useApi();
  const me = useMe();
  const qc = useQueryClient();
  const [busy, setBusy] = useState(null);
  const id = incident.incident_id;

  const propsQ = useQuery({
    queryKey: ["proposals", id],
    queryFn: () => api("get", `/incidents/${id}/proposals`),
    retry: false,
  });
  const candsQ = useQuery({
    queryKey: ["candidates", id],
    queryFn: () => api("get", `/incidents/${id}/candidates`),
    retry: false,
  });

  const invalidateAll = () =>
    ["incident", "incidents", "candidates", "proposals", "routing", "timeline", "verification", "summary", "ambulance"].forEach((k) =>
      qc.invalidateQueries({ queryKey: [k] })
    );

  const acceptProposal = async (proposal) => {
    setBusy(`accept-${proposal.proposal_id}`);
    try {
      await api("post", "/decisions", {
        incident_id: id,
        to_hospital_id: proposal.candidate_hospital_id,
        proposal_id: proposal.proposal_id,
      });
      invalidateAll();
      toast.success(`Destination authorised: ${proposal.candidate_hospital_id}. Mandatory pre-alert sent.`);
    } catch (err) {
      toast.error(apiErrorMessage(err));
    } finally {
      setBusy(null);
    }
  };

  const declineProposal = async (proposal) => {
    setBusy(`decline-${proposal.proposal_id}`);
    try {
      await api("post", `/incidents/${id}/proposals/${proposal.proposal_id}/decline`, {
        rationale: "Preserving current destination",
      });
      invalidateAll();
      toast.success("Proposal declined. Current destination preserved.");
    } catch (err) {
      toast.error(apiErrorMessage(err));
    } finally {
      setBusy(null);
    }
  };

  const manualDecision = async (toHospitalId, rationale, onDone) => {
    setBusy("manual");
    try {
      await api("post", "/decisions", {
        incident_id: id,
        to_hospital_id: toHospitalId,
        rationale,
      });
      invalidateAll();
      toast.success(`Destination authorised: ${toHospitalId}. Mandatory pre-alert sent.`);
      onDone?.();
    } catch (err) {
      toast.error(apiErrorMessage(err));
    } finally {
      setBusy(null);
    }
  };

  const escalate = async (reason, onDone) => {
    setBusy("escalate");
    try {
      await api("post", `/incidents/${id}/escalate`, { reason });
      invalidateAll();
      toast.success("Escalated to medical control");
      onDone?.();
    } catch (err) {
      toast.error(apiErrorMessage(err));
    } finally {
      setBusy(null);
    }
  };

  const simulateDisruption = async () => {
    setBusy("disruption");
    try {
      await api("post", `/incidents/${id}/disruptions`, {
        hospital_id: incident.current_destination_id,
        delay_multiplier: 1.5,
        delay_minutes: 10,
        reason: "Simulated monsoon corridor disruption",
      });
      invalidateAll();
      toast.success("Simulated traffic disruption recorded. Destination unchanged (SI-1).");
    } catch (err) {
      toast.error(apiErrorMessage(err));
    } finally {
      setBusy(null);
    }
  };

  return (
    <section data-testid="decision-stability-section">
      <SectionHeader title="Decision stability and destination authority" />
      {propsQ.isLoading && <LoadingState label="Evaluating decision stability" />}
      {propsQ.error && <ErrorState message={apiErrorMessage(propsQ.error)} id="decision-panel-error" />}
      {propsQ.data && (
        <DecisionPanelView
          incident={incident}
          data={propsQ.data}
          candidates={candsQ.data?.candidates || []}
          canDecide={DECIDERS.includes(me?.role)}
          busy={busy}
          onAcceptProposal={acceptProposal}
          onDeclineProposal={declineProposal}
          onManualDecision={manualDecision}
          onEscalate={escalate}
          onSimulateDisruption={simulateDisruption}
        />
      )}
    </section>
  );
};
