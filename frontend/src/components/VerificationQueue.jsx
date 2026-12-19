import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { useApi, apiErrorMessage } from "../api/client";
import { useMe } from "./auth/AuthGate";
import { EvidenceBadge } from "./EvidenceBadge";
import { PrimaryButton, SecondaryButton } from "./PrimaryButton";
import { SectionHeader } from "./SectionHeader";
import { LoadingState, ErrorState } from "./StateViews";
import {
  ACK_DEFAULT_VALIDITY_MIN,
  ACK_VALIDITY_CHOICES_MIN,
  inputCls,
  newEventId,
  selectCls,
} from "../constants/saarthi";

const OUTPUT_META = {
  MANDATORY_PRE_ALERT: { label: "MANDATORY PRE-ALERT", cls: "bg-sa-ink text-sa-white" },
  ESCALATE: { label: "ESCALATE", cls: "bg-sa-ink text-sa-white" },
  ABSTAIN: { label: "ABSTAIN", cls: "bg-sa-ink text-sa-white" },
  VERIFY_FIRST: { label: "Verify first", cls: "border border-sa-ink bg-sa-white text-sa-ink" },
  OPTIONAL_FOLLOW_UP: { label: "Optional follow-up", cls: "border border-sa-muted-strong bg-sa-sky text-sa-ink" },
  NO_ROUTINE_VERIFICATION: { label: "No routine verification", cls: "border border-sa-line bg-sa-white text-sa-muted-strong" },
};

const OutputBadge = ({ output, ruleId, id }) => {
  const m = OUTPUT_META[output] || { label: output, cls: "border border-sa-line bg-sa-white text-sa-ink" };
  return (
    <span
      className={`inline-flex items-center rounded-sa-small px-2.5 py-1 text-sa-caption font-semibold ${m.cls}`}
      data-testid={id}
    >
      {m.label} · {ruleId}
    </span>
  );
};

const PhoneVerificationForm = ({ incidentId, hospitalId, hospitalName, basedOnVersion, onClose }) => {
  const api = useApi();
  const qc = useQueryClient();
  const [responderRef, setResponderRef] = useState("");
  const [responseType, setResponseType] = useState("ACK");
  const [limitationsText, setLimitationsText] = useState("");
  const [validMinutes, setValidMinutes] = useState(ACK_DEFAULT_VALIDITY_MIN);
  const [saving, setSaving] = useState(false);

  const items = limitationsText.split("\n").map((s) => s.trim()).filter(Boolean);
  const canSubmit = responderRef.trim().length > 0 && (responseType !== "ACK_LIMITED" || items.length > 0);

  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api("post", "/phone-verifications", {
        event_id: newEventId(),
        incident_id: incidentId,
        hospital_id: hospitalId,
        response_type: responseType,
        limitations: responseType === "ACK_LIMITED" ? items : [],
        responder_ref: responderRef.trim(),
        valid_minutes: validMinutes,
        based_on_version: basedOnVersion ?? 0,
      });
      ["verification", "candidates", "evidence", "timeline", "summary"].forEach((k) =>
        qc.invalidateQueries({ queryKey: [k] })
      );
      toast.success(`Telephone verification recorded for ${hospitalId}`);
      onClose();
    } catch (err) {
      toast.error(apiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <form
      onSubmit={submit}
      className="mt-3 flex flex-col gap-3 rounded-sa-small border border-sa-ink bg-sa-white p-4"
      data-testid={`phone-form-${hospitalId}`}
    >
      <p className="text-sa-label font-semibold">Record telephone verification · {hospitalName} ({hospitalId})</p>
      <p className="text-sa-caption text-sa-muted-strong">
        Records reception acknowledgement from a phone call. Does not reserve beds, staff or equipment.
      </p>
      <label className="flex flex-col gap-1 text-sa-label font-medium">
        Hospital desk or role spoken to (required)
        <input
          type="text"
          required
          value={responderRef}
          onChange={(e) => setResponderRef(e.target.value)}
          placeholder="For example: ED Charge Nurse"
          className={inputCls}
          data-testid={`phone-responder-${hospitalId}`}
        />
      </label>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <label className="flex flex-col gap-1 text-sa-label font-medium">
          Response recorded
          <select
            value={responseType}
            onChange={(e) => setResponseType(e.target.value)}
            className={selectCls}
            data-testid={`phone-type-${hospitalId}`}
          >
            <option value="ACK">Reception acknowledged by hospital</option>
            <option value="ACK_LIMITED">Reception acknowledged with limitations</option>
            <option value="UNABLE_TO_CONFIRM">Hospital unable to confirm</option>
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sa-label font-medium">
          Validity window
          <select
            value={validMinutes}
            onChange={(e) => setValidMinutes(Number(e.target.value))}
            className={selectCls}
            data-testid={`phone-validity-${hospitalId}`}
          >
            {ACK_VALIDITY_CHOICES_MIN.map(([mins, label]) => (
              <option key={mins} value={mins}>{label}</option>
            ))}
          </select>
        </label>
      </div>
      {responseType === "ACK_LIMITED" && (
        <label className="flex flex-col gap-1 text-sa-label font-medium">
          Limitations (required, one per line)
          <textarea
            required
            rows={2}
            value={limitationsText}
            onChange={(e) => setLimitationsText(e.target.value)}
            placeholder="For example: CT scanner unavailable until 22:00"
            className={`${inputCls} py-2`}
            data-testid={`phone-limitations-${hospitalId}`}
          />
        </label>
      )}
      <div className="flex flex-wrap gap-2">
        <PrimaryButton type="submit" disabled={!canSubmit} loading={saving} data-testid={`phone-submit-${hospitalId}`}>
          Save phone verification
        </PrimaryButton>
        <SecondaryButton onClick={onClose} data-testid={`phone-cancel-${hospitalId}`}>
          Cancel
        </SecondaryButton>
      </div>
    </form>
  );
};

const QueueRow = ({ item, incidentId, canRecordPhone, basedOnVersion, openPhoneFor, setOpenPhoneFor }) => {
  const hid = item.hospital_id;
  const isPhoneOpen = openPhoneFor === hid;
  return (
    <li
      className="rounded-sa-card border border-sa-line bg-sa-white p-4"
      data-testid={`vq-row-${hid}`}
      data-output={item.output}
      data-rule={item.rule_id}
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p className="text-sa-label font-semibold">
            {item.hospital_name || hid} <span className="font-normal text-sa-muted-strong">· {hid} · ETA {item.eta_min} min</span>
          </p>
          <p className="mt-1 text-sa-caption text-sa-muted-strong">
            {item.participating ? "On portal" : "Not on portal · telephone only"}
            {item.is_destination ? " · Reference destination" : ""}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <OutputBadge output={item.output} ruleId={item.rule_id} id={`vq-output-${hid}`} />
          {item.display_state && <EvidenceBadge state={item.display_state} />}
        </div>
      </div>
      <p className="mt-2 text-sa-label" data-testid={`vq-reason-${hid}`}>{item.reason}</p>
      {canRecordPhone && !isPhoneOpen && (
        <div className="mt-3">
          <SecondaryButton
            onClick={() => setOpenPhoneFor(hid)}
            data-testid={`record-phone-btn-${hid}`}
          >
            Record phone verification
          </SecondaryButton>
        </div>
      )}
      {canRecordPhone && isPhoneOpen && (
        <PhoneVerificationForm
          incidentId={incidentId}
          hospitalId={hid}
          hospitalName={item.hospital_name || hid}
          basedOnVersion={basedOnVersion}
          onClose={() => setOpenPhoneFor(null)}
        />
      )}
    </li>
  );
};

export const VerificationQueueView = ({
  data,
  incidentId,
  canDispatch,
  onDispatch,
  dispatching,
}) => {
  const [openPhoneFor, setOpenPhoneFor] = useState(null);
  const [showSkipped, setShowSkipped] = useState(false);

  if (data.abstain) {
    return (
      <div className="rounded-sa-card bg-sa-ink p-5 text-sa-white" role="alert" data-testid="vq-abstain-r0">
        <p className="text-sa-label font-semibold">ABSTAIN · {data.abstain.rule_id}</p>
        <p className="mt-1 text-sa-body">{data.abstain.reason}</p>
      </div>
    );
  }

  const queue = data.queue || [];
  const skipped = (data.outputs || []).filter((o) => !["ESCALATE", "VERIFY_FIRST", "OPTIONAL_FOLLOW_UP"].includes(o.output));
  const versions = data.response_versions || {};

  return (
    <div className="flex flex-col gap-4" data-testid="verification-queue">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-sa-card border border-sa-line bg-sa-white p-4">
        <div>
          <p className="text-sa-label font-semibold" data-testid="vq-workload">
            Communication workload: {data.communication_workload} non-mandatory request{data.communication_workload === 1 ? "" : "s"}
          </p>
          <p className="text-sa-caption text-sa-muted-strong">
            Selective verification (rules R0–R6). Asynchronous: dispatch and departure never wait for a reply (SI-2).
          </p>
          {data.broad_set && data.broad_set_note && (
            <p className="mt-1 text-sa-caption font-medium text-sa-ink" data-testid="vq-broad-set-note">
              {data.broad_set_note}
            </p>
          )}
          {data.no_participating_hospitals && (
            <p className="mt-1 text-sa-caption font-medium text-sa-ink" data-testid="vq-no-portal-note">
              No permissible hospitals are on the portal. Use telephone verification and record phone verification below.
            </p>
          )}
        </div>
        {canDispatch && (
          <PrimaryButton
            onClick={onDispatch}
            loading={dispatching}
            data-testid="dispatch-verification-button"
          >
            Send selective requests
          </PrimaryButton>
        )}
      </div>

      {data.mandatory_pre_alert && (
        <div
          className="rounded-sa-card border-2 border-sa-ink bg-sa-white p-4"
          data-testid="vq-mandatory-pre-alert"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-sa-label font-semibold">
              {data.mandatory_pre_alert.hospital_name || data.mandatory_pre_alert.hospital_id} ({data.mandatory_pre_alert.hospital_id})
            </p>
            <OutputBadge output="MANDATORY_PRE_ALERT" ruleId="R1" id="vq-r1-badge" />
          </div>
          <p className="mt-2 text-sa-label" data-testid="vq-r1-reason">{data.mandatory_pre_alert.reason}</p>
        </div>
      )}

      {queue.length > 0 ? (
        <ul className="flex flex-col gap-3" data-testid="vq-queue-list">
          {queue.map((item) => (
            <QueueRow
              key={item.hospital_id}
              item={item}
              incidentId={incidentId}
              canRecordPhone={canDispatch}
              basedOnVersion={versions[item.hospital_id] ?? 0}
              openPhoneFor={openPhoneFor}
              setOpenPhoneFor={setOpenPhoneFor}
            />
          ))}
        </ul>
      ) : (
        <p className="rounded-sa-small border border-sa-line bg-sa-white p-4 text-sa-label text-sa-muted-strong" data-testid="vq-queue-empty">
          No non-mandatory verification requests needed right now. Mandatory pre-alert (R1) remains active.
        </p>
      )}

      {skipped.length > 0 && (
        <div>
          <button
            type="button"
            onClick={() => setShowSkipped((s) => !s)}
            className="text-sa-label font-medium underline underline-offset-4"
            data-testid="vq-toggle-skipped"
          >
            {showSkipped ? "Hide" : "Show"} skipped / abstained hospitals ({skipped.length})
          </button>
          {showSkipped && (
            <ul className="mt-3 flex flex-col gap-2" data-testid="vq-skipped-list">
              {skipped.map((item) => (
                <QueueRow
                  key={item.hospital_id}
                  item={item}
                  incidentId={incidentId}
                  canRecordPhone={canDispatch}
                  basedOnVersion={versions[item.hospital_id] ?? 0}
                  openPhoneFor={openPhoneFor}
                  setOpenPhoneFor={setOpenPhoneFor}
                />
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
};

export const VerificationQueue = ({ incidentId }) => {
  const api = useApi();
  const me = useMe();
  const qc = useQueryClient();
  const [dispatching, setDispatching] = useState(false);

  const q = useQuery({
    queryKey: ["verification", incidentId],
    queryFn: () => api("get", `/incidents/${incidentId}/verification`),
    retry: false,
  });

  const dispatchQueue = async () => {
    setDispatching(true);
    try {
      const res = await api("post", `/incidents/${incidentId}/verification`, {});
      ["verification", "candidates", "timeline", "summary", "hospital-requests"].forEach((k) =>
        qc.invalidateQueries({ queryKey: [k] })
      );
      toast.success(
        res.created.length
          ? `Sent ${res.created.length} request(s). Departure never waits for a reply.`
          : "All selective requests and mandatory pre-alert are already open."
      );
    } catch (err) {
      toast.error(apiErrorMessage(err));
    } finally {
      setDispatching(false);
    }
  };

  return (
    <section data-testid="verification-queue-section">
      <SectionHeader title="Selective verification queue" />
      {q.isLoading && <LoadingState label="Computing selective verification rules" />}
      {q.error && <ErrorState message={apiErrorMessage(q.error)} id="verification-error" />}
      {q.data && (
        <VerificationQueueView
          data={q.data}
          incidentId={incidentId}
          canDispatch={me?.role === "DISPATCHER"}
          onDispatch={dispatchQueue}
          dispatching={dispatching}
        />
      )}
    </section>
  );
};
