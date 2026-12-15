#!/usr/bin/env python3
"""
Offline pre-/post-cook manifest auditor (Python 3.13 pure standard library).

Entry point:
    compare(before, after, retired, added) -> dict

Audits layered cook manifests without reading files or mutating inputs:
- Resolves each object independently by highest integer `layer`.
- Separates expected `content` changes (e.g. major engine recook) from audit failures.
- Enforces strict 1-to-1 mapping between effective object names and `package_id`.
- Fails (`ok = False`) on case drift, case-insensitive name ambiguity, shared
  package_ids, same-layer conflicting content/package_id, invalid paths/hashes/layers,
  unapproved missing/added objects, and duplicate/unused/conflicting exemptions.
- Output is strictly order-independent, JSON-serializable, and does not infer
  runtime success.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Sequence, Set, Tuple

_OBJ_PATH_RE = re.compile(r"^/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+$")
_CONTENT_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
_PACKAGE_ID_HEX_RE = re.compile(r"^[0-9a-fA-F]{16}$")


def _is_valid_object_path(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    if not _OBJ_PATH_RE.match(value):
        return False
    # Reject '.' or '..' path segments
    for seg in value.split("/")[1:]:
        if seg in (".", ".."):
            return False
    return True


def _validate_manifest_entry(entry: Any) -> Tuple[bool, str, Dict[str, Any]]:
    if not isinstance(entry, dict):
        return False, "entry_not_dict", {
            "object": repr(entry),
            "reasons": ["entry_not_dict"],
        }

    obj = entry.get("object")
    layer = entry.get("layer")
    content = entry.get("content")
    package_id = entry.get("package_id")

    errs: List[str] = []
    if not _is_valid_object_path(obj):
        errs.append("invalid_object_path")
    if not (isinstance(layer, int) and not isinstance(layer, bool)):
        errs.append("invalid_layer")
    if not (isinstance(content, str) and _CONTENT_HEX_RE.match(content)):
        errs.append("invalid_content_hash")
    if not (isinstance(package_id, str) and _PACKAGE_ID_HEX_RE.match(package_id)):
        errs.append("invalid_package_id")

    if errs:
        return False, ",".join(errs), {
            "object": obj if isinstance(obj, str) else repr(obj),
            "reasons": errs,
        }

    return True, "", {
        "object": obj,
        "layer": layer,
        "content": content,
        "package_id": package_id,
    }


def _resolve_manifest(
    records: Sequence[Any],
) -> Dict[str, Any]:
    invalid_entries: List[Dict[str, Any]] = []
    # by_obj[exact_obj][layer] -> list of (content, package_id)
    by_obj: Dict[str, Dict[int, List[Tuple[str, str]]]] = {}
    by_lower: Dict[str, Set[str]] = {}

    for rec in records:
        ok, _, parsed = _validate_manifest_entry(rec)
        if not ok:
            invalid_entries.append(parsed)
            continue
        obj = parsed["object"]
        layer = parsed["layer"]
        content = parsed["content"]
        pid = parsed["package_id"]
        by_obj.setdefault(obj, {}).setdefault(layer, []).append((content, pid))
        by_lower.setdefault(obj.lower(), set()).add(obj)

    invalid_entries.sort(key=lambda x: (str(x["object"]), tuple(x["reasons"])))

    case_ambiguity: List[str] = []
    for _, spellings in sorted(by_lower.items()):
        if len(spellings) > 1:
            case_ambiguity.extend(sorted(spellings))
    case_ambiguity = sorted(set(case_ambiguity))

    same_layer_conflicts: List[str] = []
    same_layer_exact_duplicates = 0
    winners: Dict[str, Dict[str, Any]] = {}
    pid_to_objs: Dict[str, List[str]] = {}

    for obj in sorted(by_obj.keys()):
        layer_map = by_obj[obj]
        obj_has_conflict = False
        for _, pairs in sorted(layer_map.items()):
            if len(pairs) > 1:
                # Normalize package_id hex case for semantic equality check
                distinct_semantic = {(c, p.lower()) for c, p in pairs}
                distinct_exact = set(pairs)
                if len(distinct_semantic) > 1 or len(distinct_exact) > 1:
                    obj_has_conflict = True
                else:
                    same_layer_exact_duplicates += len(pairs) - 1
        if obj_has_conflict:
            same_layer_conflicts.append(obj)

        top_layer = max(layer_map.keys())
        # Deterministic winner even if top_layer had a conflict
        top_pairs = sorted(layer_map[top_layer])
        win_content, win_pid = top_pairs[0]
        winners[obj] = {
            "object": obj,
            "layer": top_layer,
            "content": win_content,
            "package_id": win_pid,
        }
        pid_to_objs.setdefault(win_pid.lower(), []).append(obj)

    shared_package_id: List[str] = []
    for _, objs in sorted(pid_to_objs.items()):
        if len(objs) > 1:
            shared_package_id.extend(objs)
    shared_package_id = sorted(set(shared_package_id))

    return {
        "invalid_entries": invalid_entries,
        "case_ambiguity": case_ambiguity,
        "same_layer_conflicts": sorted(same_layer_conflicts),
        "same_layer_exact_duplicates": same_layer_exact_duplicates,
        "shared_package_id": shared_package_id,
        "winners": winners,
        "pid_to_objs": pid_to_objs,
    }


def _parse_exemption_list(
    items: Sequence[Any],
) -> Tuple[Set[str], List[str], List[Dict[str, Any]]]:
    valid_set: Set[str] = set()
    duplicates: Set[str] = set()
    invalid: List[Dict[str, Any]] = []
    seen_lower: Dict[str, str] = {}

    for item in items:
        if not _is_valid_object_path(item):
            invalid.append({
                "object": item if isinstance(item, str) else repr(item),
                "reasons": ["invalid_exemption_path"],
            })
            continue
        low = item.lower()
        if item in valid_set:
            duplicates.add(item)
        elif low in seen_lower:
            # Case-variant duplicate in exemption list
            duplicates.add(seen_lower[low])
            duplicates.add(item)
            valid_set.add(item)
        else:
            seen_lower[low] = item
            valid_set.add(item)

    invalid.sort(key=lambda x: (str(x["object"]), tuple(x["reasons"])))
    return valid_set, sorted(duplicates), invalid


def compare(
    before: Sequence[Dict[str, Any]],
    after: Sequence[Dict[str, Any]],
    retired: Sequence[str],
    added: Sequence[str],
) -> Dict[str, Any]:
    """
    Compare pre-cook (`before`) and post-cook (`after`) layered manifests
    against explicit full-name `retired` and `added` exemption lists.

    Does not read files or mutate any input object. Returns a strictly
    order-independent, JSON-serializable audit dictionary.
    """
    for arg_name, arg_val in (
        ("before", before),
        ("after", after),
        ("retired", retired),
        ("added", added),
    ):
        if not isinstance(arg_val, (list, tuple)):
            raise ValueError(f"{arg_name} must be a list or tuple; got {type(arg_val).__name__}")

    b_res = _resolve_manifest(before)
    a_res = _resolve_manifest(after)

    retired_set, dup_retired, inv_retired = _parse_exemption_list(retired)
    added_set, dup_added, inv_added = _parse_exemption_list(added)

    # Check conflicting exemptions (same object or case-variant in both retired & added)
    ret_low = {s.lower(): s for s in retired_set}
    add_low = {s.lower(): s for s in added_set}
    conflict_ex: Set[str] = set()
    for low in set(ret_low.keys()) & set(add_low.keys()):
        conflict_ex.add(ret_low[low])
        conflict_ex.add(add_low[low])

    b_win = b_res["winners"]
    a_win = a_res["winners"]
    b_keys = set(b_win.keys())
    a_keys = set(a_win.keys())

    surviving = sorted(b_keys & a_keys)
    before_only = b_keys - a_keys
    after_only = a_keys - b_keys

    # Case drift between before_only and after_only
    b_only_by_low: Dict[str, List[str]] = {}
    for k in before_only:
        b_only_by_low.setdefault(k.lower(), []).append(k)
    a_only_by_low: Dict[str, List[str]] = {}
    for k in after_only:
        a_only_by_low.setdefault(k.lower(), []).append(k)

    drift_lows = set(b_only_by_low.keys()) & set(a_only_by_low.keys())
    case_drift_objs: Set[str] = set()
    drift_b_set: Set[str] = set()
    drift_a_set: Set[str] = set()
    for low in drift_lows:
        for k in b_only_by_low[low]:
            case_drift_objs.add(k)
            drift_b_set.add(k)
        for k in a_only_by_low[low]:
            case_drift_objs.add(k)
            drift_a_set.add(k)

    # True removals and additions (excluding case-drifted pairs)
    true_removed = before_only - drift_b_set
    true_added = after_only - drift_a_set

    approved_retired = sorted(true_removed & retired_set)
    unexpected_missing = sorted(true_removed - retired_set)
    unused_retired = sorted(retired_set - true_removed)

    approved_added = sorted(true_added & added_set)
    unexpected_added = sorted(true_added - added_set)
    unused_added = sorted(added_set - true_added)

    # Content changes (informational; expected after major recook) and package_id stability
    content_changed: List[str] = []
    content_unchanged: List[str] = []
    package_id_changed: List[str] = []

    for obj in surviving:
        bw = b_win[obj]
        aw = a_win[obj]
        if bw["content"] != aw["content"]:
            content_changed.append(obj)
        else:
            content_unchanged.append(obj)
        if bw["package_id"].lower() != aw["package_id"].lower():
            package_id_changed.append(obj)

    # Cross-cook package_id reuse by a different object name
    cross_pid_reused: Set[str] = set()
    b_pid_map = b_res["pid_to_objs"]
    a_pid_map = a_res["pid_to_objs"]
    for pid_low in set(b_pid_map.keys()) & set(a_pid_map.keys()):
        b_objs = set(b_pid_map[pid_low])
        a_objs = set(a_pid_map[pid_low])
        if b_objs != a_objs:
            cross_pid_reused.update(b_objs)
            cross_pid_reused.update(a_objs)

    issues: Dict[str, List[Any]] = {
        "invalid_before_entries": b_res["invalid_entries"],
        "invalid_after_entries": a_res["invalid_entries"],
        "invalid_retired_entries": inv_retired,
        "invalid_added_entries": inv_added,
        "case_ambiguity_before": b_res["case_ambiguity"],
        "case_ambiguity_after": a_res["case_ambiguity"],
        "case_drift": sorted(case_drift_objs),
        "same_layer_conflict_before": b_res["same_layer_conflicts"],
        "same_layer_conflict_after": a_res["same_layer_conflicts"],
        "shared_package_id_before": b_res["shared_package_id"],
        "shared_package_id_after": a_res["shared_package_id"],
        "package_id_changed": sorted(package_id_changed),
        "cross_cook_package_id_reused": sorted(cross_pid_reused),
        "unexpected_missing": unexpected_missing,
        "unexpected_added": unexpected_added,
        "duplicate_retired_exemption": dup_retired,
        "duplicate_added_exemption": dup_added,
        "conflicting_exemptions": sorted(conflict_ex),
        "unused_retired_exemption": unused_retired,
        "unused_added_exemption": unused_added,
    }

    issue_counts = {k: len(v) for k, v in issues.items()}
    issue_total = sum(issue_counts.values())
    ok = issue_total == 0

    return {
        "ok": ok,
        "runtime_inference_disclaimer": (
            "Manifest audit verifies asset identity, layering, and exemption integrity "
            "only; ok=True does not prove runtime loading, rendering, or gameplay success."
        ),
        "counts": {
            "before_input": len(before),
            "after_input": len(after),
            "before_effective": len(b_win),
            "after_effective": len(a_win),
            "before_same_layer_exact_duplicates": b_res["same_layer_exact_duplicates"],
            "after_same_layer_exact_duplicates": a_res["same_layer_exact_duplicates"],
            "surviving": len(surviving),
            "content_changed": len(content_changed),
            "content_unchanged": len(content_unchanged),
            "approved_retired": len(approved_retired),
            "approved_added": len(approved_added),
            "issue_total": issue_total,
            "by_issue": issue_counts,
        },
        "changes": {
            "content_changed": content_changed,
            "content_unchanged": content_unchanged,
            "approved_retired": approved_retired,
            "approved_added": approved_added,
        },
        "issues": issues,
        "winners": {
            "before": b_win,
            "after": a_win,
        },
    }
