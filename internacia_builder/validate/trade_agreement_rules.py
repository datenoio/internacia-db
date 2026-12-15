"""Validation of the trade agreements registry (``data/trade_agreements/*.yaml``).

Cross-record rules: the JSON Schema, file names and ids, the shared id namespace with
intblocks, party and intblock resolution, status and date consistency, supersession links,
preference-scheme roles and sub-schemes, WTO PTA ids, instruments, and record freshness. See
``openspec/specs/trade-agreements/spec.md`` and
``openspec/changes/archive/2026-12-15-add-trade-agreement-instruments``.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Any

import jsonschema

from internacia_builder.partial_dates import GRAMMAR_HINT, is_valid_partial_date, parse_partial_date
from internacia_builder.trade_agreements import (
    INCLUDE_ROLES,
    PARTY_INCLUDE_STATUSES,
    PREFERENCE_SCHEME,
    linked_fields,
)

Issue = dict[str, Any]

# Statuses that need a date on the agreement row (after a linked record reads its intblock).
NEEDS_SIGNED = frozenset({"signed"})
NEEDS_IN_FORCE = frozenset({"in_force", "terminated", "superseded"})
NEEDS_ENDED = frozenset({"terminated", "superseded"})
CANDIDATE_STATUSES = frozenset({"signed", "in_force"})
# Catalogue identifiers: each value names one instrument, so it appears on one record.
CATALOGUE_IDS = ("wto_rta_id", "aric_id", "gptad_id", "dta_id", "desta_id", "unctad_iia_id", "unts_registration")
# The same date rules for the items of a record's ``instruments`` list.
INSTRUMENT_NEEDS_SIGNED = frozenset({"signed"})
INSTRUMENT_NEEDS_IN_FORCE = frozenset({"in_force", "terminated"})
INSTRUMENT_NEEDS_ENDED = frozenset({"terminated"})
INSTRUMENT_NO_IN_FORCE = frozenset({"negotiating", "signed", "abandoned"})

# Investment treaty ids end in -BIT, or -BIT-YYYY for a further treaty between the same parties.
INVESTMENT_ID_SUFFIX = re.compile(r"-BIT(-\d{4})?$")


def _issue(issue_type: str, path: str, record_id: str, field: str, value: Any, action: str) -> Issue:
    return {
        "issue_type": issue_type,
        "file_path": path,
        "record_id": record_id,
        "field": field,
        "current_value": "" if value is None else str(value),
        "suggested_action": action,
    }


def _earlier(value: Any, other: Any) -> bool:
    """True when ``value`` is earlier than ``other``, compared at their shared precision."""
    if not value or not other:
        return False
    n = min(len(str(value)), len(str(other)))
    return str(value)[:n] < str(other)[:n]


def check_instruments(record: dict[str, Any], path: str) -> list[Issue]:
    """Unique ids and status/date consistency of a record's ``instruments`` items."""
    issues: list[Issue] = []
    rid = str(record.get("id"))
    seen: set[str] = set()
    for item in record.get("instruments") or []:
        if not isinstance(item, dict):
            continue
        iid = str(item.get("id"))
        field = f"instruments[{iid}]"
        if iid in seen:
            issues.append(_issue("DUPLICATE_TRADE_AGREEMENT_INSTRUMENT", path, rid, field, iid,
                                 f"Instrument id {iid} appears more than once; ids are unique within a record"))
        seen.add(iid)
        status = item.get("status")
        for needed, key in (
            (INSTRUMENT_NEEDS_SIGNED, "signed"),
            (INSTRUMENT_NEEDS_IN_FORCE, "in_force"),
            (INSTRUMENT_NEEDS_ENDED, "ended"),
        ):
            if status in needed and not item.get(key):
                issues.append(_issue("TRADE_AGREEMENT_INSTRUMENT_DATE", path, rid, f"{field}.{key}", status,
                                     f"instrument status {status} needs a {key} date"))
        if status in INSTRUMENT_NO_IN_FORCE and item.get("in_force"):
            issues.append(_issue("TRADE_AGREEMENT_INSTRUMENT_DATE", path, rid, f"{field}.in_force", status,
                                 f"instrument status {status} contradicts the in_force date {item['in_force']}"))
        for key in ("signed", "in_force"):
            if _earlier(item.get("ended"), item.get(key)):
                issues.append(_issue("TRADE_AGREEMENT_INSTRUMENT_DATE", path, rid, f"{field}.ended",
                                     f"{key}={item.get(key)}, ended={item.get('ended')}",
                                     f"instrument ended is earlier than {key}"))
    return issues


def _dates(record: dict[str, Any], intblock: dict[str, Any] | None) -> dict[str, Any]:
    """The agreement's dates as exported: the record's own, else the linked intblock's.

    A record with ``provisional_application`` takes ``in_force`` only from itself, so an
    intblock's start date is not read as a definitive entry into force.
    """
    fields = linked_fields(intblock) if intblock is not None else {}
    if record.get("provisional_application"):
        fields = {k: v for k, v in fields.items() if k != "in_force"}
    dates = {k: record.get(k) or fields.get(k) for k in ("signed", "in_force", "ended")}
    dates["provisional_application"] = record.get("provisional_application")
    return dates


def check_trade_agreements(
    records: list[dict[str, Any]],
    paths: list[str],
    schema: dict[str, Any],
    intblocks: list[dict[str, Any]],
    country_codes: set[str],
    aliases: list[dict[str, Any]] | None = None,
) -> list[Issue]:
    """Schema, identifier, resolution, status and date rules for registry records."""
    issues: list[Issue] = []
    validator = jsonschema.validators.validator_for(schema)(schema) if schema else None
    intblocks_by_id = {str(r.get("id")): r for r in intblocks if r.get("id")}
    registry_ids = {str(r.get("id")) for r in records if r.get("id")}
    other_aliases = {
        str(a.get("alias")): a
        for a in aliases or []
        if isinstance(a, dict) and a.get("reason") != "moved"
    }
    seen: dict[str, str] = {}
    seen_catalogue: dict[tuple[str, Any], str] = {}
    for record, path in zip(records, paths, strict=True):
        rid = str(record.get("id") or "")
        if validator is not None:
            errors = sorted(validator.iter_errors(record), key=lambda e: list(e.path))
            for error in errors:
                field = ".".join(str(p) for p in error.path) or "(root)"
                issues.append({
                    "issue_type": "SCHEMA_ERROR",
                    "file_path": path,
                    "record_id": rid or "unknown",
                    "field": field,
                    "current_value": "",
                    "suggested_action": error.message,
                })
            if errors:
                continue
        stem = Path(path).stem
        if stem != rid:
            issues.append(_issue("FILENAME_ID_MISMATCH", path, rid, "id", rid, f"Rename the file to {rid}.yaml or fix the id"))
        if rid in seen:
            issues.append({
                "issue_type": "DUPLICATE_IDENTIFIER",
                "file_path": path,
                "record_id": rid,
                "field": "id",
                "current_value": rid,
                "suggested_action": f"Trade agreement id {rid} is also used by {seen[rid]}",
            })
        seen.setdefault(rid, path)
        for key in CATALOGUE_IDS:
            value = record.get(key)
            if value is None:
                continue
            if (key, value) in seen_catalogue:
                issues.append({
                    "issue_type": "DUPLICATE_IDENTIFIER",
                    "file_path": path,
                    "record_id": rid,
                    "field": key,
                    "current_value": str(value),
                    "suggested_action": f"{key} {value} is also set on {seen_catalogue[(key, value)]}; one catalogue entry maps to one record",
                })
            seen_catalogue.setdefault((key, value), rid)

        linked = record.get("intblock")
        intblock = intblocks_by_id.get(str(linked)) if linked else None
        if rid in intblocks_by_id and str(linked or "") != rid:
            issues.append({
                "issue_type": "TRADE_AGREEMENT_ID_COLLISION",
                "file_path": path,
                "record_id": rid,
                "field": "id",
                "current_value": rid,
                "suggested_action": f"Id {rid} is an intblock id; use another id or link the record with intblock: {rid}",
            })
        if rid in other_aliases:
            issues.append({
                "issue_type": "TRADE_AGREEMENT_ID_COLLISION",
                "file_path": path,
                "record_id": rid,
                "field": "id",
                "current_value": rid,
                "suggested_action": f"Id {rid} is a registered intblock alias ({other_aliases[rid].get('reason')}); use another id",
            })

        investment = record.get("agreement_type") == "investment"
        if investment and not linked and not INVESTMENT_ID_SUFFIX.search(rid):
            issues.append(_issue(
                "TRADE_AGREEMENT_ID_SUFFIX", path, rid, "id", rid,
                "An investment treaty that is not linked to an intblock needs an id ending in -BIT or -BIT-YYYY",
            ))
        if INVESTMENT_ID_SUFFIX.search(rid) and not investment:
            issues.append(_issue(
                "TRADE_AGREEMENT_ID_SUFFIX", path, rid, "agreement_type", record.get("agreement_type"),
                "An id ending in -BIT or -BIT-YYYY is reserved for agreement_type: investment",
            ))
        if linked and intblock is None:
            issues.append({
                "issue_type": "UNRESOLVED_TRADE_AGREEMENT_REF",
                "file_path": path,
                "record_id": rid,
                "field": "intblock",
                "current_value": linked,
                "suggested_action": f"intblock {linked} does not match any intblock id",
            })
        if linked and record.get("verification") != "official":
            issues.append({
                "issue_type": "TRADE_AGREEMENT_VERIFICATION_CONFLICT",
                "file_path": path,
                "record_id": rid,
                "field": "verification",
                "current_value": record.get("verification"),
                "suggested_action": "A record linked to an intblock takes its roster from it; set verification: official",
            })
        if intblock is not None:
            ever = [
                inc for inc in intblock.get("includes") or []
                if isinstance(inc, dict) and inc.get("status") in PARTY_INCLUDE_STATUSES
            ]
            if len(ever) < 3:
                issues.append({
                    "issue_type": "TRADE_AGREEMENT_PARTY_COUNT",
                    "file_path": path,
                    "record_id": rid,
                    "field": "intblock",
                    "current_value": linked,
                    "suggested_action": (
                        f"intblock {linked} has {len(ever)} parties; an agreement with two parties lists "
                        "them in parties and has no intblock"
                    ),
                })

        party_ids: set[str] = set()
        for index, party in enumerate(record.get("parties") or []):
            pid = str(party.get("id"))
            field = f"parties[{index}].id"
            if pid in party_ids:
                issues.append({
                    "issue_type": "DUPLICATE_TRADE_AGREEMENT_PARTY",
                    "file_path": path,
                    "record_id": rid,
                    "field": field,
                    "current_value": pid,
                    "suggested_action": f"Party {pid} is listed twice",
                })
            party_ids.add(pid)
            known = country_codes if party.get("type") == "country" else set(intblocks_by_id)
            if pid not in known:
                issues.append({
                    "issue_type": "UNRESOLVED_TRADE_AGREEMENT_PARTY",
                    "file_path": path,
                    "record_id": rid,
                    "field": field,
                    "current_value": pid,
                    "suggested_action": f"Party {pid} does not match any {party.get('type')} id",
                })

        status = record.get("status")
        dates = _dates(record, intblock)
        for needed, key in ((NEEDS_SIGNED, "signed"), (NEEDS_IN_FORCE, "in_force"), (NEEDS_ENDED, "ended")):
            # An agreement applied provisionally counts as in force without a definitive date.
            if key == "in_force" and dates.get("provisional_application"):
                continue
            if status in needed and not dates.get(key):
                issues.append({
                    "issue_type": "TRADE_AGREEMENT_STATUS_DATE",
                    "file_path": path,
                    "record_id": rid,
                    "field": key,
                    "current_value": status,
                    "suggested_action": f"status {status} needs a {key} date"
                    + (" (read from the linked intblock)" if intblock is not None else ""),
                })
        for key in ("in_force", "provisional_application"):
            if status in {"signed", "proposed", "negotiating", "suspended", "abandoned"} and dates.get(key):
                issues.append({
                    "issue_type": "TRADE_AGREEMENT_STATUS_DATE",
                    "file_path": path,
                    "record_id": rid,
                    "field": key,
                    "current_value": status,
                    "suggested_action": f"status {status} contradicts the {key} date {dates[key]}",
                })
        # An agreement may enter into force retroactively (ANZCERTA: signed 28 March 1983, in
        # force from 1 January 1983), so only ``ended`` is checked against the earlier dates.
        # Compare at the shared precision, so 2018 and 2018-07-17 do not conflict.
        ended = dates.get("ended")
        for key in ("signed", "in_force", "provisional_application"):
            value = dates.get(key)
            if ended and value:
                n = min(len(str(value)), len(str(ended)))
                if str(value)[:n] > str(ended)[:n]:
                    issues.append({
                        "issue_type": "TRADE_AGREEMENT_STATUS_DATE",
                        "file_path": path,
                        "record_id": rid,
                        "field": "ended",
                        "current_value": f"{key}={value}, ended={ended}",
                        "suggested_action": f"ended is earlier than {key}",
                    })

        for key in ("supersedes", "superseded_by"):
            ref = record.get(key)
            if ref and str(ref) not in registry_ids:
                issues.append({
                    "issue_type": "UNRESOLVED_TRADE_AGREEMENT_REF",
                    "file_path": path,
                    "record_id": rid,
                    "field": key,
                    "current_value": ref,
                    "suggested_action": f"{key} {ref} does not match any trade agreement id",
                })
        issues.extend(check_instruments(record, path))
        if status == "superseded" and not record.get("superseded_by"):
            issues.append({
                "issue_type": "TRADE_AGREEMENT_STATUS_DATE",
                "file_path": path,
                "record_id": rid,
                "field": "superseded_by",
                "current_value": status,
                "suggested_action": "status superseded needs superseded_by",
            })
    return issues


def _current_roles(record: dict[str, Any], intblock: dict[str, Any] | None) -> dict[str, set[str]]:
    """Current party ids of a preference scheme by role, from its parties or its linked intblock."""
    roles: dict[str, set[str]] = {"grantor": set(), "beneficiary": set()}
    if intblock is not None:
        for inc in intblock.get("includes") or []:
            role = INCLUDE_ROLES.get(str(inc.get("status"))) if isinstance(inc, dict) else None
            if role and not inc.get("left"):
                roles[role].add(str(inc.get("id")))
        return roles
    for party in record.get("parties") or []:
        if isinstance(party, dict) and party.get("role") in roles and not party.get("left"):
            roles[str(party["role"])].add(str(party.get("id")))
    return roles


def check_preference_schemes(
    records: list[dict[str, Any]], paths: list[str], intblocks: list[dict[str, Any]]
) -> list[Issue]:
    """Party roles, sub-scheme parents and WTO PTA ids (``add-preference-scheme-rosters``)."""
    issues: list[Issue] = []
    intblocks_by_id = {str(r.get("id")): r for r in intblocks if r.get("id")}
    by_id = {str(r.get("id")): r for r in records if r.get("id")}
    parents = {str(r.get("parent")) for r in records if r.get("parent")}
    pta_seen: dict[int, str] = {}

    def linked(record: dict[str, Any]) -> dict[str, Any] | None:
        return intblocks_by_id.get(str(record.get("intblock"))) if record.get("intblock") else None

    for record, path in zip(records, paths, strict=True):
        rid = str(record.get("id") or "")
        scheme = record.get("agreement_type") == PREFERENCE_SCHEME
        parties = [p for p in record.get("parties") or [] if isinstance(p, dict)]
        intblock = linked(record)

        if not scheme:
            for index, party in enumerate(parties):
                if party.get("role"):
                    issues.append(_issue(
                        "TRADE_AGREEMENT_PARTY_ROLE", path, rid, f"parties[{index}].role", party.get("role"),
                        "role is set only on preference_scheme records; remove it",
                    ))
            if record.get("parent"):
                issues.append(_issue(
                    "TRADE_AGREEMENT_PARENT", path, rid, "parent", record.get("parent"),
                    "parent is set only on preference_scheme records; remove it",
                ))
        else:
            for index, party in enumerate(parties):
                if not party.get("role"):
                    issues.append(_issue(
                        "TRADE_AGREEMENT_PARTY_ROLE", path, rid, f"parties[{index}].role", party.get("id"),
                        "Every party of a preference scheme needs role: grantor or beneficiary",
                    ))
            if intblock is not None:
                for inc in intblock.get("includes") or []:
                    if (
                        isinstance(inc, dict)
                        and inc.get("status") in PARTY_INCLUDE_STATUSES
                        and inc.get("status") not in INCLUDE_ROLES
                    ):
                        issues.append(_issue(
                            "TRADE_AGREEMENT_PARTY_ROLE", path, rid, "intblock", f"{inc.get('id')}: {inc.get('status')}",
                            f"intblock {record.get('intblock')} is a preference scheme; give its parties "
                            "status contributor (grantor) or recipient (beneficiary)",
                        ))
            if parties or intblock is not None:
                every = {"grantor": set(), "beneficiary": set()}
                if intblock is not None:
                    for inc in intblock.get("includes") or []:
                        role = INCLUDE_ROLES.get(str(inc.get("status"))) if isinstance(inc, dict) else None
                        if role:
                            every[role].add(str(inc.get("id")))
                else:
                    for party in parties:
                        if party.get("role") in every:
                            every[str(party["role"])].add(str(party.get("id")))
                if not every["grantor"]:
                    issues.append(_issue(
                        "TRADE_AGREEMENT_PARTY_ROLE", path, rid, "parties", "", "A preference scheme needs a grantor",
                    ))
                if not every["beneficiary"] and rid not in parents:
                    issues.append(_issue(
                        "TRADE_AGREEMENT_PARTY_ROLE", path, rid, "parties", "",
                        "A preference scheme needs a beneficiary, unless it is the parent of another scheme",
                    ))

            ref = record.get("parent")
            parent = by_id.get(str(ref)) if ref else None
            if ref and parent is None:
                issues.append(_issue(
                    "TRADE_AGREEMENT_PARENT", path, rid, "parent", ref, f"parent {ref} does not match any trade agreement id",
                ))
            elif parent is not None and parent.get("agreement_type") != PREFERENCE_SCHEME:
                issues.append(_issue(
                    "TRADE_AGREEMENT_PARENT", path, rid, "parent", ref, f"parent {ref} is not a preference_scheme record",
                ))
            elif parent is not None:
                seen, node = {rid}, parent
                while node is not None and node.get("parent"):
                    nid = str(node.get("parent"))
                    if nid in seen:
                        issues.append(_issue(
                            "TRADE_AGREEMENT_PARENT", path, rid, "parent", ref, f"The chain of parents of {rid} has a cycle",
                        ))
                        break
                    seen.add(nid)
                    node = by_id.get(nid)
                mine, theirs = _current_roles(record, intblock), _current_roles(parent, linked(parent))
                if theirs["beneficiary"]:
                    if mine["grantor"] != theirs["grantor"]:
                        issues.append(_issue(
                            "TRADE_AGREEMENT_PARENT", path, rid, "parent", ref,
                            f"Grantors {sorted(mine['grantor'])} differ from the grantors of {ref} "
                            f"{sorted(theirs['grantor'])}",
                        ))
                    outside = sorted(mine["beneficiary"] - theirs["beneficiary"])
                    if outside:
                        issues.append(_issue(
                            "TRADE_AGREEMENT_PARENT", path, rid, "parent", ref,
                            f"Current beneficiaries {outside} are not current beneficiaries of {ref}",
                        ))

        for value in record.get("wto_pta_ids") or []:
            if not isinstance(value, int):
                continue
            if value in pta_seen and pta_seen[value] != rid:
                issues.append(_issue(
                    "DUPLICATE_WTO_PTA_ID", path, rid, "wto_pta_ids", value, f"WTO PTA id {value} is also used by {pta_seen[value]}",
                ))
            pta_seen.setdefault(value, rid)
    return issues


def _later(value: Any, other: Any) -> bool:
    """``value`` is later than ``other``, compared at their shared precision (2018 vs 2018-07-17 is equal)."""
    n = min(len(str(value)), len(str(other)))
    return str(value)[:n] > str(other)[:n]


def check_party_dates(records: list[dict[str, Any]], paths: list[str]) -> list[Issue]:
    """A listed party's dates lie within the agreement's dates (``add-preference-scheme-beneficiary-history``)."""
    issues: list[Issue] = []
    for record, path in zip(records, paths, strict=True):
        rid = str(record.get("id") or "")
        start, ended = record.get("in_force"), record.get("ended")
        for index, party in enumerate(record.get("parties") or []):
            if not isinstance(party, dict):
                continue
            joined, left = party.get("in_force"), party.get("left")
            field = f"parties[{index}]"
            if joined and start and _later(start, joined):
                issues.append(_issue(
                    "TRADE_AGREEMENT_PARTY_DATE", path, rid, f"{field}.in_force", joined,
                    f"Party {party.get('id')} is in force from {joined}, before the agreement ({start})",
                ))
            if left and ended and _later(left, ended):
                issues.append(_issue(
                    "TRADE_AGREEMENT_PARTY_DATE", path, rid, f"{field}.left", left,
                    f"Party {party.get('id')} left on {left}, after the agreement ended ({ended})",
                ))
            if left and joined and not _later(left, joined):
                issues.append(_issue(
                    "TRADE_AGREEMENT_PARTY_DATE", path, rid, f"{field}.left", left,
                    f"Party {party.get('id')} left on {left}, not after it joined ({joined})",
                ))
    return issues


def check_edit_uuids(
    records: list[dict[str, Any]], paths: list[str], intblocks: list[dict[str, Any]]
) -> list[Issue]:
    """One ``edit_uuid`` on several records only when they share a date of signature.

    EDIT lists a treaty of Czechoslovakia, the USSR or Yugoslavia once, and the registry has
    one record per successor state (or one per bilateral pair of a plurilateral treaty), so
    those records share the uuid and the date. A record's date is the one it exports (its
    own, else its linked intblock's).
    """
    intblocks_by_id = {str(r.get("id")): r for r in intblocks if r.get("id")}
    first: dict[str, tuple[str, Any]] = {}
    issues: list[Issue] = []
    for record, path in zip(records, paths, strict=True):
        uuid = record.get("edit_uuid")
        if not uuid:
            continue
        rid = str(record.get("id") or "")
        linked = record.get("intblock")
        signed = _dates(record, intblocks_by_id.get(str(linked)) if linked else None)["signed"]
        if uuid not in first:
            first[uuid] = (rid, signed)
            continue
        other, other_signed = first[uuid]
        if str(signed or "") != str(other_signed or ""):
            issues.append(_issue(
                "SHARED_EDIT_UUID", path, rid, "edit_uuid", uuid,
                f"edit_uuid {uuid} is also set on {other}, signed {other_signed or 'on no recorded date'}, "
                f"and this record is signed {signed or 'on no recorded date'}; "
                "only records with the same date of signature share an EDIT document",
            ))
    return issues


def check_trade_agreement_files(errors: list[tuple[str, str]]) -> list[Issue]:
    """Files under data/trade_agreements/ that are not valid YAML mappings."""
    return [
        {
            "issue_type": "SCHEMA_ERROR",
            "file_path": path,
            "record_id": Path(path).stem,
            "field": "(root)",
            "current_value": "",
            "suggested_action": message,
        }
        for path, message in errors
    ]


def check_intblock_candidates(records: list[dict[str, Any]], paths: list[str]) -> list[Issue]:
    """Report-only: signed or in-force agreements with three or more listed parties and no intblock.

    Preference schemes are not reported: they stay registry records (``add-preference-scheme-rosters``).
    """
    issues: list[Issue] = []
    for record, path in zip(records, paths, strict=True):
        parties = [p for p in record.get("parties") or [] if isinstance(p, dict) and not p.get("left")]
        if record.get("intblock") or record.get("status") not in CANDIDATE_STATUSES or len(parties) < 3:
            continue
        # A non-reciprocal scheme is a set of grantor-beneficiary links, not a country group.
        if record.get("agreement_type") == PREFERENCE_SCHEME:
            continue
        issues.append({
            "issue_type": "TRADE_AGREEMENT_INTBLOCK_CANDIDATE",
            "file_path": path,
            "record_id": str(record.get("id")),
            "field": "parties",
            "current_value": str(len(parties)),
            "suggested_action": "Add an intblock with a roster from an official source and link it with intblock:",
        })
    return issues


def check_instruments_before_agreement(
    records: list[dict[str, Any]], paths: list[str], intblocks: list[dict[str, Any]]
) -> list[Issue]:
    """Report-only: instruments other than early harvest signed before their agreement's signature.

    Not an error: a linked record can read its signature date from the intblock, and an
    organization's founding instrument may postdate a framework agreement it amends or completes.
    """
    by_id = {str(r.get("id")): r for r in intblocks if r.get("id")}
    issues: list[Issue] = []
    for record, path in zip(records, paths, strict=True):
        linked = record.get("intblock")
        signed = _dates(record, by_id.get(str(linked)) if linked else None).get("signed")
        for item in record.get("instruments") or []:
            if not isinstance(item, dict) or item.get("kind") == "early_harvest":
                continue
            if _earlier(item.get("signed"), signed):
                issues.append({
                    "issue_type": "TRADE_AGREEMENT_INSTRUMENT_BEFORE_AGREEMENT",
                    "file_path": path,
                    "record_id": str(record.get("id")),
                    "field": f"instruments[{item.get('id')}].signed",
                    "current_value": f"{item.get('signed')} < {signed}",
                    "suggested_action": "Check the instrument and agreement signature dates",
                })
    return issues


def check_trade_agreement_freshness(
    records: list[dict[str, Any]], paths: list[str], max_age_months: int, today: date | None = None
) -> list[Issue]:
    """Warn when a record's ``last_verified`` is older than the configured threshold."""
    if max_age_months <= 0:
        return []
    today = today or date.today()
    issues: list[Issue] = []
    for record, path in zip(records, paths, strict=True):
        raw = record.get("last_verified")
        try:
            checked = date.fromisoformat(str(raw))
        except ValueError:
            continue
        months = (today.year - checked.year) * 12 + (today.month - checked.month)
        if months > max_age_months:
            issues.append({
                "issue_type": "STALE_TRADE_AGREEMENT",
                "file_path": path,
                "record_id": str(record.get("id")),
                "field": "last_verified",
                "current_value": str(raw),
                "suggested_action": f"last_verified is {months} months old; re-check the record",
            })
    return issues


def check_partial_dates(
    records: list[dict[str, Any]], paths: list[str], intblocks: list[dict[str, Any]]
) -> list[Issue]:
    """Every registry date must be YYYY, YYYY-MM or YYYY-MM-DD and a real calendar date.

    A linked record copies its intblock's ``founded`` into ``signed``, so the intblock's
    ``founded`` must not be an interval (``PARTIAL_DATE_FORMAT`` on the record's ``intblock`` field).
    """
    issues: list[Issue] = []
    intblocks_by_id = {str(r.get("id")): r for r in intblocks if r.get("id")}
    for record, path in zip(records, paths, strict=True):
        rid = str(record.get("id") or "unknown")
        candidates: list[tuple[str, Any]] = [
            (key, record.get(key)) for key in ("signed", "in_force", "provisional_application", "ended")
        ]
        for party in record.get("parties") or []:
            if isinstance(party, dict):
                pid = party.get("id")
                candidates += [(f"parties[{pid}].{key}", party.get(key))
                               for key in ("signed", "in_force", "provisional_application", "left")]
        for item in record.get("instruments") or []:
            if isinstance(item, dict):
                iid = item.get("id")
                candidates += [(f"instruments[{iid}].{key}", item.get(key)) for key in ("signed", "in_force", "ended")]
        for field, raw in candidates:
            if not is_valid_partial_date(raw):
                issues.append(_issue("PARTIAL_DATE_FORMAT", path, rid, field, raw,
                                     f"{field} '{raw}' is not a calendar date in the partial-date grammar ({GRAMMAR_HINT})"))
        linked = record.get("intblock")
        intblock = intblocks_by_id.get(str(linked)) if linked else None
        founded = intblock.get("founded") if intblock else None
        parsed = parse_partial_date(founded, allow_interval=True)
        if parsed is not None and parsed.precision == "range":
            issues.append(_issue("PARTIAL_DATE_FORMAT", path, rid, "intblock", linked,
                                 f"intblock {linked} has the interval founded '{founded}', which a linked "
                                 "record would copy into signed; give the intblock a single date or unlink it"))
    return issues
