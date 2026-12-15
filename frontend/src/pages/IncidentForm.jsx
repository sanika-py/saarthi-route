import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { useApi, apiErrorMessage } from "../api/client";
import { useMe } from "../components/auth/AuthGate";
import { PageHeader } from "./ScreenPending";
import { PrimaryButton } from "../components/PrimaryButton";
import { ErrorState } from "../components/StateViews";
import { ObservationsEditor, CapabilityPicker, emptyObservations } from "../components/IncidentEditors";
import { LOCALITIES, PRIORITIES, selectCls, inputCls } from "../constants/saarthi";

const Field = ({ label, children, htmlFor }) => (
  <div className="flex flex-col gap-1">
    <label htmlFor={htmlFor} className="text-sa-label font-medium">{label}</label>
    {children}
  </div>
);

export default function IncidentForm() {
  const api = useApi();
  const me = useMe();
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [form, setForm] = useState({ scenario: "", priority: "UNKNOWN", ambulance_id: "", locality: LOCALITIES[0].locality, lat: "", lng: "", capability_requirements: [] });
  const [observations, setObservations] = useState(emptyObservations);
  const [saving, setSaving] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  if (me?.role !== "DISPATCHER") return <ErrorState title="Dispatchers only" message="Your role cannot create incidents." id="incident-form-forbidden" />;

  const submit = async (e) => {
    e.preventDefault();
    const preset = LOCALITIES.find((l) => l.locality === form.locality);
    const location = preset
      ? { lat: preset.lat, lng: preset.lng, locality: preset.locality, data_source: "PUBLIC", location_reference: preset.ref }
      : { lat: Number(form.lat), lng: Number(form.lng), locality: "Custom point", data_source: "SYNTHETIC", location_reference: "Synthetic coordinate entered by dispatcher" };
    setSaving(true);
    try {
      const inc = await api("post", "/incidents", { scenario: form.scenario, priority: form.priority, ambulance_id: form.ambulance_id,
        capability_requirements: form.capability_requirements, observations, location });
      await qc.invalidateQueries({ queryKey: ["incidents"] });
      toast.success(`${inc.incident_id} created`);
      navigate(`/incidents/${inc.incident_id}`);
    } catch (err) {
      toast.error(apiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <section data-testid="screen-incident-new">
      <PageHeader id="incident-new" title="New incident" subtitle="Synthetic data only. A temporary ID is assigned; no patient name or ID is recorded." />
      <form onSubmit={submit} className="flex max-w-4xl flex-col gap-6 rounded-sa-card border border-sa-line bg-sa-white p-5 sm:p-6" data-testid="incident-form">
        <Field label="What is known (short, observable, no diagnosis)" htmlFor="f-scenario">
          <input id="f-scenario" className={inputCls} required maxLength={200} value={form.scenario} onChange={set("scenario")} data-testid="incident-scenario-input" />
        </Field>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <Field label="Priority" htmlFor="f-priority">
            <select id="f-priority" className={selectCls} value={form.priority} onChange={set("priority")} data-testid="incident-priority-select">
              {PRIORITIES.map((p) => <option key={p} value={p}>{p === "UNKNOWN" ? "Unknown" : p}</option>)}
            </select>
          </Field>
          <Field label="Ambulance (AMB-NN)" htmlFor="f-amb">
            <input id="f-amb" className={inputCls} required pattern="AMB-\d{2}" placeholder="AMB-12" value={form.ambulance_id} onChange={set("ambulance_id")} data-testid="incident-ambulance-input" />
          </Field>
          <Field label="Location" htmlFor="f-loc">
            <select id="f-loc" className={selectCls} value={form.locality} onChange={set("locality")} data-testid="incident-locality-select">
              {LOCALITIES.map((l) => <option key={l.locality} value={l.locality}>{l.locality} (public locality point)</option>)}
              <option value="__custom">Custom coordinates (synthetic)</option>
            </select>
          </Field>
        </div>
        {form.locality === "__custom" && (
          <div className="grid grid-cols-2 gap-4">
            <Field label="Latitude" htmlFor="f-lat"><input id="f-lat" type="number" step="any" min="18.85" max="19.35" required className={inputCls} value={form.lat} onChange={set("lat")} data-testid="incident-lat-input" /></Field>
            <Field label="Longitude" htmlFor="f-lng"><input id="f-lng" type="number" step="any" min="72.75" max="73.1" required className={inputCls} value={form.lng} onChange={set("lng")} data-testid="incident-lng-input" /></Field>
          </div>
        )}
        <ObservationsEditor value={observations} onChange={setObservations} />
        <CapabilityPicker value={form.capability_requirements} onChange={(v) => setForm({ ...form, capability_requirements: v })} />
        <div className="flex flex-wrap gap-3">
          <PrimaryButton type="submit" loading={saving} data-testid="incident-submit-button">Create incident</PrimaryButton>
          <button type="button" onClick={() => navigate("/console")} className="min-h-[var(--touch-target)] rounded-sa-pill border border-sa-ink px-6 text-sa-body" data-testid="incident-cancel-button">Cancel</button>
        </div>
      </form>
    </section>
  );
}
