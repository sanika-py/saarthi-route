import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { useApi, apiErrorMessage } from "../api/client";
import { useMe } from "../components/auth/AuthGate";
import { PageHeader } from "./ScreenPending";
import { SectionHeader } from "../components/SectionHeader";
import { PrimaryButton } from "../components/PrimaryButton";
import { LoadingState, EmptyState, ErrorState } from "../components/StateViews";
import { inputCls } from "../constants/saarthi";

const RUNNERS = ["ADMIN", "DISPATCHER"];

export const SimulationDashboardView = ({
  injectors,
  latestRun,
  limitations,
  canRun,
  onRun,
  running,
}) => {
  const [seed, setSeed] = useState(42);
  const [selected, setSelected] = useState((injectors || []).map((i) => i.id));

  const toggle = (id) =>
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));

  const proposed = latestRun?.strategies?.find((s) => s.strategy === "PROPOSED");
  const b5 = latestRun?.strategies?.find((s) => s.strategy === "B5");

  return (
    <div className="flex flex-col gap-6" data-testid="simulation-dashboard-view">
      <section className="rounded-sa-card border-2 border-sa-ink bg-sa-peach p-5" data-testid="limitations-panel">
        <p className="text-sa-label font-semibold">Limitations and scope</p>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sa-label">
          {(limitations || []).map((item, idx) => (
            <li key={idx}>{item}</li>
          ))}
        </ul>
      </section>

      {canRun && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            onRun(Number(seed), selected);
          }}
          className="flex flex-col gap-4 rounded-sa-card border border-sa-line bg-sa-white p-5"
          data-testid="simulation-controls"
        >
          <SectionHeader title="Seeded evaluation controls" />
          <div className="flex flex-wrap items-end gap-4">
            <label className="flex flex-col gap-1 text-sa-label font-medium">
              Deterministic seed
              <input
                type="number"
                min={0}
                max={999999}
                value={seed}
                onChange={(e) => setSeed(e.target.value)}
                className={`${inputCls} w-40`}
                data-testid="simulation-seed-input"
              />
            </label>
            <PrimaryButton type="submit" loading={running} disabled={!selected.length} data-testid="simulation-run-button">
              Run seeded evaluation
            </PrimaryButton>
          </div>
          <fieldset>
            <legend className="mb-2 text-sa-label font-medium">Failure injectors ({selected.length} selected)</legend>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {(injectors || []).map((inj) => (
                <label key={inj.id} className="flex items-start gap-2 rounded-sa-small border border-sa-line p-2.5 text-sa-caption">
                  <input
                    type="checkbox"
                    checked={selected.includes(inj.id)}
                    onChange={() => toggle(inj.id)}
                    data-testid={`injector-toggle-${inj.id}`}
                  />
                  <span>
                    <span className="font-semibold text-sa-ink">{inj.id.replace(/_/g, " ")}</span>
                    <span className="block text-sa-muted-strong">{inj.description}</span>
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
        </form>
      )}

      {latestRun ? (
        <section className="flex flex-col gap-4" data-testid="simulation-results-section">
          <SectionHeader title={`Comparison results · seed ${latestRun.seed} (${latestRun.scenario_count} scenarios)`} />

          {proposed && (
            <div className="rounded-sa-card bg-sa-mint p-4 text-sa-label" data-testid="simulation-text-summary">
              <p className="font-semibold">Text summary (measured output, seed {latestRun.seed})</p>
              <p className="mt-1">
                UERP 2.0 produced {proposed.avoidable_mismatches} avoidable mismatch(es),{" "}
                {proposed.communication_workload} non-mandatory verification request(s)
                {b5 ? ` (vs ${b5.communication_workload} for B5)` : ""},{" "}
                {proposed.software_imposed_departure_delay_min} min software-imposed departure delay,{" "}
                {proposed.unauthorised_destination_changes} unauthorised destination change(s), and{" "}
                {proposed.invalid_evidence_usage} invalid evidence usage count(s).
              </p>
            </div>
          )}

          <div className="overflow-x-auto rounded-sa-card border border-sa-line bg-sa-white">
            <table className="w-full border-collapse text-left text-sa-caption" data-testid="simulation-results-table">
              <thead>
                <tr className="border-b border-sa-line bg-sa-backdrop text-sa-ink">
                  <th scope="col" className="p-3 font-semibold">Strategy</th>
                  <th scope="col" className="p-3 font-semibold">Avoidable mismatches</th>
                  <th scope="col" className="p-3 font-semibold">Non-mandatory workload</th>
                  <th scope="col" className="p-3 font-semibold">Total requests</th>
                  <th scope="col" className="p-3 font-semibold">Departure delay (min)</th>
                  <th scope="col" className="p-3 font-semibold">Unauthorised changes</th>
                  <th scope="col" className="p-3 font-semibold">Invalid evidence</th>
                  <th scope="col" className="p-3 font-semibold">Decision changes</th>
                  <th scope="col" className="p-3 font-semibold">Time-to-care proxy (min)</th>
                  <th scope="col" className="p-3 font-semibold">Latency (ms)</th>
                  <th scope="col" className="p-3 font-semibold">Worst-case outcome</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sa-line">
                {(latestRun.strategies || []).map((row) => (
                  <tr
                    key={row.strategy}
                    className={row.strategy === "PROPOSED" ? "bg-sa-mint/40 font-semibold" : ""}
                    data-testid={`sim-row-${row.strategy}`}
                  >
                    <th scope="row" className="p-3 font-semibold text-sa-ink">{row.name}</th>
                    <td className="p-3">{row.avoidable_mismatches}</td>
                    <td className="p-3">{row.communication_workload}</td>
                    <td className="p-3">{row.verification_request_count}</td>
                    <td className="p-3">{row.software_imposed_departure_delay_min}</td>
                    <td className="p-3">{row.unauthorised_destination_changes}</td>
                    <td className="p-3">{row.invalid_evidence_usage}</td>
                    <td className="p-3">{row.decision_changes}</td>
                    <td className="p-3">{row.time_to_care_proxy_min}</td>
                    <td className="p-3">{row.computation_latency_ms}</td>
                    <td className="p-3">{row.worst_case_outcome}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : (
        <EmptyState id="simulation-empty" title="No evaluation run yet" message="Choose a deterministic seed and run the B1–B5 vs UERP 2.0 comparison above." />
      )}
    </div>
  );
};

export default function SimulationDashboard() {
  const api = useApi();
  const me = useMe();
  const qc = useQueryClient();
  const [running, setRunning] = useState(false);

  const injQ = useQuery({ queryKey: ["sim-injectors"], queryFn: () => api("get", "/simulation/injectors") });
  const resQ = useQuery({ queryKey: ["sim-results"], queryFn: () => api("get", "/simulation/results") });

  const run = async (seed, failure_injectors) => {
    setRunning(true);
    try {
      await api("post", "/simulation/run", { seed, failure_injectors });
      qc.invalidateQueries({ queryKey: ["sim-results"] });
      toast.success(`Seeded evaluation completed (seed ${seed})`);
    } catch (err) {
      toast.error(apiErrorMessage(err));
    } finally {
      setRunning(false);
    }
  };

  return (
    <section data-testid="screen-evaluation">
      <PageHeader id="evaluation" title="Simulation and evaluation" subtitle="Independent simulator comparing baselines B1–B5 against UERP 2.0 over identical observable snapshots." />
      {(injQ.isLoading || resQ.isLoading) && <LoadingState label="Loading evaluation dashboard" />}
      {(injQ.error || resQ.error) && <ErrorState message={apiErrorMessage(injQ.error || resQ.error)} />}
      {injQ.data && resQ.data && (
        <SimulationDashboardView
          injectors={injQ.data.injectors}
          latestRun={resQ.data.runs?.[0] || null}
          limitations={injQ.data.limitations}
          canRun={RUNNERS.includes(me?.role)}
          onRun={run}
          running={running}
        />
      )}
    </section>
  );
}
