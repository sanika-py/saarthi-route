import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { useApi, apiErrorMessage } from "../api/client";
import { useMe } from "../components/auth/AuthGate";
import { PageHeader } from "./ScreenPending";
import { PrimaryButton } from "../components/PrimaryButton";
import { LoadingState, ErrorState, EmptyState } from "../components/StateViews";

const selectCls = "min-h-[var(--touch-target)] rounded-sa-small border border-sa-line bg-sa-white px-3 text-sa-label";

const UserRow = ({ user, roles, hospitals, onSaved }) => {
  const api = useApi();
  const [role, setRole] = useState(user.role);
  const [hospitalId, setHospitalId] = useState(user.hospital_id || "");
  const [saving, setSaving] = useState(false);
  const dirty = role !== user.role || (role === "HOSPITAL_COORDINATOR" && hospitalId !== (user.hospital_id || ""));
  const save = async () => {
    setSaving(true);
    try {
      await api("patch", `/users/${user.user_id}/role`, { role, hospital_id: role === "HOSPITAL_COORDINATOR" ? hospitalId : null });
      toast.success(`Role saved for ${user.email || user.user_id}`);
      onSaved();
    } catch (e) {
      toast.error(apiErrorMessage(e));
    } finally {
      setSaving(false);
    }
  };
  return (
    <li className="flex flex-col gap-3 py-4 md:flex-row md:items-center md:gap-4" data-testid={`user-row-${user.user_id}`}>
      <div className="min-w-0 flex-1">
        <p className="truncate text-sa-body font-medium">{user.email || "No email"}</p>
        <p className="truncate text-sa-caption text-sa-muted-strong">{user.user_id}</p>
      </div>
      <select aria-label="Role" className={selectCls} value={role} onChange={(e) => setRole(e.target.value)} data-testid={`user-role-select-${user.user_id}`}>
        {roles.map((r) => <option key={r} value={r}>{r === "PENDING" ? "PENDING (no access)" : r}</option>)}
      </select>
      {role === "HOSPITAL_COORDINATOR" && (
        <select aria-label="Hospital" className={selectCls} value={hospitalId} onChange={(e) => setHospitalId(e.target.value)} data-testid={`user-hospital-select-${user.user_id}`}>
          <option value="">Choose hospital</option>
          {hospitals.map((h) => <option key={h.hospital_id} value={h.hospital_id}>{h.hospital_id} · {h.name}</option>)}
        </select>
      )}
      <PrimaryButton onClick={save} loading={saving} disabled={!dirty} data-testid={`user-save-${user.user_id}`}>Save</PrimaryButton>
    </li>
  );
};

export default function UsersAdmin() {
  const me = useMe();
  if (me?.role !== "ADMIN") {
    return (
      <section data-testid="screen-users">
        <PageHeader id="users" title="Users and roles" />
        <ErrorState id="users-forbidden" title="Administrators only" message="Your role does not permit managing users." />
      </section>
    );
  }
  return <UsersAdminBody />;
}

function UsersAdminBody() {
  const api = useApi();
  const qc = useQueryClient();
  const users = useQuery({ queryKey: ["users"], queryFn: () => api("get", "/users"), retry: false });
  const hospitals = useQuery({ queryKey: ["hospitals"], queryFn: () => api("get", "/hospitals"), retry: false });
  let body;
  if (users.isLoading || hospitals.isLoading) body = <LoadingState label="Loading users" />;
  else if (users.error || hospitals.error) body = <ErrorState message={apiErrorMessage(users.error || hospitals.error)} />;
  else if (!users.data.users.length) body = <EmptyState title="No users yet" message="People appear here after their first sign-in." />;
  else body = (
    <ul className="divide-y divide-sa-line rounded-sa-card border border-sa-line bg-sa-white px-5" data-testid="users-list">
      {users.data.users.map((u) => (
        <UserRow key={u.user_id} user={u} roles={users.data.roles} hospitals={hospitals.data} onSaved={() => qc.invalidateQueries({ queryKey: ["users"] })} />
      ))}
    </ul>
  );
  return (
    <section data-testid="screen-users">
      <PageHeader id="users" title="Users and roles" subtitle="Assign a role to each person. PENDING means no access. Coordinators are tied to one hospital." />
      {body}
    </section>
  );
}
