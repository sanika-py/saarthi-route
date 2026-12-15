import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useApi, apiErrorMessage } from "../api/client";
import { useMe } from "../components/auth/AuthGate";
import { PageHeader } from "./ScreenPending";
import { AmbulanceView } from "../components/AmbulanceView";
import { EmptyState, ErrorState, LoadingState } from "../components/StateViews";
import { useLiveUpdates } from "../hooks/useLiveUpdates";

const VIEWERS = ["AMBULANCE_VIEWER", "DISPATCHER", "MEDICAL_CONTROL", "ADMIN"];
const cacheKey = (id) => `saarthi-ambulance-${id}`;
const readCache = (id) => {
  try {
    return JSON.parse(localStorage.getItem(cacheKey(id)));
  } catch {
    return null;
  }
};

const useOnline = () => {
  const [online, setOnline] = useState(navigator.onLine);
  useEffect(() => {
    const up = () => setOnline(true);
    const down = () => setOnline(false);
    window.addEventListener("online", up);
    window.addEventListener("offline", down);
    return () => {
      window.removeEventListener("online", up);
      window.removeEventListener("offline", down);
    };
  }, []);
  return online;
};

const useNow = (ms) => {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), ms);
    return () => clearInterval(t);
  }, [ms]);
  return now;
};

const LiveStatus = ({ id }) => {
  const api = useApi();
  const live = useLiveUpdates();
  const online = useOnline();
  const now = useNow(15000);
  const q = useQuery({ queryKey: ["ambulance", id], queryFn: () => api("get", `/ambulance/${id}/status`), refetchInterval: 15000, retry: 1 });
  useEffect(() => {
    if (q.data) {
      localStorage.setItem(cacheKey(id), JSON.stringify({ data: q.data, at: q.dataUpdatedAt }));
    }
  }, [q.data, q.dataUpdatedAt, id]);
  const httpError = q.error?.response;
  if (httpError) return <ErrorState message={apiErrorMessage(q.error)} id="ambulance-error" />;
  const offline = !online || q.isError;
  const cache = q.data ? { data: q.data, at: q.dataUpdatedAt } : readCache(id);
  if (!cache && q.isLoading) return <LoadingState label="Loading ambulance status" />;
  const cachedAge = offline && cache ? Math.max(0, Math.round((now - cache.at) / 60000)) : null;
  const connectivity = offline ? "offline" : live === "live" ? "online" : "reconnecting";
  return <AmbulanceView ambulanceId={id} data={cache?.data} connectivity={connectivity} cachedAge={cachedAge} />;
};

export default function AmbulanceStatus() {
  const { id } = useParams();
  const me = useMe();
  const valid = /^AMB-\d{2}$/.test(id || "");
  return (
    <section className="mx-auto w-full max-w-4xl" data-testid="screen-ambulance">
      {!VIEWERS.includes(me?.role) ? (
        <>
          <PageHeader id="ambulance-denied" title="Ambulance status" />
          <EmptyState id="ambulance-not-permitted" title="Not available for your role" message="Ambulance status is for crews, dispatchers and medical control." />
        </>
      ) : valid ? <LiveStatus id={id} /> : (
        <>
          <PageHeader id="ambulance" title="Ambulance status" subtitle="Read-only. Open it from an incident, or go to /ambulance/AMB-07 for a crew." />
          <EmptyState id="ambulance-unassigned" title="No ambulance selected" message="Each incident page links to its ambulance's status view." />
        </>
      )}
    </section>
  );
}
