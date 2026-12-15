import { createContext, useContext } from "react";
import { Navigate, Outlet } from "react-router-dom";
import { Show, UserButton } from "@clerk/react";
import { useQuery } from "@tanstack/react-query";
import { useApi, apiErrorMessage } from "../../api/client";
import { LoadingState, ErrorState, EmptyState } from "../StateViews";
import { DemoBanner } from "../DemoBanner";

const MeContext = createContext(null);
export const useMe = () => useContext(MeContext);

const Centered = ({ children }) => (
  <div className="flex min-h-dvh flex-col bg-sa-backdrop">
    <DemoBanner />
    <div className="flex flex-1 items-center justify-center px-4 py-10">
      <div className="w-full max-w-md">{children}</div>
    </div>
  </div>
);

const AccessPending = ({ me }) => (
  <Centered>
    <EmptyState
      id="access-pending"
      title="Access pending"
      message={`You are signed in as ${me.email || "this account"}. An administrator must assign your role (and hospital, for coordinators) before you can use SAARTHI.`}
      action={<UserButton />}
    />
  </Centered>
);

const MemberGate = () => {
  const api = useApi();
  const { data, isLoading, error, refetch } = useQuery({ queryKey: ["me"], queryFn: () => api("get", "/me"), retry: 1 });
  if (isLoading) return <Centered><LoadingState label="Checking your access" id="me-loading" /></Centered>;
  if (error) return <Centered><ErrorState message={apiErrorMessage(error)} action={<button className="underline" onClick={() => refetch()}>Retry</button>} id="me-error" /></Centered>;
  if (data.role === "PENDING") return <AccessPending me={data} />;
  return (
    <MeContext.Provider value={data}>
      <Outlet />
    </MeContext.Provider>
  );
};

export const AuthGate = () => (
  <>
    <Show when="signed-out"><Navigate to="/sign-in" replace /></Show>
    <Show when="signed-in"><MemberGate /></Show>
  </>
);
