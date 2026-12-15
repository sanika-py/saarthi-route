import { useState } from "react";
import { PrimaryButton, SecondaryButton } from "./PrimaryButton";
import { CapabilityPicker } from "./IncidentEditors";
import { usePortalAction } from "../hooks/usePortalAction";
import { inputCls, newEventId } from "../constants/saarthi";

export const RestrictionForm = ({ hospitalId, incidentId, onDone }) => {
  const { run, busy } = usePortalAction();
  const [scope, setScope] = useState("");
  const [caps, setCaps] = useState([]);
  const key = incidentId || "hospital";
  const submit = async (e) => {
    e.preventDefault();
    const ok = await run("RESTRICTION", "/restrictions", { event_id: newEventId(), hospital_id: hospitalId, scope: scope.trim(), capabilities_affected: caps },
      "Service restriction reported. Affected incidents were notified.");
    if (ok) onDone();
  };
  return (
    <form onSubmit={submit} className="flex flex-col gap-3 rounded-sa-small border border-sa-ink p-4" data-testid={`restriction-form-${key}`}>
      <label className="flex flex-col gap-1 text-sa-label font-medium">
        What is restricted at your hospital?
        <textarea required value={scope} onChange={(e) => setScope(e.target.value)} rows={2} maxLength={300}
          className={`${inputCls} py-2`} placeholder="For example: CT scanner out of service" data-testid={`restriction-scope-${key}`} />
      </label>
      <CapabilityPicker value={caps} onChange={setCaps} legend="Capabilities affected (optional)" idPrefix={`restriction-cap-${key}`} />
      <p className="text-sa-caption text-sa-muted-strong">Applies to your hospital. Every active incident linked to it is notified.</p>
      <div className="flex flex-wrap gap-2">
        <PrimaryButton type="submit" disabled={!scope.trim()} loading={busy === "RESTRICTION"} data-testid={`restriction-submit-${key}`}>Report restriction</PrimaryButton>
        <SecondaryButton onClick={onDone} data-testid={`restriction-cancel-${key}`}>Cancel</SecondaryButton>
      </div>
    </form>
  );
};
