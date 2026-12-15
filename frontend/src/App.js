import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AppShell, BareShell } from "./components/AppShell";
import Login from "./pages/Login";
import ScreenPending from "./pages/ScreenPending";
import DesignGallery from "./pages/DesignGallery";

const PENDING = [
  { path: "/console", id: "console", title: "Operations console", subtitle: "Incidents, candidate hospitals and the verification queue.", step: "05" },
  { path: "/hospital", id: "hospital", title: "Hospital reception portal", subtitle: "Incoming reception requests for your hospital.", step: "06" },
  { path: "/ambulance/:id", id: "ambulance", title: "Ambulance status", subtitle: "Approved destination, route and ETA. Read-only.", step: "06" },
  { path: "/inspector/:incidentId", id: "inspector", title: "Evidence inspector", subtitle: "Why each hospital carries its evidence label.", step: "07" },
  { path: "/evaluation", id: "evaluation", title: "Simulation and evaluation", subtitle: "Baselines B1–B5 against UERP 2.0, measured results only.", step: "10" },
  { path: "/outcomes", id: "outcomes", title: "Outcome reconciliation", subtitle: "Arrival, handover and mismatch records.", step: "10" },
];

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<BareShell />}>
          <Route path="/login" element={<Login />} />
        </Route>
        <Route element={<AppShell />}>
          <Route path="/" element={<Navigate to="/console" replace />} />
          {PENDING.map((p) => (
            <Route key={p.id} path={p.path} element={<ScreenPending {...p} />} />
          ))}
          <Route path="/design" element={<DesignGallery />} />
          <Route
            path="*"
            element={<ScreenPending id="not-found" title="Page not found" subtitle="This address does not match a SAARTHI screen." step="—" />}
          />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
