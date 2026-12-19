import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Toaster } from "sonner";
import ClerkAuthProvider from "./components/auth/ClerkAuthProvider";
import { AuthGate } from "./components/auth/AuthGate";
import { AppShell, BareShell } from "./components/AppShell";
import Login, { Register } from "./pages/Login";
import ScreenPending, { PageHeader } from "./pages/ScreenPending";
import { EmptyState } from "./components/StateViews";
import DesignGallery from "./pages/DesignGallery";
import UsersAdmin from "./pages/UsersAdmin";
import Console from "./pages/Console";
import IncidentDetail from "./pages/IncidentDetail";
import IncidentForm from "./pages/IncidentForm";
import HospitalPortal from "./pages/HospitalPortal";
import AmbulanceStatus from "./pages/AmbulanceStatus";
import EvidenceInspector from "./pages/EvidenceInspector";
import OutcomeReconciliation from "./pages/OutcomeReconciliation";
import SimulationDashboard from "./pages/SimulationDashboard";
import { useMe } from "./components/auth/AuthGate";
import { useDemoAuth } from "./components/auth/DemoAuth";
import { homeFor } from "./components/navItems";

const Home = () => <Navigate to={homeFor(useMe()?.role)} replace />;
const AuthPageOrHome = ({ children }) => (useDemoAuth().isDemoMode ? <Navigate to="/" replace /> : children);

const OPS = ["DISPATCHER", "MEDICAL_CONTROL", "ADMIN"];
const OpsOnly = ({ children }) =>
  OPS.includes(useMe()?.role) ? children : (
    <section data-testid="screen-not-permitted">
      <PageHeader id="not-permitted" title="Not available for your role" />
      <EmptyState id="not-permitted" title="Not available for your role" message="This screen is for dispatchers, medical control and administrators." />
    </section>
  );

function App() {
  return (
    <BrowserRouter>
      <ClerkAuthProvider>
        <Toaster position="top-center" />
        <Routes>
          <Route element={<BareShell />}>
            <Route path="/sign-in/*" element={<AuthPageOrHome><Login /></AuthPageOrHome>} />
            <Route path="/sign-up/*" element={<AuthPageOrHome><Register /></AuthPageOrHome>} />
          </Route>
          <Route path="/login" element={<AuthPageOrHome><Navigate to="/sign-in" replace /></AuthPageOrHome>} />
          <Route element={<AuthGate />}>
            <Route element={<AppShell />}>
              <Route path="/" element={<Home />} />
              <Route path="/console" element={<OpsOnly><Console /></OpsOnly>} />
              <Route path="/hospital" element={<HospitalPortal />} />
              <Route path="/ambulance/:id" element={<AmbulanceStatus />} />
              <Route path="/inspector/:incidentId" element={<OpsOnly><EvidenceInspector /></OpsOnly>} />
              <Route path="/evaluation" element={<OpsOnly><SimulationDashboard /></OpsOnly>} />
              <Route path="/outcomes" element={<OpsOnly><OutcomeReconciliation /></OpsOnly>} />
              <Route path="/incidents/new" element={<OpsOnly><IncidentForm /></OpsOnly>} />
              <Route path="/incidents/:id" element={<OpsOnly><IncidentDetail /></OpsOnly>} />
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
