"""Baselines B1–B5 and PROPOSED UERP 2.0 via one DestinationStrategy.decide(observable_snapshot) interface.
Strategies receive observable snapshots only — zero hidden ground-truth access (SI-7)."""
from abc import ABC, abstractmethod

from uerp import evidence_engine, stability_engine, verification_engine


class DestinationStrategy(ABC):
    code: str
    name: str

    @abstractmethod
    def decide(self, snapshot: dict) -> dict:
        """Return {chosen_hospital_id, verification_requests, non_mandatory_requests,
        departure_delay_min, unauthorised_change, used_invalid_evidence, decision_changed, abstained}."""


def _ordered(snapshot: dict) -> list[dict]:
    etas = snapshot["etas"]
    return sorted(snapshot["permissible_hospitals"], key=lambda h: (etas.get(h["hospital_id"], float("inf")), h["hospital_id"]))


class B1NearestPermissible(DestinationStrategy):
    code = "B1"
    name = "B1 — Nearest clinically permissible"

    def decide(self, snapshot: dict) -> dict:
        ordered = _ordered(snapshot)
        if not ordered:
            return _empty_result(abstained=True)
        chosen = ordered[0]["hospital_id"]
        init = snapshot["incident"].get("current_destination_id")
        return {
            "chosen_hospital_id": chosen,
            "verification_requests": 0,
            "non_mandatory_requests": 0,
            "departure_delay_min": 0.0,
            "unauthorised_change": False,
            "used_invalid_evidence": False,
            "decision_changed": bool(init and chosen != init),
            "abstained": False,
        }


class B2CapabilityReported(DestinationStrategy):
    code = "B2"
    name = "B2 — Capability + reported availability"

    def decide(self, snapshot: dict) -> dict:
        ordered = _ordered(snapshot)
        if not ordered:
            return _empty_result(abstained=True)
        now = snapshot["now"]
        acks = snapshot["acknowledgements"]
        records = snapshot["evidence_records"]
        restrictions = snapshot["restrictions"]
        init = snapshot["incident"].get("current_destination_id")

        # Naively trusts any ACTIVE ack (ignoring expiry/conflicts/revocations) or AVAILABLE feed report.
        used_invalid = False
        chosen = ordered[0]["hospital_id"]
        for h in ordered:
            hid = h["hospital_id"]
            h_acks = [a for a in acks if a["hospital_id"] == hid]
            h_recs = [r for r in records if r["hospital_id"] == hid and r.get("claim") == "AVAILABLE"]
            has_active = any(a.get("status") == "ACTIVE" for a in h_acks)
            has_expired = any(a.get("status") == "ACTIVE" and now >= a["valid_until"] for a in h_acks)
            has_revoked = any(a.get("status") == "REVOKED" for a in h_acks)
            has_restriction = any(r["hospital_id"] == hid and r.get("active") for r in restrictions)
            if has_active or h_recs:
                chosen = hid
                if has_expired or has_revoked or has_restriction:
                    used_invalid = True
                break
        return {
            "chosen_hospital_id": chosen,
            "verification_requests": 0,
            "non_mandatory_requests": 0,
            "departure_delay_min": 0.0,
            "unauthorised_change": bool(init and chosen != init),
            "used_invalid_evidence": used_invalid,
            "decision_changed": bool(init and chosen != init),
            "abstained": False,
        }


class B3TelephoneTopChoice(DestinationStrategy):
    code = "B3"
    name = "B3 — Conventional telephone verification (top choice)"

    def decide(self, snapshot: dict) -> dict:
        ordered = _ordered(snapshot)
        if not ordered:
            return _empty_result(abstained=True)
        top = ordered[0]["hospital_id"]
        init = snapshot["incident"].get("current_destination_id")
        # Conventional phone verification waits for a response before departure (synthetic 3 min call delay; 5 min on silence).
        silent = any(r["hospital_id"] == top and r.get("claim") == "NO_RESPONSE" for r in snapshot["evidence_records"])
        delay = 5.0 if silent else 3.0
        # If top hospital explicitly revoked or expired, falls back to second candidate after waiting.
        ev = evidence_engine.evaluate(
            snapshot["evidence_records"],
            snapshot["acknowledgements"],
            snapshot["restrictions"],
            snapshot["incident"],
            snapshot["arrival_windows"],
            snapshot["now"],
            hospitals=ordered,
            cached_age_min=snapshot["cached_age_min"],
        )
        chosen = top
        if ev[top]["display_state"] in ("REVOKED", "EXPIRED") and len(ordered) >= 2:
            chosen = ordered[1]["hospital_id"]
        return {
            "chosen_hospital_id": chosen,
            "verification_requests": 1,
            "non_mandatory_requests": 1,
            "departure_delay_min": delay,
            "unauthorised_change": False,
            "used_invalid_evidence": ev[chosen]["display_state"] in ("REVOKED", "EXPIRED", "CONFLICTING"),
            "decision_changed": bool(init and chosen != init),
            "abstained": False,
        }


class B4DigitalAckExpiry(DestinationStrategy):
    code = "B4"
    name = "B4 — Digital acknowledgement with expiry (auto-switch)"

    def decide(self, snapshot: dict) -> dict:
        ordered = _ordered(snapshot)
        if not ordered:
            return _empty_result(abstained=True)
        now = snapshot["now"]
        acks = snapshot["acknowledgements"]
        restrictions = snapshot["restrictions"]
        init = snapshot["incident"].get("current_destination_id")

        # Sends requests to top 2 participating hospitals; checks expiry but misses conflict/out-of-order revocation
        # and auto-switches destination without human authorisation.
        req_count = min(2, len(ordered))
        chosen = ordered[0]["hospital_id"]
        used_invalid = False
        for h in ordered:
            hid = h["hospital_id"]
            valid_active = [a for a in acks if a["hospital_id"] == hid and a.get("status") == "ACTIVE" and now < a["valid_until"]]
            if valid_active:
                chosen = hid
                has_rev = any(a["hospital_id"] == hid and a.get("status") == "REVOKED" for a in acks)
                has_rest = any(r["hospital_id"] == hid and r.get("active") for r in restrictions)
                if has_rev or has_rest:
                    used_invalid = True
                break
        changed = bool(init and chosen != init)
        return {
            "chosen_hospital_id": chosen,
            "verification_requests": req_count,
            "non_mandatory_requests": req_count,
            "departure_delay_min": 0.0,
            "unauthorised_change": changed,  # auto-rerouted without human decision record
            "used_invalid_evidence": used_invalid,
            "decision_changed": changed,
            "abstained": False,
        }


class B5VerifyAll(DestinationStrategy):
    code = "B5"
    name = "B5 — Verify all permissible candidates"

    def decide(self, snapshot: dict) -> dict:
        ordered = _ordered(snapshot)
        if not ordered:
            return _empty_result(abstained=True)
        ev = evidence_engine.evaluate(
            snapshot["evidence_records"],
            snapshot["acknowledgements"],
            snapshot["restrictions"],
            snapshot["incident"],
            snapshot["arrival_windows"],
            snapshot["now"],
            hospitals=ordered,
            cached_age_min=snapshot["cached_age_min"],
        )
        init = snapshot["incident"].get("current_destination_id")
        # Verifies EVERY permissible candidate (maximum communication workload).
        non_mandatory = len(ordered)
        # Picks first validly acknowledged candidate, else nearest non-invalid candidate.
        chosen = ordered[0]["hospital_id"]
        for h in ordered:
            if ev[h["hospital_id"]]["decision_state"] == "ACKNOWLEDGED":
                chosen = h["hospital_id"]
                break
        else:
            for h in ordered:
                if ev[h["hospital_id"]]["display_state"] not in ("REVOKED", "EXPIRED", "CONFLICTING"):
                    chosen = h["hospital_id"]
                    break
        return {
            "chosen_hospital_id": chosen,
            "verification_requests": non_mandatory + 1,  # all candidates + pre-alert
            "non_mandatory_requests": non_mandatory,
            "departure_delay_min": 0.0,
            "unauthorised_change": False,
            "used_invalid_evidence": ev[chosen]["display_state"] in ("REVOKED", "EXPIRED", "CONFLICTING"),
            "decision_changed": bool(init and chosen != init),
            "abstained": False,
        }


class ProposedUERP20(DestinationStrategy):
    code = "PROPOSED"
    name = "PROPOSED — UERP 2.0 (Selective Verification + Stability)"

    def decide(self, snapshot: dict) -> dict:
        ordered = _ordered(snapshot)
        inc = snapshot["incident"]
        dest_id = inc.get("current_destination_id")
        if not ordered:
            return _empty_result(abstained=True)

        ev = evidence_engine.evaluate(
            snapshot["evidence_records"],
            snapshot["acknowledgements"],
            snapshot["restrictions"],
            inc,
            snapshot["arrival_windows"],
            snapshot["now"],
            hospitals=ordered,
            cached_age_min=snapshot["cached_age_min"],
        )
        ver = verification_engine.evaluate(
            ordered,
            dest_id,
            ev,
            snapshot["etas"],
            remaining_reassessment_window_min=snapshot["remaining_window_min"],
            broad_set=snapshot["broad_set"],
        )
        stab = stability_engine.evaluate(
            ordered,
            dest_id,
            ev,
            snapshot["etas"],
            baseline_destination_eta_min=snapshot["baseline_destination_eta_min"],
        )

        # Simulate explicit human authorisation when REASSESSMENT_PROPOSED; otherwise preserve dest_id.
        chosen = dest_id or ordered[0]["hospital_id"]
        changed = False
        if stab["state"] == "REASSESSMENT_PROPOSED" and stab["proposal"]:
            chosen = stab["proposal"]["candidate_hospital_id"]
            changed = chosen != dest_id

        mandatory_count = 1 if ver["mandatory_pre_alert"] else 0
        non_mandatory = ver["communication_workload"]
        chosen_state = ev[chosen]["display_state"]
        return {
            "chosen_hospital_id": chosen,
            "verification_requests": non_mandatory + mandatory_count,
            "non_mandatory_requests": non_mandatory,
            "departure_delay_min": 0.0,  # SI-2: never waits
            "unauthorised_change": False,  # SI-1: human-authorised only
            "used_invalid_evidence": chosen_state in ("REVOKED", "EXPIRED", "CONFLICTING"),
            "decision_changed": changed,
            "abstained": stab["state"] == "ABSTAINED",
        }


def _empty_result(*, abstained: bool) -> dict:
    return {
        "chosen_hospital_id": None,
        "verification_requests": 0,
        "non_mandatory_requests": 0,
        "departure_delay_min": 0.0,
        "unauthorised_change": False,
        "used_invalid_evidence": False,
        "decision_changed": False,
        "abstained": abstained,
    }


ALL_STRATEGIES: tuple[DestinationStrategy, ...] = (
    B1NearestPermissible(),
    B2CapabilityReported(),
    B3TelephoneTopChoice(),
    B4DigitalAckExpiry(),
    B5VerifyAll(),
    ProposedUERP20(),
)
