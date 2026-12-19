import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { useApi, apiErrorMessage } from "../api/client";
import { useMe } from "../components/auth/AuthGate";
import { PageHeader } from "./ScreenPending";
import { SectionHeader } from "../components/SectionHeader";
import { PrimaryButton } from "../components/PrimaryButton";
import { LoadingState, EmptyState, ErrorState } from "../components/StateViews";
import { inputCls, selectCls } from "../constants/saarthi";

const when = (t) => (t ? new Date(t).toLocaleString() : "—");

export const OutcomeReconciliationView = ({ outcomes, incidents, canRecord, onSubmit, saving }) => {
  const [incidentId, setIncidentId] = useState(incidents?.[0]?.incident_id || "");
  const [arrivalAt, setArrivalAt] = useState("");
  const [handoverAt, setHandoverAt] = useState("");
  const [receptionExpected, setReceptionExpected] = useState("true");
  const [capMismatch, setCapMismatch] = useState(false);
  const [destChanged, setDestChanged] = useState(false);
  const [furtherTransfer, setFurtherTransfer] = useState(false);
  const [mismatchReason, setMismatchReason] = useState("");
  const [source, setSource] = useState("DISPATCHER_RECORDED");

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!incidentId) return;
    onSubmit(
      {
        incident_id: incidentId,
        arrival_at: arrivalAt ? new Date(arrivalAt).toISOString() : null,
        handover_at: handoverAt ? new Date(handoverAt).toISOString() : null,
        reception_as_expected: receptionExpected === "unknown" ? null : receptionExpected === "true",
        capability_mismatch: capMismatch,
        destination_changed: destChanged,
        further_transfer: furtherTransfer,
        mismatch_reason: mismatchReason.trim() || null,
        outcome_source: source,
      },
      () => {
        setMismatchReason("");
        setCapMismatch(false);
        setDestChanged(false);
        setFurtherTransfer(false);
      }
    );
  };

  return (
    <div className="flex flex-col gap-6" data-testid="outcomes-view">
      <p className="rounded-sa-small bg-sa-sky p-4 text-sa-label">
        Operational evaluation only. Outcome reconciliation compares recorded reception evidence against handover results and never modifies clinical rules or thresholds.
      </p>

      {canRecord && (
        <form
          onSubmit={handleSubmit}
          className="flex flex-col gap-4 rounded-sa-card border border-sa-line bg-sa-white p-5"
          data-testid="outcome-form"
        >
          <SectionHeader title="Record handover outcome" />
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            <label className="flex flex-col gap-1 text-sa-label font-medium">
              Incident
              <select
                value={incidentId}
                onChange={(e) => setIncidentId(e.target.value)}
                className={selectCls}
                data-testid="outcome-incident-select"
              >
                {(incidents || []).map((i) => (
                  <option key={i.incident_id} value={i.incident_id}>
                    {i.incident_id} · {i.scenario}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1 text-sa-label font-medium">
              Arrival timestamp
              <input
                type="datetime-local"
                value={arrivalAt}
                onChange={(e) => setArrivalAt(e.target.value)}
                className={inputCls}
                data-testid="outcome-arrival-input"
              />
            </label>
            <label className="flex flex-col gap-1 text-sa-label font-medium">
              Handover timestamp
              <input
                type="datetime-local"
                value={handoverAt}
                onChange={(e) => setHandoverAt(e.target.value)}
                className={inputCls}
                data-testid="outcome-handover-input"
              />
            </label>
          </div>

          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            <label className="flex flex-col gap-1 text-sa-label font-medium">
              Reception as expected
              <select
                value={receptionExpected}
                onChange={(e) => setReceptionExpected(e.target.value)}
                className={selectCls}
                data-testid="outcome-expected-select"
              >
                <option value="true">Yes — reception as expected</option>
                <option value="false">No — reception differed</option>
                <option value="unknown">Unknown / not reported</option>
              </select>
            </label>
            <label className="flex flex-col gap-1 text-sa-label font-medium">
              Outcome evidence source
              <select
                value={source}
                onChange={(e) => setSource(e.target.value)}
                className={selectCls}
                data-testid="outcome-source-select"
              >
                <option value="DISPATCHER_RECORDED">Dispatcher recorded</option>
                <option value="SYNTHETIC">Synthetic</option>
              </select>
            </label>
          </div>

          <div className="flex flex-wrap gap-4 text-sa-label">
            <label className="inline-flex items-center gap-2">
              <input type="checkbox" checked={capMismatch} onChange={(e) => setCapMismatch(e.target.checked)} data-testid="outcome-cap-mismatch" />
              Capability mismatch
            </label>
            <label className="inline-flex items-center gap-2">
              <input type="checkbox" checked={destChanged} onChange={(e) => setDestChanged(e.target.checked)} data-testid="outcome-dest-changed" />
              Destination changed
            </label>
            <label className="inline-flex items-center gap-2">
              <input type="checkbox" checked={furtherTransfer} onChange={(e) => setFurtherTransfer(e.target.checked)} data-testid="outcome-further-transfer" />
              Further transfer required
            </label>
          </div>

          <label className="flex flex-col gap-1 text-sa-label font-medium">
            Mismatch / failure reason (optional)
            <input
              type="text"
              value={mismatchReason}
              onChange={(e) => setMismatchReason(e.target.value)}
              placeholder="For example: cath lab occupied on arrival"
              className={inputCls}
              data-testid="outcome-reason-input"
            />
          </label>

          <div>
            <PrimaryButton type="submit" disabled={!incidentId} loading={saving} data-testid="outcome-submit-button">
              Record outcome
            </PrimaryButton>
          </div>
        </form>
      )}

      <section>
        <SectionHeader title={`Recorded outcomes (${(outcomes || []).length})`} />
        {outcomes && outcomes.length > 0 ? (
          <ul className="flex flex-col gap-3" data-testid="outcomes-list">
            {outcomes.map((o) => {
              const rec = o.reconciliation || {};
              return (
                <li
                  key={o.incident_id}
                  className="rounded-sa-card border border-sa-line bg-sa-white p-4"
                  data-testid={`outcome-row-${o.incident_id}`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-sa-label font-semibold">
                      {o.incident_id} · {o.outcome_source}
                    </p>
                    <span
                      className={`rounded-sa-small px-2.5 py-1 text-sa-caption font-semibold ${
                        rec.mismatch ? "bg-sa-ink text-sa-white" : "border border-sa-ink bg-sa-white text-sa-ink"
                      }`}
                    >
                      {rec.reconciliation_status || "RECORDED"}
                    </span>
                  </div>
                  {rec.summary && <p className="mt-2 text-sa-body">{rec.summary}</p>}
                  <dl className="mt-3 grid grid-cols-2 gap-2 text-sa-caption text-sa-muted-strong md:grid-cols-4">
                    <div><dt>Arrival</dt><dd className="text-sa-ink">{when(o.arrival_at)}</dd></div>
                    <div><dt>Handover</dt><dd className="text-sa-ink">{when(o.handover_at)}</dd></div>
                    <div><dt>Capability mismatch</dt><dd className="text-sa-ink">{o.capability_mismatch ? "Yes" : "No"}</dd></div>
                    <div><dt>Further transfer</dt><dd className="text-sa-ink">{o.further_transfer ? "Yes" : "No"}</dd></div>
                  </dl>
                </li>
              );
            })}
          </ul>
        ) : (
          <EmptyState id="outcomes-empty" title="No outcomes recorded yet" message="Record a handover outcome above to compare reception evidence with handover reality." />
        )}
      </section>
    </div>
  );
};

export default function OutcomeReconciliation() {
  const api = useApi();
  const me = useMe();
  const qc = useQueryClient();
  const [saving, setSaving] = useState(false);

  const outcomesQ = useQuery({ queryKey: ["outcomes"], queryFn: () => api("get", "/outcomes") });
  const incidentsQ = useQuery({ queryKey: ["incidents"], queryFn: () => api("get", "/incidents") });

  const submit = async (payload, onDone) => {
    setSaving(true);
    try {
      await api("post", "/outcomes", payload);
      qc.invalidateQueries({ queryKey: ["outcomes"] });
      toast.success(`Outcome recorded for ${payload.incident_id}`);
      onDone?.();
    } catch (err) {
      toast.error(apiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <section data-testid="screen-outcomes">
      <PageHeader id="outcomes" title="Outcome reconciliation" subtitle="Compare reception evidence snapshots with actual handover outcomes." />
      {outcomesQ.isLoading && <LoadingState label="Loading outcomes" />}
      {outcomesQ.error && <ErrorState message={apiErrorMessage(outcomesQ.error)} />}
      {outcomesQ.data && (
        <OutcomeReconciliationView
          outcomes={outcomesQ.data}
          incidents={incidentsQ.data || []}
          canRecord={me?.role === "DISPATCHER"}
          onSubmit={submit}
          saving={saving}
        />
      )}
    </section>
  );
}
