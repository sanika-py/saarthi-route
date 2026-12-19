import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ClerkProvider, useAuth } from "@clerk/react";
import { AuthBridgeProvider, DemoAuthProvider } from "./DemoAuth";

const appearance = {
  variables: {
    colorPrimary: "#080808",
    colorPrimaryForeground: "#FFFFFF",
    colorBackground: "#FFFFFF",
    colorForeground: "#080808",
    fontFamily: "Lexend, system-ui, sans-serif",
    borderRadius: "12px",
  },
};

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || "";
const ENV_DEMO_MODE = String(process.env.REACT_APP_DEMO_MODE || "").toLowerCase() === "true";

const ClerkTokenBridge = ({ children }) => {
  const { getToken } = useAuth();
  const value = useMemo(
    () => ({
      isDemoMode: false,
      getHeaders: async () => {
        const token = await getToken();
        return token ? { Authorization: `Bearer ${token}` } : {};
      },
      getWsToken: async () => (await getToken()) || "",
    }),
    [getToken],
  );
  return <AuthBridgeProvider value={value}>{children}</AuthBridgeProvider>;
};

// Starts Clerk from the backend's runtime config in production, or bypasses Clerk cleanly in DEMO_MODE.
export default function ClerkAuthProvider({ children }) {
  const navigate = useNavigate();
  const [config, setConfig] = useState(() => (ENV_DEMO_MODE ? { demo_mode: true } : null));
  const [unavailable, setUnavailable] = useState(false);

  useEffect(() => {
    if (ENV_DEMO_MODE) return undefined;
    let cancelled = false;
    const load = async (attempt = 0) => {
      try {
        const cfg = await (await fetch(`${BACKEND_URL}/api/clerk/config`)).json();
        if (cfg.demo_mode || cfg.enabled) return cancelled || setConfig(cfg);
      } catch {}
      if (cancelled) return;
      if (attempt >= 20) return setUnavailable(true);
      setTimeout(() => load(attempt + 1), 1500);
    };
    load();
    return () => { cancelled = true; };
  }, []);

  if (unavailable) return <p style={{ padding: 24 }}>Sign-in is unavailable right now. Refresh the page to try again.</p>;
  if (!config) return null;
  if (config.demo_mode) return <DemoAuthProvider>{children}</DemoAuthProvider>;
  return (
    <ClerkProvider
      publishableKey={config.publishable_key}
      proxyUrl={config.proxy_url || undefined}
      appearance={appearance}
      routerPush={(to) => navigate(to)}
      routerReplace={(to) => navigate(to, { replace: true })}
      signInUrl="/sign-in"
      signUpUrl="/sign-up"
      signInFallbackRedirectUrl="/"
      signUpFallbackRedirectUrl="/"
      afterSignOutUrl="/"
    >
      <ClerkTokenBridge>{children}</ClerkTokenBridge>
    </ClerkProvider>
  );
}
