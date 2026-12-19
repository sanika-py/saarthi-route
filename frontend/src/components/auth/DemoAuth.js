import { createContext, useCallback, useContext, useMemo, useState } from "react";

export const DEMO_PROFILES = {
  DISPATCHER: {
    user_id: "demo_dispatcher",
    email: "demo.dispatcher@saarthi.local",
    role: "DISPATCHER",
    hospital_id: null,
    label: "Dispatcher",
  },
  HOSPITAL_COORDINATOR: {
    user_id: "demo_hospital_h01",
    email: "demo.hospital.h01@saarthi.local",
    role: "HOSPITAL_COORDINATOR",
    hospital_id: "H-01",
    label: "Hospital (H-01)",
  },
  AMBULANCE_VIEWER: {
    user_id: "demo_ambulance",
    email: "demo.ambulance@saarthi.local",
    role: "AMBULANCE_VIEWER",
    hospital_id: null,
    label: "Ambulance (AMB-02)",
  },
  MEDICAL_CONTROL: {
    user_id: "demo_medical_control",
    email: "demo.medctl@saarthi.local",
    role: "MEDICAL_CONTROL",
    hospital_id: null,
    label: "Medical Control",
  },
};

const STORAGE_KEY = "saarthi_demo_role";

const readInitialRole = () => {
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    if (saved && DEMO_PROFILES[saved]) return saved;
  } catch {}
  return "DISPATCHER";
};

const DemoAuthContext = createContext({
  isDemoMode: false,
  role: "DISPATCHER",
  member: null,
  setDemoRole: () => {},
});

const AuthBridgeContext = createContext({
  isDemoMode: false,
  getHeaders: async () => ({}),
  getWsToken: async () => "",
});

export const useDemoAuth = () => useContext(DemoAuthContext);
export const useAuthBridge = () => useContext(AuthBridgeContext);

export const AuthBridgeProvider = AuthBridgeContext.Provider;

export const DemoAuthProvider = ({ children }) => {
  const [role, setRoleState] = useState(readInitialRole);

  const setDemoRole = useCallback((nextRole) => {
    const valid = DEMO_PROFILES[nextRole] ? nextRole : "DISPATCHER";
    setRoleState(valid);
    try {
      window.localStorage.setItem(STORAGE_KEY, valid);
    } catch {}
  }, []);

  const member = DEMO_PROFILES[role] || DEMO_PROFILES.DISPATCHER;

  const demoValue = useMemo(
    () => ({ isDemoMode: true, role: member.role, member, setDemoRole }),
    [member, setDemoRole],
  );

  const bridgeValue = useMemo(
    () => ({
      isDemoMode: true,
      getHeaders: async () => {
        const headers = { "X-Demo-Role": member.role };
        if (member.hospital_id) headers["X-Demo-Hospital"] = member.hospital_id;
        return headers;
      },
      getWsToken: async () =>
        member.hospital_id ? `demo:${member.role}:${member.hospital_id}` : `demo:${member.role}`,
    }),
    [member],
  );

  return (
    <DemoAuthContext.Provider value={demoValue}>
      <AuthBridgeContext.Provider value={bridgeValue}>{children}</AuthBridgeContext.Provider>
    </DemoAuthContext.Provider>
  );
};
