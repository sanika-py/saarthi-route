import { useSearchParams, Link, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { useApi, apiErrorMessage } from "../api/client";
import { useMe } from "../components/auth/AuthGate";
import { PageHeader } from "./ScreenPending";
import { IncidentCard } from "../components/IncidentCard";
import { CandidateCard } from "../components/CandidateCard";
import { VerificationQueue } from "../components/VerificationQueue";
import { MapView } from "../components/MapView";
import { SectionHeader } from "../components/SectionHeader";
import { PrimaryButton } from "../components/PrimaryButton";
import { LoadingState, EmptyState, ErrorState } from "../components/StateViews";
import { useLiveUpdates, LiveIndicator } from "../hooks/useLiveUpdates";
import { capabilityLabel, EVENT_TEXT } from "../constants/saarthi";
import { usePortalAction } from "../hooks/usePortalAction";

const Panel = ({ query, empty, children }) => {
  if (query.isLoading) return <LoadingState />;
  if (query.error) return <ErrorState message={apiErrorMessage(query.error)} />;
  if (empty) return empty;
  return children;
};

const Counter = ({ label, value, id }) => (
  <div className="rounded-sa-card border border-sa-line bg-sa-white p-4">
    <p className="text-sa-caption text-sa-muted-strong">{label}</p>
    <p className="text-sa-metric font-semibold" data-testid={`counter-${id}`}>{value ?? "—"}</p>
  </div>
);

const DestinationCard = ({ incident, candidates }) => {
  const dest = candidates.find((c) => c.is_current_destination);
  return (
    <div className="rounded-sa-card bg-sa-lavender p-5" data-testid="destination-card">
      <p className="text-sa-label font-medium">Current authorised destination</p>
      {incident.current_destination_id ? (
        <p className="mt-2 text-sa-section font-semibold">{dest ? dest.name : incident.current_destination_id}</p>
      ) : (
        <p className="mt-2 text-sa-body" data-testid="destination-none">None recorded. The ambulance proceeds under the existing protocol; it never waits for SAARTHI.</p>
      )}
      <Link to={`/incidents/${incident.incident_id}`} className="mt-3 inline-block text-sa-label font-medium underline underline-offset-4" data-testid="open-incident-detail">
        Open incident {incident.incident_id}
      </Link>
    </div>
  );
};

const RouteCard = ({ incident, candidates }) => {
  const api = useApi();
  const dest = candidates.find((c) => c.is_current_destination);
  const routeQ = useQuery({
    queryKey: ["routing", incident.incident_id],
    queryFn: () => api("get", `/routing/${incident.incident_id}`),
    enabled: !!incident.current_destination_id,
    retry: false,
  });
  const r = routeQ.data?.route;
  return (
    <div className="rounded-sa-card bg-sa-mint p-5" data-testid="route-card">
      <p className="text-sa-label font-medium">Route and ETA</p>
      {r ? (
        <>
          <p className="mt-2 text-sa-metric font-semibold" data-testid="route-eta">{r.eta_min_low}–{r.eta_min_high} min</p>
          <p className="mt-1 text-sa-caption font-medium" data-testid="route-source-label">{r.source_label}</p>
        </>
      ) : dest ? (
        <p className="mt-2 text-sa-metric font-semibold">{dest.route.eta_min_low}–{dest.route.eta_min_high} min</p>
      ) : (
        <p className="mt-2 text-sa-body">No destination yet. Candidate ETAs below are stored estimates.</p>
      )}
      <p className="mt-2 text-sa-caption">Route source: stored estimate unless OSRM is enabled. Never live traffic.</p>
    </div>
  );
};

const IncidentPanels = ({ incident }) => {
  const api = useApi();
  const me = useMe();
  const { run, busy } = usePortalAction();
  const sendRequest = (hospital_id) => run("REQ", `/incidents/${incident.incident_id}/reception-requests`, { hospital_id },
    `Reception request sent to ${hospital_id}. The ambulance does not wait for a reply.`);
  const cand = useQuery({ queryKey: ["candidates", incident.incident_id], queryFn: () => api("get", `/incidents/${incident.incident_id}/candidates`) });
  const list = cand.data?.candidates || [];
  return (
    <div className="flex min-w-0 flex-col gap-6">
      <Panel query={cand}>
        <MapView incident={incident} candidates={list} />
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <DestinationCard incident={incident} candidates={list} />
          <RouteCard incident={incident} candidates={list} />
        </div>
        <section>
          <SectionHeader title={`Permitted hospitals (${list.length})`} />
          <p className="mb-3 text-sa-caption text-sa-muted-strong">
            {cand.data?.broad_set ? "No capability requirement set: broad set (all hospitals with general emergency care)." : `Required: ${cand.data?.requirements.map(capabilityLabel).join(", ")}.`}
            {" "}Evidence labels come from the Evidence Engine, recomputed on every read.
          </p>
          {cand.data?.abstain ? (
            <div className="rounded-sa-card bg-sa-ink p-5 text-sa-white" role="alert" data-testid="abstain-card">
              <p className="text-sa-label font-semibold">ABSTAIN · {cand.data.abstain.rule_id}</p>
              <p className="mt-1 text-sa-body">{cand.data.abstain.reason}</p>
            </div>
          ) : (
            <ul className="grid grid-cols-1 gap-3 xl:grid-cols-2" data-testid="candidate-list">
              {list.map((c) => <CandidateCard key={c.hospital_id} candidate={c} required={cand.data.requirements} incidentId={incident.incident_id}
                onRequest={me?.role === "DISPATCHER" ? sendRequest : undefined} requesting={!!busy} />)}
            </ul>
          )}
        </section>
      </Panel>
      <VerificationQueue incidentId={incident.incident_id} />
    </div>
  );
};

const AlertsList = ({ summary }) => (
  <section>
    <SectionHeader title="Operational alerts" />
    <Panel query={summary} empty={!summary.data?.alerts.length && <EmptyState id="alerts-empty" title="No alerts" message="Revocations, restrictions and unanswered requests appear here." />}>
      <ul className="flex flex-col gap-2" data-testid="alerts-list">
        {summary.data?.alerts.map((a) => (
          <li key={a.event_id} className={`rounded-sa-small border p-3 text-sa-label ${a.type === "REVOKE" ? "border-sa-ink bg-sa-ink text-sa-white" : "border-sa-line"}`} data-testid={`alert-${a.type.toLowerCase()}-${a.incident_id}-${a.version}`}>
            <span className="font-semibold">{EVENT_TEXT[a.type] || a.type}</span> · {a.hospital_id} · {a.incident_id}
          </li>
        ))}
      </ul>
    </Panel>
  </section>
);

export default function Console() {
  const api = useApi();
  const me = useMe();
  const navigate = useNavigate();
  const live = useLiveUpdates();
  const [params, setParams] = useSearchParams();
  const incidents = useQuery({ queryKey: ["incidents"], queryFn: () => api("get", "/incidents") });
  const summary = useQuery({ queryKey: ["summary"], queryFn: () => api("get", "/console/summary") });
  const list = incidents.data || [];
  const selectedId = params.get("incident") || list[0]?.incident_id;
  const selected = list.find((i) => i.incident_id === selectedId);
  return (
    <section data-testid="screen-console">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <PageHeader id="console" title="Operations console" subtitle="Decision support only. Destination changes need an authorised human decision." />
        <LiveIndicator status={live} />
      </div>
      <div className="mb-6 grid grid-cols-3 gap-3">
        <Counter id="active" label="Active incidents" value={summary.data?.active_incidents} />
        <Counter id="open-requests" label="Open verification requests" value={summary.data?.open_verification_requests} />
        <Counter id="alerts" label="Operational alerts" value={summary.data?.alerts.length} />
      </div>
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[340px_minmax(0,1fr)]">
        <aside className="flex flex-col gap-3" aria-label="Active incidents">
          {me?.role === "DISPATCHER" && (
            <PrimaryButton onClick={() => navigate("/incidents/new")} data-testid="new-incident-button" className="w-full">
              <span className="inline-flex items-center gap-2"><Plus size={18} aria-hidden="true" />New incident</span>
            </PrimaryButton>
          )}
          <Panel query={incidents} empty={!list.length && <EmptyState id="incidents-empty" title="No active incidents" message="Create an incident to begin." />}>
            <div className="flex flex-col gap-3" data-testid="incident-list">
              {list.map((i) => (
                <IncidentCard key={i.incident_id} incident={i} selected={i.incident_id === selectedId} onSelect={(id) => setParams({ incident: id })} />
              ))}
            </div>
          </Panel>
          <AlertsList summary={summary} />
        </aside>
        {selected ? <IncidentPanels incident={selected} /> : !incidents.isLoading && <EmptyState title="Select an incident" />}
      </div>
    </section>
  );
}
