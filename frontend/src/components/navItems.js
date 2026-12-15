import { LayoutDashboard, Building2, Ambulance, ScanSearch, FlaskConical, ClipboardCheck, Palette, Users } from "lucide-react";

export const NAV_ITEMS = [
  { to: "/console", match: "/console", label: "Operations console", short: "Console", icon: LayoutDashboard, id: "console" },
  { to: "/hospital", label: "Hospital portal", short: "Hospital", icon: Building2, id: "hospital" },
  { to: "/ambulance/unassigned", match: "/ambulance", label: "Ambulance status", short: "Crew", icon: Ambulance, id: "ambulance" },
  { to: "/inspector/unselected", match: "/inspector", label: "Evidence inspector", short: "Evidence", icon: ScanSearch, id: "inspector" },
  { to: "/evaluation", label: "Evaluation", short: "Eval", icon: FlaskConical, id: "evaluation" },
  { to: "/outcomes", label: "Outcomes", short: "Outcomes", icon: ClipboardCheck, id: "outcomes" },
  { to: "/admin/users", label: "Users and roles", short: "Users", icon: Users, id: "users", roles: ["ADMIN"] },
  { to: "/design", label: "Design system", short: "Design", icon: Palette, id: "design", devOnly: true },
];

export const navFor = (role) => NAV_ITEMS.filter((i) => !i.roles || i.roles.includes(role));

export const isNavActive = (item, pathname) => {
  const base = item.match || item.to;
  return pathname === base || pathname.startsWith(`${base}/`);
};
