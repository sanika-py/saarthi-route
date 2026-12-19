import { useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { DEMO_PROFILES, useDemoAuth } from "./auth/DemoAuth";
import { homeFor } from "./navItems";

const ROLE_OPTIONS = Object.values(DEMO_PROFILES);

export const DemoRoleSwitcher = ({ compact = false }) => {
  const { isDemoMode, role, setDemoRole } = useDemoAuth();
  const navigate = useNavigate();
  const qc = useQueryClient();

  if (!isDemoMode) return null;

  const onChange = (e) => {
    const nextRole = e.target.value;
    setDemoRole(nextRole);
    qc.invalidateQueries();
    navigate(homeFor(nextRole));
  };

  if (compact) {
    return (
      <div
        data-testid="demo-role-bar"
        className="flex items-center justify-between gap-3 border-b border-sa-line bg-sa-white px-4 py-2 lg:hidden"
      >
        <label htmlFor="demo-role-mobile" className="text-sa-caption font-medium text-sa-muted-strong">
          Demo role
        </label>
        <select
          id="demo-role-mobile"
          data-testid="demo-role-select-mobile"
          value={role}
          onChange={onChange}
          aria-label="Switch demo role"
          className="min-h-[36px] rounded-sa-small border border-sa-line bg-sa-white px-2.5 text-sa-caption font-medium text-sa-ink"
        >
          {ROLE_OPTIONS.map((p) => (
            <option key={p.role} value={p.role}>
              {p.label}
            </option>
          ))}
        </select>
      </div>
    );
  }

  return (
    <div className="border-t border-sa-line px-6 py-4" data-testid="rail-demo-role">
      <label
        htmlFor="demo-role-select"
        className="block text-sa-caption font-medium text-sa-muted-strong"
      >
        Demo role
      </label>
      <select
        id="demo-role-select"
        data-testid="demo-role-select"
        value={role}
        onChange={onChange}
        aria-label="Switch demo role"
        className="mt-1.5 min-h-[40px] w-full rounded-sa-small border border-sa-line bg-sa-white px-3 text-sa-label font-medium text-sa-ink"
      >
        {ROLE_OPTIONS.map((p) => (
          <option key={p.role} value={p.role}>
            {p.label}
          </option>
        ))}
      </select>
      <p className="mt-1.5 text-sa-caption text-sa-muted-strong" data-testid="rail-user-role">
        {role}
        {DEMO_PROFILES[role]?.hospital_id ? ` · ${DEMO_PROFILES[role].hospital_id}` : ""}
      </p>
    </div>
  );
};
