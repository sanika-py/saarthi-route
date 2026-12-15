import { OBSERVATION_KEYS, OBS_STATUSES, OBS_SOURCES, CAPABILITIES, selectCls, inputCls } from "../constants/saarthi";

const title = (s) => s.charAt(0) + s.slice(1).toLowerCase();

export const emptyObservations = () => Object.fromEntries(OBSERVATION_KEYS.map(([k]) => [k, { value: null, status: "UNKNOWN", source: "UNKNOWN" }]));

export const ObservationsEditor = ({ value, onChange }) => {
  const set = (key, patch) => {
    const next = { ...value[key], ...patch };
    if (next.status === "UNKNOWN") next.value = null;
    onChange({ ...value, [key]: next });
  };
  return (
    <fieldset className="flex flex-col gap-3" data-testid="observations-editor">
      <legend className="mb-2 text-sa-label font-medium">Observations (leave Unknown when not known; no diagnosis)</legend>
      {OBSERVATION_KEYS.map(([key, label]) => {
        const o = value[key];
        return (
          <div key={key} className="grid grid-cols-1 gap-2 sm:grid-cols-[140px_150px_minmax(0,1fr)_130px] sm:items-center">
            <span className="text-sa-label font-medium">{label}</span>
            <select aria-label={`${label} status`} className={selectCls} value={o.status}
              onChange={(e) => set(key, { status: e.target.value })} data-testid={`obs-status-${key}`}>
              {OBS_STATUSES.map((s) => <option key={s} value={s}>{title(s)}</option>)}
            </select>
            <input aria-label={`${label} value`} className={inputCls} value={o.value || ""} disabled={o.status === "UNKNOWN"}
              placeholder={o.status === "UNKNOWN" ? "Unknown" : "Observed value"} required={o.status !== "UNKNOWN"}
              onChange={(e) => set(key, { value: e.target.value })} data-testid={`obs-value-${key}`} />
            <select aria-label={`${label} source`} className={selectCls} value={o.source}
              onChange={(e) => set(key, { source: e.target.value })} data-testid={`obs-source-${key}`}>
              {OBS_SOURCES.map((s) => <option key={s} value={s}>{s === "UNKNOWN" ? "Source unknown" : title(s)}</option>)}
            </select>
          </div>
        );
      })}
    </fieldset>
  );
};

export const CapabilityPicker = ({ value, onChange, disabled, legend = "Authorised capability requirements (empty = broad set)", idPrefix = "cap" }) => (
  <fieldset className="flex flex-wrap gap-2" data-testid={idPrefix === "cap" ? "capability-picker" : `${idPrefix}-picker`} disabled={disabled}>
    <legend className="mb-2 text-sa-label font-medium">{legend}</legend>
    {CAPABILITIES.map(([k, label]) => {
      const on = value.includes(k);
      return (
        <label key={k} className={`inline-flex min-h-[40px] cursor-pointer items-center gap-2 rounded-sa-small border px-3 text-sa-label ${on ? "border-sa-ink font-semibold" : "border-sa-line"}`}>
          <input type="checkbox" checked={on} className="h-4 w-4 accent-[var(--color-ink)]" data-testid={`${idPrefix}-${k}`}
            onChange={() => onChange(on ? value.filter((c) => c !== k) : [...value, k])} />
          {label}
        </label>
      );
    })}
  </fieldset>
);
