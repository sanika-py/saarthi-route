import { NavLink, useLocation } from "react-router-dom";
import { UserButton } from "@clerk/react";
import { navFor, isNavActive } from "./navItems";
import { useMe } from "./auth/AuthGate";
import { useDemoAuth } from "./auth/DemoAuth";
import { DemoRoleSwitcher } from "./DemoRoleSwitcher";

export const SideRail = () => {
  const { pathname } = useLocation();
  const me = useMe();
  const { isDemoMode } = useDemoAuth();
  return (
    <aside
      data-testid="side-rail"
      className="hidden w-[var(--rail-width)] shrink-0 flex-col border-r border-sa-line bg-sa-white lg:flex"
    >
      <div className="px-6 pb-6 pt-7">
        <p className="text-sa-section font-bold tracking-tight" data-testid="brand-wordmark">SAARTHI</p>
        <p className="mt-1 text-sa-caption text-sa-muted-strong">Every second. A better decision.</p>
      </div>
      <nav aria-label="Primary" className="flex-1 px-3">
        <ul className="flex flex-col gap-1">
          {navFor(me?.role).map((item) => {
            const active = isNavActive(item, pathname);
            const Icon = item.icon;
            return (
              <li key={item.id}>
                <NavLink
                  to={item.to}
                  data-testid={`rail-link-${item.id}`}
                  aria-current={active ? "page" : undefined}
                  className={`flex min-h-[var(--touch-target)] items-center gap-3 rounded-sa-small px-3 text-sa-label font-medium transition-colors duration-150 ${
                    active ? "bg-sa-ink text-sa-white" : "text-sa-ink hover:bg-sa-line"
                  }`}
                >
                  <Icon size={18} strokeWidth={1.75} aria-hidden="true" />
                  <span>{item.label}</span>
                  {item.devOnly && (
                    <span className={`ml-auto text-sa-caption ${active ? "text-sa-white" : "text-sa-muted-strong"}`}>dev</span>
                  )}
                </NavLink>
              </li>
            );
          })}
        </ul>
      </nav>
      {isDemoMode ? (
        <DemoRoleSwitcher />
      ) : (
        <div className="flex items-center gap-3 border-t border-sa-line px-6 py-4" data-testid="rail-user">
          <UserButton />
          <div className="min-w-0">
            <p className="truncate text-sa-caption font-medium" data-testid="rail-user-email">{me?.email}</p>
            <p className="text-sa-caption text-sa-muted-strong" data-testid="rail-user-role">{me?.role}{me?.hospital_id ? ` · ${me.hospital_id}` : ""}</p>
          </div>
        </div>
      )}
      <p className="px-6 pb-6 text-sa-caption text-sa-muted-strong">Synthetic data only. Decision support, not clinical judgement.</p>
    </aside>
  );
};
