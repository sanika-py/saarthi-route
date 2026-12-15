import { NavLink, useLocation } from "react-router-dom";
import { navFor, isNavActive } from "./navItems";
import { useMe } from "./auth/AuthGate";

export const BottomNav = () => {
  const { pathname } = useLocation();
  const me = useMe();
  const items = navFor(me?.role).filter((item) => !item.devOnly);
  return (
    <nav
      aria-label="Primary"
      data-testid="bottom-nav"
      className="shrink-0 border-t border-sa-line bg-sa-white pb-[env(safe-area-inset-bottom)] lg:hidden"
    >
      <ul className="grid" style={{ gridTemplateColumns: `repeat(${items.length}, minmax(0, 1fr))` }}>
        {items.map((item) => {
          const active = isNavActive(item, pathname);
          const Icon = item.icon;
          return (
            <li key={item.id}>
              <NavLink
                to={item.to}
                aria-label={item.label}
                aria-current={active ? "page" : undefined}
                data-testid={`bottom-link-${item.id}`}
                className="flex min-h-[56px] flex-col items-center justify-center gap-1 px-1"
              >
                <span
                  className={`flex h-7 w-11 items-center justify-center rounded-sa-small transition-colors duration-150 ${
                    active ? "bg-sa-ink text-sa-white" : "text-sa-ink"
                  }`}
                >
                  <Icon size={18} strokeWidth={1.75} aria-hidden="true" />
                </span>
                <span className={`text-sa-nav ${active ? "font-semibold text-sa-ink" : "text-sa-muted-strong"}`}>
                  {item.short}
                </span>
              </NavLink>
            </li>
          );
        })}
      </ul>
    </nav>
  );
};
