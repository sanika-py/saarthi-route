import { Outlet } from "react-router-dom";
import { DemoBanner } from "./DemoBanner";
import { SideRail } from "./SideRail";
import { BottomNav } from "./BottomNav";
import { useDemoAuth } from "./auth/DemoAuth";
import { DemoRoleSwitcher } from "./DemoRoleSwitcher";

export const AppShell = () => {
  const { isDemoMode } = useDemoAuth();
  return (
    <div className="flex h-dvh flex-col overflow-hidden bg-sa-white text-sa-ink" data-testid="app-shell">
      <a href="#main-content" className="sa-skip-link" data-testid="skip-link">
        Skip to content
      </a>
      <DemoBanner />
      {isDemoMode && <DemoRoleSwitcher compact />}
      <div className="flex min-h-0 flex-1">
        <SideRail />
        <main id="main-content" tabIndex={-1} className="min-w-0 flex-1 overflow-y-auto" data-testid="main-content">
          <div className="mx-auto w-full max-w-[var(--content-max)] px-4 py-6 sm:px-6 lg:px-10 lg:py-8">
            <Outlet />
          </div>
        </main>
      </div>
      <BottomNav />
    </div>
  );
};

export const BareShell = () => (
  <div className="flex min-h-dvh flex-col bg-sa-backdrop text-sa-ink" data-testid="bare-shell">
    <DemoBanner />
    <main id="main-content" className="flex flex-1 items-center justify-center px-4 py-10">
      <Outlet />
    </main>
  </div>
);
