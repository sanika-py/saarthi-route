"""Evidence-Aware Reception Engine. Pure and deterministic: plain dicts in, plain dicts out, clock passed in.
No database, network or simulator access (SI-7). Expired, revoked or conflicting evidence is never current (SI-3);
a revocation outranks any older record (SI-4); silence is never acceptance or refusal (SI-5)."""
from datetime import datetime

PRECEDENCE = ["REVOKED", "CONFLICTING", "EXPIRED", "ACKNOWLEDGED", "REPORTED", "CACHED", "UNKNOWN"]
RANK = {s: i for i, s in enumerate(PRECEDENCE)}
ESCALATING = {"REVOKED", "CONFLICTING", "EXPIRED"}
LABEL = {"REVOKED": "Revoked", "CONFLICTING": "Conflicting", "EXPIRED": "Expired", "ACKNOWLEDGED": "Acknowledged",
         "REPORTED": "Reported (unverified)", "CACHED": "Cached", "UNKNOWN": "Unknown"}
SOURCE_TEXT = {"PORTAL": "hospital portal", "PHONE_RECORDED": "phone call recorded by a dispatcher", "REGISTRY": "synthetic registry",
               "SYNTHETIC_FEED": "synthetic feed", "DISPATCHER": "dispatcher", "SYSTEM": "server job"}
BROAD = "EMERGENCY_GENERAL"


def _t(dt: datetime | None) -> str:
    return dt.strftime("%H:%M UTC") if dt else "unknown time"


def _age_min(now: datetime, then: datetime | None) -> int | None:
    return None if then is None else max(0, int((now - then).total_seconds() // 60))


def _dim(state: str, rule_id: str, explanation: str, source: str | None = None, conflicts: list | None = None) -> dict:
    return {"state": state, "label": LABEL[state], "rule_id": rule_id, "explanation": explanation, "source": source, "conflicts": conflicts or []}


def effective_version(ack: dict) -> int:
    return ack.get("revoked_at_version") or ack["version"]


def latest_ack(acks: list[dict], incident_id: str, hospital_id: str) -> dict | None:
    """Latest non-superseded record for this incident and hospital. A revocation wins a version tie (SI-4)."""
    scoped = [a for a in acks if a["incident_id"] == incident_id and a["hospital_id"] == hospital_id and a.get("status") != "SUPERSEDED"]
    return max(scoped, key=lambda a: (effective_version(a), a.get("status") == "REVOKED")) if scoped else None


def ack_state(ack: dict | None, now: datetime) -> dict:
    """State of one response record by itself (used by the hospital's own portal view)."""
    if not ack:
        return {"state": "UNKNOWN", "note": "No response recorded"}
    if ack["status"] == "REVOKED":
        return {"state": "REVOKED", "note": "Revoked by hospital"}
    if ack["response_type"] == "UNABLE_TO_CONFIRM":
        return {"state": "UNKNOWN", "note": "Hospital unable to confirm"}
    if now >= ack["valid_until"]:
        return {"state": "EXPIRED", "note": "Validity window has passed"}
    if now < ack["valid_from"]:
        return {"state": "REPORTED", "note": "Validity window not started"}
    return {"state": "ACKNOWLEDGED", "note": "; ".join(ack.get("limitations") or []) or None}


def _names(caps) -> str:
    return ", ".join(c.replace("_", " ").lower() for c in sorted(caps))


def capability_dimension(hospital: dict, required: set, restrictions: list[dict], reports: list[dict]) -> dict:
    need = required or {BROAD}
    missing = need - set(hospital["declared_capabilities"])
    if missing:
        return _dim("UNKNOWN", "E-CAP-0", f"The registry does not declare {_names(missing)}; this capability is not established.", "REGISTRY")
    hit = [r for r in restrictions if set(r.get("capabilities_affected") or []) & need]
    if hit:
        r = max(hit, key=lambda x: x["version"])
        conflicts = [f"Registry declares {_names(need)}; restriction v{x['version']} reports {_names(set(x['capabilities_affected']) & need)} affected ({x['scope']})." for x in hit]
        return _dim("CONFLICTING", "E-CAP-2", f"The registry declares {_names(need)}, but the hospital reported a restriction (v{r['version']}): {r['scope']}.", "PORTAL", conflicts)
    denied = [e for e in reports if e.get("dimension") == "capability" and e.get("claim") == "UNAVAILABLE" and (not e.get("capability") or e["capability"] in need)]
    if denied:
        e = max(denied, key=lambda x: x["reported_at"])
        src = SOURCE_TEXT.get(e.get("source"), e.get("source"))
        return _dim("CONFLICTING", "E-CAP-3", f"The registry declares {_names(need)}, but the {src} reported it unavailable at {_t(e['reported_at'])}.", e.get("source"),
                    [f"Registry: declared. {src.capitalize()}: unavailable ({e.get('detail') or 'no detail'})."])
    return _dim("REPORTED", "E-CAP-1", f"Declares {_names(need)} in the synthetic registry. Self-reported, not verified as currently available.", "REGISTRY")


def reception_dimension(incident_id: str, ack: dict | None, reports: list[dict], restrictions: list[dict], now: datetime) -> dict:
    feed = [e for e in reports if e.get("dimension") == "reception" and e.get("claim") in ("AVAILABLE", "UNAVAILABLE")]
    silence = [e for e in reports if e.get("dimension") == "reception" and e.get("claim") == "NO_RESPONSE"]
    general = [r for r in restrictions if not r.get("capabilities_affected")]
    if ack is None:
        if general:
            r = max(general, key=lambda x: x["version"])
            return _dim("REPORTED", "E-REC-10", f"No response for this incident. The hospital reported a service restriction (v{r['version']}): {r['scope']}.", "PORTAL")
        if feed:
            e = max(feed, key=lambda x: x["reported_at"])
            word = "available" if e["claim"] == "AVAILABLE" else "unavailable"
            return _dim("REPORTED", "E-REC-8" if word == "available" else "E-REC-9",
                        f"The {SOURCE_TEXT.get(e.get('source'), e.get('source'))} reported reception {word} at {_t(e['reported_at'])}. Unverified by the hospital.", e.get("source"))
        if silence:
            return _dim("UNKNOWN", "E-REC-1", f"No response by the deadline ({len(silence)} time(s)). Silence is recorded as NO_RESPONSE: neither acceptance nor refusal.", "SYSTEM")
        return _dim("UNKNOWN", "E-REC-0", f"No reception response recorded for incident {incident_id}.")
    src = ack["evidence_source"]
    if ack["status"] == "REVOKED":
        reason = f" Reason: {ack['revoke_reason']}." if ack.get("revoke_reason") else ""
        return _dim("REVOKED", "E-REC-2", f"The hospital revoked its acknowledgement at v{ack['revoked_at_version']}.{reason} Only a newer acknowledgement can restore it.", src)
    if ack["response_type"] == "UNABLE_TO_CONFIRM":
        return _dim("UNKNOWN", "E-REC-3", f"The hospital responded (v{ack['version']}) that it is unable to confirm reception.", src)
    if now >= ack["valid_until"]:
        return _dim("EXPIRED", "E-REC-4", f"The acknowledgement (v{ack['version']}) stopped being valid at {_t(ack['valid_until'])}. It is not current.", src)
    if now < ack["valid_from"]:
        return _dim("REPORTED", "E-REC-5", f"The acknowledgement (v{ack['version']}) is valid only from {_t(ack['valid_from'])}.", src)
    later = [f"Restriction v{r['version']} reported at {_t(r['reported_at'])}: {r['scope']}." for r in general if r["reported_at"] > ack["confirmed_at"]]
    later += [f"{SOURCE_TEXT.get(e.get('source'), e.get('source')).capitalize()} reported reception unavailable at {_t(e['reported_at'])}."
              for e in feed if e["claim"] == "UNAVAILABLE" and e["reported_at"] > ack["confirmed_at"]]
    if later:
        return _dim("CONFLICTING", "E-REC-6", f"The hospital acknowledged at {_t(ack['confirmed_at'])} (v{ack['version']}), but a later report disagrees.", src, later)
    limits = f" Limitations: {'; '.join(ack['limitations'])}." if ack.get("limitations") else ""
    return _dim("ACKNOWLEDGED", "E-REC-7", f"Reception acknowledged by hospital for incident {incident_id} (v{ack['version']}, via {SOURCE_TEXT.get(src, src)}).{limits}", src)


def temporal_dimension(ack: dict | None, window: dict | None, now: datetime) -> tuple[dict, bool | None]:
    if ack is None or ack["response_type"] == "UNABLE_TO_CONFIRM":
        return _dim("UNKNOWN", "E-TMP-0", "No validity window is recorded."), None
    if ack["status"] == "REVOKED":
        return _dim("UNKNOWN", "E-TMP-1", f"The validity window ended with the revocation at v{ack['revoked_at_version']}."), None
    if now >= ack["valid_until"]:
        return _dim("EXPIRED", "E-TMP-2", f"Valid until {_t(ack['valid_until'])}; that time has passed ({_age_min(now, ack['valid_until'])} min ago)."), False
    if now < ack["valid_from"]:
        return _dim("REPORTED", "E-TMP-3", f"The window starts at {_t(ack['valid_from'])}."), False
    if not window:
        return _dim("ACKNOWLEDGED", "E-TMP-4", f"Valid until {_t(ack['valid_until'])}. The expected arrival window is not known."), None
    covered = ack["valid_from"] <= window["earliest_at"] and ack["valid_until"] >= window["latest_at"]
    if covered:
        return _dim("ACKNOWLEDGED", "E-TMP-5", f"Valid until {_t(ack['valid_until'])}; covers the expected arrival {_t(window['earliest_at'])}–{_t(window['latest_at'])}."), True
    return _dim("REPORTED", "E-TMP-6", f"Valid until {_t(ack['valid_until'])}, which ends before the latest expected arrival {_t(window['latest_at'])}. Treated as Reported for decisions."), False


def integrity_dimension(pair_acks: list[dict], latest: dict | None) -> dict:
    if latest is None:
        return _dim("UNKNOWN", "E-INT-0", "No hospital records to check.")
    active = [a for a in pair_acks if a.get("status") == "ACTIVE"]
    if latest["status"] == "REVOKED":
        older = [a for a in active if a["version"] < latest["revoked_at_version"]]
        if older:
            return _dim("REVOKED", "E-INT-2", f"An older record (v{max(a['version'] for a in older)}) arrived after the revocation at v{latest['revoked_at_version']}. It is ignored; the revocation stands.",
                        latest["evidence_source"], [f"Older record v{a['version']} ignored." for a in older])
    elif len(active) > 1:
        return _dim("CONFLICTING", "E-INT-1", f"{len(active)} active responses exist (v{', v'.join(str(a['version']) for a in sorted(active, key=lambda x: x['version']))}); the current one cannot be told apart.",
                    latest["evidence_source"], ["More than one active response."])
    return _dim("REPORTED", "E-INT-3", f"Version chain consistent: latest v{effective_version(latest)} for this incident, source {SOURCE_TEXT.get(latest['evidence_source'])}.", latest["evidence_source"])


def _overall(dims: dict, covered: bool | None, cached_age_min: int | None) -> dict:
    candidates = [("reception", dims["reception"])] + [(k, d) for k, d in dims.items() if k != "reception" and d["state"] in ESCALATING]
    basis, top = min(candidates, key=lambda kd: RANK[kd[1]["state"]])
    state = top["state"]
    label = LABEL[state]
    if state == "ACKNOWLEDGED" and covered is False:
        label = "Acknowledged — arrival window not covered"
    decision = "REPORTED" if state == "ACKNOWLEDGED" and covered is False else state
    out = {"display_state": state, "decision_state": decision, "label": label, "basis": basis, "rule_id": top["rule_id"], "explanation": top["explanation"]}
    if cached_age_min is not None and state not in ESCALATING:
        out.update(display_state="CACHED", decision_state="CACHED", label=f"Cached · last known {label} · age {cached_age_min} min", rule_id="E-CACHE-1",
                   explanation=f"Offline: showing last known data from {cached_age_min} min ago. {top['explanation']}")
    return out


def evaluate(evidence_records: list[dict], acknowledgements: list[dict], restrictions: list[dict], incident: dict,
             arrival_window: dict, now: datetime, *, hospitals: list[dict], cached_age_min: int | None = None) -> dict:
    """Per-hospital result: four dimensions tracked separately plus an overall display status (precedence above)."""
    iid = incident["incident_id"]
    required = set(incident.get("capability_requirements") or [])
    results = {}
    for h in hospitals:
        hid = h["hospital_id"]
        pair = [a for a in acknowledgements if a["incident_id"] == iid and a["hospital_id"] == hid]
        latest = latest_ack(acknowledgements, iid, hid)
        h_restr = [r for r in restrictions if r["hospital_id"] == hid and r.get("active", True)]
        h_reports = [e for e in evidence_records if e["hospital_id"] == hid and e.get("incident_id") in (None, iid)]
        window = (arrival_window or {}).get(hid)
        temporal, covered = temporal_dimension(latest, window, now)
        dims = {
            "capability": capability_dimension(h, required, h_restr, h_reports),
            "reception": reception_dimension(iid, latest, h_reports, h_restr, now),
            "temporal": temporal,
            "integrity": integrity_dimension(pair, latest),
        }
        results[hid] = {
            "hospital_id": hid,
            **_overall(dims, covered, cached_age_min),
            "dimensions": dims,
            "arrival_window": window,
            "arrival_window_covered": covered,
            "conflicts": [c for d in dims.values() for c in d["conflicts"]],
            "ack_id": latest.get("ack_id") if latest else None,
            "version": effective_version(latest) if latest else None,
            "source": latest["evidence_source"] if latest else None,
            "verified_at": latest.get("confirmed_at") if latest else None,
            "incident_scope": latest["incident_id"] if latest else None,
            "valid_until": latest.get("valid_until") if latest else None,
            "expired": bool(latest and latest["status"] == "ACTIVE" and latest["response_type"] != "UNABLE_TO_CONFIRM" and now >= latest["valid_until"]),
            "revoked": {"at_version": latest["revoked_at_version"], "at": latest.get("revoked_at"), "reason": latest.get("revoke_reason")}
            if latest and latest["status"] == "REVOKED" else None,
            "limitations": list(latest.get("limitations") or []) if latest else [],
            "age_min": _age_min(now, latest.get("confirmed_at")) if latest else None,
            "cached_age_min": cached_age_min,
            "evaluated_at": now,
        }
    return results
