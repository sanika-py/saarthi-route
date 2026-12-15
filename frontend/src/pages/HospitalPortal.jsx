import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ShieldAlert } from "lucide-react";
import { useApi, apiErrorMessage } from "../api/client";
import { useMe } from "../components/auth/AuthGate";
import { PageHeader } from "./ScreenPending";
import { SectionHeader } from "../components/SectionHeader";
import { SecondaryButton } from "../components/PrimaryButton";
import { RequestCard } from "../components/RequestCard";
import { RestrictionForm } from "../components/RestrictionForm";
import { LoadingState, EmptyState, ErrorState } from "../components/StateViews";
import { useLiveUpdates, LiveIndicator } from "../hooks/useLiveUpdates";
import { PORTAL_DISCLAIMER, capabilityLabel, hhmm } from "../constants/saarthi";

const Disclaimer = () => (
  <p className="flex items-start gap-2 rounded-sa-card bg-sa-sky p-4 text-sa-label font-medium" data-testid="portal-disclaimer">
    <ShieldAlert size={18} className="mt-0.5 shrink-0" aria-hidden="true" />
    {PORTAL_DISCLAIMER}
  </p>
);

const Restrictions = ({ data }) => {
  const [open, setOpen] = useState(false);
  return (
    <section data-testid="restrictions-section">
      <SectionHeader title="Service restrictions" />
      {data.restrictions.length > 0 && (
        <ul className="mb-3 flex flex-col gap-2" data-testid="restrictions-list">
          {data.restrictions.map((r) => (
            <li key={r.version} className="rounded-sa-small border border-sa-ink p-3 text-sa-label" data-testid={`restriction-${r.version}`}>
              <span className="font-semibold">v{r.version}</span> · {r.scope}
              {r.capabilities_affected.length > 0 && <> · {r.capabilities_affected.map(capabilityLabel).join(", ")}</>}
              <span className="block text-sa-caption text-sa-muted-strong">Reported {hhmm(r.reported_at)} · {r.affected_incidents.length} linked incident(s) notified</span>
            </li>
          ))}
        </ul>
      )}
      {open ? <RestrictionForm hospitalId={data.hospital_id} onDone={() => setOpen(false)} /> : (
        <SecondaryButton onClick={() => setOpen(true)} data-testid="report-restriction-button">Report a service restriction</SecondaryButton>
      )}
    </section>
  );
};

const Portal = () => {
  const api = useApi();
  const live = useLiveUpdates();
  const q = useQuery({ queryKey: ["hospital-requests"], queryFn: () => api("get", "/hospital/requests") });
  if (q.isLoading) return <LoadingState label="Loading requests" />;
  if (q.error) return <ErrorState message={apiErrorMessage(q.error)} id="portal-error" />;
  const d = q.data;
  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <PageHeader id="hospital" title="Reception portal" subtitle={`${d.hospital_name || d.hospital_id} · ${d.hospital_id}`} />
        <LiveIndicator status={live} />
      </div>
      <Disclaimer />
      <section>
        <SectionHeader title={`Incoming requests (${d.requests.length})`} />
        {d.requests.length ? (
          <ul className="flex flex-col gap-4" data-testid="request-list">{d.requests.map((r) => <RequestCard key={r.request_id} request={r} />)}</ul>
        ) : (
          <EmptyState id="requests-empty" title="No incoming requests" message="Requests for your hospital appear here as soon as a dispatcher sends one." />
        )}
      </section>
      <Restrictions data={d} />
    </div>
  );
};

export default function HospitalPortal() {
  const me = useMe();
  return (
    <section className="mx-auto w-full max-w-2xl" data-testid="screen-hospital">
      {me?.role === "HOSPITAL_COORDINATOR" ? <Portal /> : (
        <>
          <PageHeader id="hospital" title="Reception portal" />
          <EmptyState id="portal-not-coordinator" title="For hospital coordinators" message="This portal is used by a hospital's coordinator. An administrator links a coordinator account to one hospital." />
        </>
      )}
    </section>
  );
}
