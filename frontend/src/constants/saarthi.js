export const CAPABILITIES = [
  ["EMERGENCY_GENERAL", "General emergency"],
  ["TRAUMA_CENTRE", "Trauma centre"],
  ["CATH_LAB", "Cath lab"],
  ["STROKE_UNIT", "Stroke unit"],
  ["CT_SCAN", "CT scan"],
  ["NEUROSURGERY", "Neurosurgery"],
  ["ICU", "ICU"],
  ["BURNS_UNIT", "Burns unit"],
  ["PAEDIATRIC_EMERGENCY", "Paediatric emergency"],
  ["OBSTETRIC_EMERGENCY", "Obstetric emergency"],
  ["REPLANTATION_SURGERY", "Replantation surgery"],
];
export const capabilityLabel = (c) => (CAPABILITIES.find(([k]) => k === c) || [c, c])[1];

export const OBSERVATION_KEYS = [
  ["age_band", "Age band"],
  ["consciousness", "Consciousness"],
  ["breathing", "Breathing"],
  ["chest_pain", "Chest pain"],
  ["major_bleeding", "Major bleeding"],
  ["mechanism", "Mechanism"],
];
export const OBS_STATUSES = ["UNKNOWN", "SUSPECTED", "ASSESSED"];
export const OBS_SOURCES = ["UNKNOWN", "CALLER", "DISPATCHER", "CREW"];
export const PRIORITIES = ["UNKNOWN", "P1", "P2", "P3"];

// OpenStreetMap Nominatim points verified in Step 03 (public locality points, not hospital sites).
export const LOCALITIES = [
  { locality: "Goregaon", lat: 19.1648688, lng: 72.8495492, ref: "OpenStreetMap Nominatim place point: Goregaon, Mumbai (node 3347034961)" },
  { locality: "Kurla", lat: 19.0652797, lng: 72.8793805, ref: "OpenStreetMap Nominatim place point: Kurla, Mumbai (node 2663447640)" },
  { locality: "Worli", lat: 19.0117388, lng: 72.8178706, ref: "OpenStreetMap Nominatim locality: Worli, Mumbai (node 674855624)" },
  { locality: "Dadar", lat: 19.0192269, lng: 72.8428479, ref: "OpenStreetMap Nominatim place point: Dadar, Mumbai (node 2630075004)" },
  { locality: "Andheri East", lat: 19.1158835, lng: 72.854202, ref: "OpenStreetMap Nominatim locality point: Andheri East, Mumbai (node 702054777)" },
  { locality: "Ghatkopar", lat: 19.0856928, lng: 72.9083668, ref: "OpenStreetMap Nominatim place point: Ghatkopar, Mumbai (node 4264539430)" },
];

export const selectCls = "min-h-[var(--touch-target)] rounded-sa-small border border-sa-line bg-sa-white px-3 text-sa-label";
export const inputCls = "min-h-[var(--touch-target)] w-full rounded-sa-small border border-sa-line bg-sa-white px-3 text-sa-body disabled:bg-sa-line/40 disabled:text-sa-muted-strong";

// SI-9 wording: an acknowledgement records reception, never a reservation or guarantee.
export const RESPONSE_LABEL = {
  ACK: "Reception acknowledged by hospital",
  ACK_LIMITED: "Reception acknowledged with limitations",
  UNABLE_TO_CONFIRM: "Hospital unable to confirm",
};
export const REQUEST_STATUS = {
  PENDING: "Awaiting response",
  SENT: "Awaiting response",
  RESPONDED: "Responded",
  NO_RESPONSE: "No response recorded (silence is not acceptance or refusal)",
  CANCELLED: "Cancelled",
};
export const EVENT_TEXT = {
  ACK: "Reception acknowledged",
  ACK_LIMITED: "Reception acknowledged with limitations",
  UNABLE_TO_CONFIRM: "Unable to confirm",
  REVOKE: "Acknowledgement revoked",
  RESTRICTION: "Service restriction reported",
  NO_RESPONSE: "No response",
  REPORT: "Report received",
};
export const PORTAL_DISCLAIMER = "Records reception acknowledgement. Does not reserve beds, staff or equipment.";
// Mirrors backend/uerp/params.py (synthetic demonstration assumptions, require clinical approval).
export const ACK_DEFAULT_VALIDITY_MIN = 60;
export const ACK_VALIDITY_CHOICES_MIN = [
  [2, "2 min (short demo)"],
  [15, "15 min"],
  [30, "30 min"],
  [60, "60 min (default)"],
  [120, "120 min"],
];
export const hhmm = (t) => (t ? new Date(t).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "—");
export const newEventId = () => (window.crypto?.randomUUID ? window.crypto.randomUUID() : `ev-${Date.now()}-${Math.random().toString(16).slice(2)}`);

