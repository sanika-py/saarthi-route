import { useState } from "react";
import { PrimaryButton, SecondaryButton } from "./PrimaryButton";
import { RestrictionForm } from "./RestrictionForm";
import { usePortalAction } from "../hooks/usePortalAction";
import {
  ACK_DEFAULT_VALIDITY_MIN,
  ACK_VALIDITY_CHOICES_MIN,
  RESPONSE_LABEL,
  inputCls,
  newEventId,
  selectCls,
} from "../constants/saarthi";

const ValiditySelect = ({ id, value, onChange, disabled }) => (
  <label className="flex flex-wrap items-center justify-between gap-2 text-sa-label font-medium">
    <span>Acknowledgement validity</span>
    <select
      value={value}
      onChange={(e) => onChange(Number(e.target.value))}
      disabled={disabled}
      className={selectCls}
      data-testid={`validity-select-${id}`}
    >
      {ACK_VALIDITY_CHOICES_MIN.map(([mins, label]) => (
        <option key={mins} value={mins}>{label}</option>
      ))}
    </select>
  </label>
);

const LimitationsForm = ({ id, busy, validMinutes, onValidMinutesChange, onSubmit, onCancel }) => {
  const [text, setText] = useState("");
  const items = text.split("\n").map((s) => s.trim()).filter(Boolean);
  return (
    <form onSubmit={(e) => { e.preventDefault(); onSubmit(items); }} className="flex flex-col gap-3 rounded-sa-small border border-sa-ink p-4" data-testid={`limitations-form-${id}`}>
      <label className="flex flex-col gap-1 text-sa-label font-medium">
        Limitations (required, one per line)
        <textarea required rows={3} value={text} onChange={(e) => setText(e.target.value)} className={`${inputCls} py-2`}
          placeholder="For example: no neurosurgeon until 22:00" data-testid={`limitations-input-${id}`} />
      </label>
      <ValiditySelect id={`${id}-limited`} value={validMinutes} onChange={onValidMinutesChange} disabled={busy} />
      <div className="flex flex-wrap gap-2">
        <PrimaryButton type="submit" disabled={!items.length} loading={busy} data-testid={`limitations-submit-${id}`}>Record with limitations</PrimaryButton>
        <SecondaryButton onClick={onCancel} data-testid={`limitations-cancel-${id}`}>Cancel</SecondaryButton>
      </div>
    </form>
  );
};

const RevokeConfirm = ({ id, busy, onConfirm, onCancel }) => (
  <div className="flex flex-col gap-3 rounded-sa-small bg-sa-peach p-4" role="alertdialog" aria-label="Confirm revocation" data-testid={`revoke-confirm-${id}`}>
    <p className="text-sa-label">Revoke your current acknowledgement? The dispatcher is told immediately. Only a new acknowledgement can restore it.</p>
    <div className="flex flex-wrap gap-2">
      <PrimaryButton onClick={onConfirm} loading={busy} data-testid={`revoke-confirm-button-${id}`}>Confirm revoke</PrimaryButton>
      <SecondaryButton onClick={onCancel} data-testid={`revoke-cancel-${id}`}>Keep it</SecondaryButton>
    </div>
  </div>
);

export const RequestActions = ({ request }) => {
  const { run, busy } = usePortalAction();
  const [mode, setMode] = useState(null);
  const [validMinutes, setValidMinutes] = useState(ACK_DEFAULT_VALIDITY_MIN);
  const r = request;
  const id = r.incident_id;
  const latest = r.latest_response;
  const base = { incident_id: r.incident_id, hospital_id: r.hospital_id, based_on_version: r.response_version };
  const respond = async (response_type, limitations = []) => {
    const body = { ...base, event_id: newEventId(), response_type, limitations, valid_minutes: validMinutes };
    if (await run(response_type, "/acknowledgements", body, `${RESPONSE_LABEL[response_type]} · recorded`)) setMode(null);
  };
  const revoke = async () => {
    if (await run("REVOKE", `/acknowledgements/${latest.ack_id}/revoke`, { event_id: newEventId(), based_on_version: r.response_version }, "Acknowledgement revoked")) setMode(null);
  };
  if (mode === "limited") {
    return (
      <LimitationsForm
        id={id}
        busy={busy === "ACK_LIMITED"}
        validMinutes={validMinutes}
        onValidMinutesChange={setValidMinutes}
        onSubmit={(items) => respond("ACK_LIMITED", items)}
        onCancel={() => setMode(null)}
      />
    );
  }
  if (mode === "revoke") return <RevokeConfirm id={id} busy={busy === "REVOKE"} onConfirm={revoke} onCancel={() => setMode(null)} />;
  if (mode === "exception") return <RestrictionForm hospitalId={r.hospital_id} incidentId={id} onDone={() => setMode(null)} />;
  const acked = latest?.status === "ACTIVE" && latest.response_type !== "UNABLE_TO_CONFIRM";
  const AckButton = acked ? SecondaryButton : PrimaryButton;
  return (
    <div className="flex flex-col gap-3" data-testid={`request-actions-${id}`}>
      <ValiditySelect id={id} value={validMinutes} onChange={setValidMinutes} disabled={!!busy} />
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        <AckButton onClick={() => respond("ACK")} loading={acked ? undefined : busy === "ACK"} disabled={!!busy} data-testid={`ack-button-${id}`}>
          {acked ? "Acknowledge again (replaces current)" : "Acknowledge"}
        </AckButton>
        <SecondaryButton onClick={() => setMode("limited")} disabled={!!busy} data-testid={`ack-limited-button-${id}`}>Acknowledge with limitations</SecondaryButton>
        <SecondaryButton onClick={() => respond("UNABLE_TO_CONFIRM")} disabled={!!busy} data-testid={`unable-button-${id}`}>Unable to confirm</SecondaryButton>
        <SecondaryButton onClick={() => setMode("exception")} disabled={!!busy} data-testid={`exception-button-${id}`}>Report exception</SecondaryButton>
        {latest?.status === "ACTIVE" && (
          <SecondaryButton onClick={() => setMode("revoke")} disabled={!!busy} className="sm:col-span-2" data-testid={`revoke-button-${id}`}>Revoke acknowledgement</SecondaryButton>
        )}
      </div>
    </div>
  );
};
