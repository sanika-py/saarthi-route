import { LayoutDashboard, Building2, Ambulance, ScanSearch, FlaskConical, ClipboardCheck, Palette, Users } from "lucide-react";

const OPS = ["DISPATCHER", "MEDICAL_CONTROL", "ADMIN"];

export const NAV_ITEMS = [
  { to: "/console", match: "/console", label: "Operations console", short: "Console", icon: LayoutDashboard, id: "console", roles: OPS },
  { to: "/hospital", label: "Hospital portal", short: "Hospital", icon: Building2, id: "hospital", roles: ["HOSPITAL_COORDINATOR"] },
  { to: "/ambulance/unassigned", match: "/ambulance", label: "Ambulance status", short: "Crew", icon: Ambulance, id: "ambulance", roles: ["AMBULANCE_VIEWER", ...OPS] },
  { to: "/inspector/unselected", match: "/inspector", label: "Evidence inspector", short: "Evidence", icon: ScanSearch, id: "inspector", roles: OPS },
  { to: "/evaluation", label: "Evaluation", short: "Eval", icon: FlaskConical, id: "evaluation" },
  { to: "/outcomes", label: "Outcomes", short: "Outcomes", icon: ClipboardCheck, id: "outcomes" },
  { to: "/admin/users", label: "Users and roles", short: "Users", icon: Users, id: "users", roles: ["ADMIN"] },
  { to: "/design", label: "Design system", short: "Design", icon: Palette, id: "design", devOnly: true },
];

export const navFor = (role) => NAV_ITEMS.filter((i) => !i.roles || i.roles.includes(role));

export const homeFor = (role) => (role === "HOSPITAL_COORDINATOR" ? "/hospital" : role === "AMBULANCE_VIEWER" ? "/ambulance/unassigned" : "/console");

export const isNavActive = (item, pathname) => {
  const base = item.match || item.to;
  return pathname === base || pathname.startsWith(`${base}/`);
};
