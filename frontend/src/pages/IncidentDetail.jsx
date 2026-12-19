import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { useApi, apiErrorMessage } from "../api/client";
import { useMe } from "../components/auth/AuthGate";
import { PageHeader } from "./ScreenPending";
import { SectionHeader } from "../components/SectionHeader";
import { PrimaryButton } from "../components/PrimaryButton";
import { LoadingState, ErrorState } from "../components/StateViews";
import { ObservationLabel, PriorityLabel } from "../components/ObservationLabel";
import { ObservationsEditor, CapabilityPicker } from "../components/IncidentEditors";
import { VerificationQueue } from "../components/VerificationQueue";
import { DecisionPanel } from "../components/DecisionPanel";
import { OBSERVATION_KEYS, capabilityLabel } from "../constants/saarthi";
import { useLiveUpdates, LiveIndicator } from "../hooks/useLiveUpdates";

const EDITORS = ["DISPATCHER", "MEDICAL_CONTROL"];
const Card = ({ children, id }) => <section className="rounded-sa-card border border-sa-line bg-sa-white p-5" data-testid={id}>{children}</section>;
const when = (t) => (t ? new Date(t).toLocaleString() : "—");

const usePatch = (incident, baseVersion) => {
  const api = useApi();
  const qc = useQueryClient();
  const [saving, setSaving] = useState(false);
  const patch = async (changes, onDone) => {
    setSaving(true);
    try {
      await api("patch", `/incidents/${incident.incident_id}`, { version: baseVersion, ...changes });
      ["incident", "incidents", "candidates", "timeline"].forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
      toast.success("Saved and recorded in the audit log");
      onDone?.();
    } catch (e) {
      toast.error(apiErrorMessage(e));
    } finally {
      setSaving(false);
    }
  };
  return { patch, saving };
};

const StaleNotice = ({ show }) =>
  show ? (
    <p role="status" className="rounded-sa-small bg-sa-peach p-3 text-sa-label" data-testid="stale-draft-notice">
      Someone else changed this incident while you were editing. Your draft is kept; saving it will be refused. Cancel to load the latest version.
    </p>
  ) : null;

const Observations = ({ incident, canEdit }) => {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(incident.observations);
  const [baseVersion, setBaseVersion] = useState(incident.version);
  const { patch, saving } = usePatch(incident, baseVersion);
  const startEdit = () => { setDraft(incident.observations); setBaseVersion(incident.version); setEditing(true); };
  return (
    <Card id="observations-card">
      <SectionHeader title={`Observations · information ${incident.completeness_pct}%`} />
      {editing ? (
        <form onSubmit={(e) => { e.preventDefault(); patch({ observations: draft }, () => setEditing(false)); }} className="flex flex-col gap-4">
          <StaleNotice show={incident.version !== baseVersion} />
          <ObservationsEditor value={draft} onChange={setDraft} />
          <div className="flex gap-3">
            <PrimaryButton type="submit" loading={saving} data-testid="observations-save-button">Save observations</PrimaryButton>
            <button type="button" className="min-h-[var(--touch-target)] rounded-sa-pill border border-sa-ink px-6" onClick={() => setEditing(false)} data-testid="observations-cancel-button">Cancel</button>
          </div>
        </form>
      ) : (
        <>
          <ul className="divide-y divide-sa-line" data-testid="observations-list">
            {OBSERVATION_KEYS.map(([k, label]) => {
              const o = incident.observations[k];
              return (
                <li key={k} className="flex flex-wrap items-center justify-between gap-2 py-2">
                  <span className="text-sa-label font-medium">{label}</span>
                  <span className="flex items-center gap-2 text-sa-label">
                    {o.value && <span>{o.value}</span>}
                    {o.source !== "UNKNOWN" && <span className="text-sa-caption text-sa-muted-strong">{o.source}</span>}
                    <ObservationLabel status={o.status} id={`obs-label-${k}`} />
                  </span>
                </li>
              );
            })}
          </ul>
          {canEdit && <button type="button" onClick={startEdit} className="mt-3 text-sa-label font-medium underline underline-offset-4" data-testid="observations-edit-button">Edit observations</button>}
        </>
      )}
    </Card>
  );
};

const Requirements = ({ incident, canEdit }) => {
  const [draft, setDraft] = useState(incident.capability_requirements);
  const [baseVersion, setBaseVersion] = useState(incident.version);
  const { patch, saving } = usePatch(incident, baseVersion);
  const same = (a, b) => JSON.stringify([...a].sort()) === JSON.stringify([...b].sort());
  const dirty = !same(draft, incident.capability_requirements);
  useEffect(() => {
    if (!dirty) {
      setBaseVersion(incident.version);
    }
  }, [incident.version, dirty]);
  return (
    <Card id="requirements-card">
      <SectionHeader title="Authorised capability requirements" />
      {canEdit ? (
        <div className="flex flex-col gap-3">
          <StaleNotice show={dirty && incident.version !== baseVersion} />
          <CapabilityPicker value={draft} onChange={setDraft} />
          <div className="flex gap-3">
            <PrimaryButton disabled={!dirty} loading={saving} onClick={() => patch({ capability_requirements: draft })} data-testid="requirements-save-button">Save requirements</PrimaryButton>
            {dirty && <button type="button" className="min-h-[var(--touch-target)] rounded-sa-pill border border-sa-ink px-6" onClick={() => { setDraft(incident.capability_requirements); setBaseVersion(incident.version); }} data-testid="requirements-cancel-button">Cancel</button>}
          </div>
        </div>
      ) : (
        <p className="text-sa-body" data-testid="requirements-readonly">
          {incident.capability_requirements.length ? incident.capability_requirements.map(capabilityLabel).join(", ") : "None (broad set)"}
        </p>
      )}
    </Card>
  );
};

const List = ({ title, rows, empty, render, id }) => (
  <Card id={id}>
    <SectionHeader title={title} />
    {rows.length ? <ul className="flex flex-col divide-y divide-sa-line">{rows.map(render)}</ul> : <p className="text-sa-label text-sa-muted-strong">{empty}</p>}
  </Card>
);

const Timeline = ({ incidentId }) => {
  const api = useApi();
  const t = useQuery({ queryKey: ["timeline", incidentId], queryFn: () => api("get", `/incidents/${incidentId}/timeline`) });
  if (t.isLoading) return <LoadingState label="Loading history" />;
  if (t.error) return <ErrorState message={apiErrorMessage(t.error)} />;
  const d = t.data;
  return (
    <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
      <List id="evidence-timeline" title="Evidence timeline" rows={d.events} empty="No hospital or feed events yet."
        render={(e) => <li key={e.event_id} className="py-2 text-sa-label"><span className="font-semibold">{e.type}</span> · {e.hospital_id} · v{e.version} · {e.source} · {when(e.received_at)}</li>} />
      <List id="verification-requests" title="Reception and verification requests" rows={d.verification_requests} empty="No requests sent yet."
        render={(r) => <li key={r.request_id} className="py-2 text-sa-label">{r.hospital_id} · {r.origin === "DISPATCHER" ? "Manual reception request" : `${r.output} (${r.rule_id})`} · {r.status} · {when(r.created_at)}</li>} />
      <List id="decision-history" title="Decision history" rows={d.decisions} empty="No destination decisions. Only an authorised human decision can set one (Step 09)."
        render={(x) => <li key={x.decision_id} className="py-2 text-sa-label">{x.from_hospital_id || "—"} → {x.to_hospital_id} · {x.authorised_by.role} · {when(x.created_at)}</li>} />
      <List id="change-history" title="Change history (audit)" rows={d.changes} empty="No changes recorded."
        render={(a) => <li key={a.event_id} className="py-2 text-sa-label">{a.action} · {a.actor.split(":")[0]} · {when(a.created_at)}</li>} />
    </div>
  );
};

export default function IncidentDetail() {
  const { id } = useParams();
  const api = useApi();
  const me = useMe();
  const live = useLiveUpdates();
  const q = useQuery({ queryKey: ["incident", id], queryFn: () => api("get", `/incidents/${id}`), retry: false });
  if (q.isLoading) return <LoadingState label="Loading incident" />;
  if (q.error) return <ErrorState message={apiErrorMessage(q.error)} id="incident-error" />;
  const inc = q.data;
  const canEdit = EDITORS.includes(me?.role);
  return (
    <section className="flex flex-col gap-6" data-testid="screen-incident-detail">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <PageHeader id="incident" title={`Incident ${inc.incident_id}`} subtitle={`${inc.scenario} · ${inc.location.locality} · ${inc.ambulance_id} · ${inc.patient_ref}`} />
        <div className="flex flex-col items-end gap-2">
          <PriorityLabel priority={inc.priority} id="incident-priority" />
          <LiveIndicator status={live} />
        </div>
      </div>
      <div className="rounded-sa-card bg-sa-lavender p-5" data-testid="incident-destination">
        <p className="text-sa-label font-medium">Current authorised destination</p>
        <p className="mt-1 text-sa-body">{inc.current_destination_id || "None recorded. The ambulance proceeds under the existing protocol."}</p>
        <Link to={`/console?incident=${inc.incident_id}`} className="mt-2 inline-block text-sa-label underline underline-offset-4" data-testid="back-to-console">View candidates in console</Link>
        <Link to={`/ambulance/${inc.ambulance_id}`} className="ml-4 mt-2 inline-block text-sa-label underline underline-offset-4" data-testid="open-ambulance-view">Ambulance view ({inc.ambulance_id})</Link>
      </div>
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <Observations incident={inc} canEdit={canEdit} />
        <Requirements incident={inc} canEdit={canEdit} />
      </div>
      <DecisionPanel incident={inc} />
      <VerificationQueue incidentId={inc.incident_id} />
      <Timeline incidentId={inc.incident_id} />
    </section>
  );
}
