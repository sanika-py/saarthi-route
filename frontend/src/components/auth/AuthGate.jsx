import { createContext, useContext } from "react";
import { Navigate, Outlet } from "react-router-dom";
import { Show, useClerk } from "@clerk/react";
import { useQuery } from "@tanstack/react-query";
import { useApi, apiErrorMessage } from "../../api/client";
import { useDemoAuth } from "./DemoAuth";
import { LoadingState, ErrorState, EmptyState } from "../StateViews";
import { DemoBanner } from "../DemoBanner";
import { PrimaryButton } from "../PrimaryButton";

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

const AccessPending = ({ me }) => {
  const { signOut } = useClerk();
  return (
    <Centered>
      <div className="rounded-sa-large border border-sa-line bg-sa-white p-2">
        <EmptyState
          id="access-pending"
          title="Access pending"
          message={`You are signed in as ${me.email || "this account"}. An administrator must assign your role (and hospital, for coordinators) before you can use SAARTHI.`}
          action={<PrimaryButton onClick={() => signOut()} data-testid="pending-sign-out">Sign out</PrimaryButton>}
        />
      </div>
    </Centered>
  );
};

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

export const AuthGate = () => {
  const { isDemoMode, member } = useDemoAuth();
  if (isDemoMode && member) {
    return (
      <MeContext.Provider value={member}>
        <Outlet />
      </MeContext.Provider>
    );
  }
  return (
    <>
      <Show when="signed-out"><Navigate to="/sign-in" replace /></Show>
      <Show when="signed-in"><MemberGate /></Show>
    </>
  );
};
