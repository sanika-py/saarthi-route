import { useEffect } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useApi, apiErrorMessage } from "../api/client";
import { PageHeader } from "./ScreenPending";
import { InspectorCard } from "../components/InspectorCard";
import { LoadingState, EmptyState, ErrorState } from "../components/StateViews";
import { useLiveUpdates, LiveIndicator } from "../hooks/useLiveUpdates";
import { capabilityLabel, hhmm } from "../constants/saarthi";

const IncidentPicker = () => {
  const api = useApi();
  const q = useQuery({ queryKey: ["incidents"], queryFn: () => api("get", "/incidents") });
  if (q.isLoading) return <LoadingState />;
  if (q.error) return <ErrorState message={apiErrorMessage(q.error)} />;
  return (
    <ul className="grid grid-cols-1 gap-2 md:grid-cols-2" data-testid="inspector-incident-list">
      {q.data.map((i) => (
        <li key={i.incident_id}>
          <Link to={`/inspector/${i.incident_id}`} className="block rounded-sa-card border border-sa-line p-4 text-sa-label hover:border-sa-ink" data-testid={`inspector-pick-${i.incident_id}`}>
            <span className="font-semibold">{i.incident_id}</span> · {i.scenario}
          </Link>
        </li>
      ))}
    </ul>
  );
};

const Inspector = ({ incidentId }) => {
  const api = useApi();
  const live = useLiveUpdates();
  const [params] = useSearchParams();
  const focus = params.get("hospital");
  const q = useQuery({ queryKey: ["evidence", incidentId], queryFn: () => api("get", `/incidents/${incidentId}/evidence`), retry: false });
  useEffect(() => {
    if (focus && q.data) {
      document.getElementById(`inspector-${focus}`)?.scrollIntoView({ block: "start" });
    }
  }, [focus, q.data]);
  if (q.isLoading) return <LoadingState label="Evaluating evidence" />;
  if (q.error) return <ErrorState message={apiErrorMessage(q.error)} id="inspector-error" />;
  const d = q.data;
  return (
    <>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <PageHeader id="inspector" title={`Evidence inspector · ${d.incident_id}`}
          subtitle={`Required: ${d.requirements.length ? d.requirements.map(capabilityLabel).join(", ") : "none set (broad set)"} · evaluated ${hhmm(d.evaluated_at)} on the server`} />
        <LiveIndicator status={live} />
      </div>
      <p className="mb-4 text-sa-caption text-sa-muted-strong">Four dimensions are tracked separately. Overall label precedence: Revoked, Conflicting, Expired, Acknowledged, Reported, Cached, Unknown. Expiry is recomputed on every read. Synthetic data; evidence labels describe records, not bed or staff availability.</p>
      <Link to={`/incidents/${d.incident_id}`} className="mb-4 inline-block text-sa-label underline underline-offset-4" data-testid="inspector-open-incident">Open incident {d.incident_id}</Link>
      {d.hospitals.length ? (
        <ul className="flex flex-col gap-4" data-testid="inspector-list">{d.hospitals.map((e) => <InspectorCard key={e.hospital_id} e={e} focused={e.hospital_id === focus} />)}</ul>
      ) : <EmptyState id="inspector-empty" title="No permitted hospitals" message="No hospital declares every required capability (ABSTAIN R0)." />}
    </>
  );
};

export default function EvidenceInspector() {
  const { incidentId } = useParams();
  const valid = /^INC-\d{4}$/.test(incidentId || "");
  return (
    <section data-testid="screen-inspector">
      {valid ? <Inspector incidentId={incidentId} /> : (
        <>
          <PageHeader id="inspector" title="Evidence inspector" subtitle="Choose an incident to see why each hospital carries its evidence label." />
          <IncidentPicker />
        </>
      )}
    </section>
  );
}
