import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Toaster } from "sonner";
import ClerkAuthProvider from "./components/auth/ClerkAuthProvider";
import { AuthGate } from "./components/auth/AuthGate";
import { AppShell, BareShell } from "./components/AppShell";
import Login, { Register } from "./pages/Login";
import ScreenPending from "./pages/ScreenPending";
import DesignGallery from "./pages/DesignGallery";
import UsersAdmin from "./pages/UsersAdmin";
import Console from "./pages/Console";
import IncidentDetail from "./pages/IncidentDetail";
import IncidentForm from "./pages/IncidentForm";

const PENDING = [
  { path: "/hospital", id: "hospital", title: "Hospital reception portal", subtitle: "Incoming reception requests for your hospital.", step: "06" },
  { path: "/ambulance/:id", id: "ambulance", title: "Ambulance status", subtitle: "Approved destination, route and ETA. Read-only.", step: "06" },
  { path: "/inspector/:incidentId", id: "inspector", title: "Evidence inspector", subtitle: "Why each hospital carries its evidence label.", step: "07" },
  { path: "/evaluation", id: "evaluation", title: "Simulation and evaluation", subtitle: "Baselines B1–B5 against UERP 2.0, measured results only.", step: "10" },
  { path: "/outcomes", id: "outcomes", title: "Outcome reconciliation", subtitle: "Arrival, handover and mismatch records.", step: "10" },
];

function App() {
  return (
    <BrowserRouter>
      <ClerkAuthProvider>
        <Toaster position="top-center" />
        <Routes>
          <Route element={<BareShell />}>
            <Route path="/sign-in/*" element={<Login />} />
            <Route path="/sign-up/*" element={<Register />} />
          </Route>
          <Route path="/login" element={<Navigate to="/sign-in" replace />} />
          <Route element={<AuthGate />}>
            <Route element={<AppShell />}>
              <Route path="/" element={<Navigate to="/console" replace />} />
              {PENDING.map((p) => (
                <Route key={p.id} path={p.path} element={<ScreenPending {...p} />} />
              ))}
              <Route path="/console" element={<Console />} />
              <Route path="/incidents/new" element={<IncidentForm />} />
              <Route path="/incidents/:id" element={<IncidentDetail />} />
              <Route path="/admin/users" element={<UsersAdmin />} />
              <Route path="/design" element={<DesignGallery />} />
              <Route
                path="*"
                element={<ScreenPending id="not-found" title="Page not found" subtitle="This address does not match a SAARTHI screen." step="—" />}
              />
            </Route>
          </Route>
        </Routes>
      </ClerkAuthProvider>
    </BrowserRouter>
  );
}

export default App;
