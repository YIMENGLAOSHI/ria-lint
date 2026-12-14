"""Anchor graph reader (offline, zero-dependency).

Data file: ria_lint/_data/anchors.json — mirror of the authoritative L0 graph
maintained at https://github.com/yimeng2026/materials-ria-audit/registry/anchors.json
"""
from __future__ import annotations
import hashlib
import json
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_PATH = os.path.join(_HERE, "_data", "anchors.json")
_CRIT_PATH = os.path.join(_HERE, "_data", "criteria.json")


def _sha(obj):
    """与 scripts/sync_anchor.py 逐字一致的规范化哈希。"""
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()



def _data():
    return json.load(open(_PATH, encoding="utf-8"))


def _anchors():
    return _data().get("anchors", [])


def resolve(url=None, doi=None):
    """Exact-match a node by full url or bare DOI. Returns a dict copy or None."""
    for a in _anchors():
        if url and a.get("url") == url:
            return dict(a)
        if doi and a.get("doi") == doi:
            return dict(a)
    return None


def find(query):
    """Substring match over value/url/doi/id/group/conclusion/source (case-folded)."""
    q = str(query).lower()
    out = []
    for a in _anchors():
        hay = " ".join(
            str(a.get(k, "")) for k in
            ("value", "url", "doi", "id", "group", "conclusion", "source")
        ).lower()
        if q in hay:
            out.append(dict(a))
    return out


def list_nodes(group=None, kind=None):
    nodes = _anchors()
    if group:
        nodes = [a for a in nodes if a.get("group") == group]
    if kind:
        nodes = [a for a in nodes if a.get("kind") == kind]
    return [dict(a) for a in nodes]


def graph_meta():
    d = _data()
    return {
        "version": d.get("version"),
        "schema_version": d.get("schema_version"),
        "node_count": len(d.get("anchors", [])),
        "anchors_sha256": d.get("anchors_sha256"),
        "mirrored_at": d.get("mirrored_at"),
        "mirror_of": d.get("mirror_of"),
        "source": d.get("source"),
        "recheck_policy": d.get("recheck_policy"),
    }


def verify_integrity(data=None, crit=None):
    """Recompute sha256 over the bundled mirrors and compare to the recorded provenance.

    This makes `generate-don't-author` machine-checkable *at the consumer*: if a mirror
    was tampered with, hand-edited, or truncated after sync (so its content no longer
    hashes to the sha256 it claims), we detect it here instead of silently serving
    misattributed data. Pure offline; no network.

    `data` / `crit` are the parsed mirror objects; when omitted they are loaded from the
    bundled files. Passing them makes the check unit-testable (e.g. tamper detection).

    Returns a dict:
      {anchors_ok, criteria_ok, anchors_recorded, anchors_actual,
       criteria_recorded, criteria_actual, node_count, judgment_count,
       structural_ok, issues:[...]}
    """
    d = data if data is not None else _data()
    issues = []

    anchors = d.get("anchors", [])
    a_recorded = d.get("anchors_sha256")
    a_actual = _sha(anchors) if a_recorded else None
    anchors_ok = (a_recorded is not None) and (a_actual == a_recorded)
    if a_recorded is None:
        issues.append("anchors mirror has no anchors_sha256 recorded")
    elif not anchors_ok:
        issues.append("ANCHOR INTEGRITY FAILURE: bundled content hashes to %s, mirror claims %s"
                      % (a_actual[:12], a_recorded[:12]))

    criteria_ok = None
    c_recorded = c_actual = None
    judgment_count = None
    c = crit
    if c is None and os.path.exists(_CRIT_PATH):
        c = json.load(open(_CRIT_PATH, encoding="utf-8"))
    if c is not None:
        payload = c.get("payload", {})
        judgment_count = len(payload.get("judgments", [])) if payload else None
        c_recorded = c.get("criteria_sha256")
        c_actual = _sha(payload) if c_recorded else None
        criteria_ok = (c_recorded is not None) and (c_actual == c_recorded)
        if c_recorded is None:
            issues.append("criteria mirror has no criteria_sha256 recorded")
        elif not criteria_ok:
            issues.append("CRITERIA INTEGRITY FAILURE: bundled content hashes to %s, mirror claims %s"
                          % (c_actual[:12], c_recorded[:12]))

    # structural sanity (independent of hashing)
    ids = [a.get("id") for a in anchors]
    structural_ok = bool(anchors) and all(ids) and len(set(ids)) == len(ids)
    if not bool(anchors):
        issues.append("no anchor nodes")
    elif not all(ids):
        issues.append("some anchor node missing id")
    elif len(set(ids)) != len(ids):
        issues.append("duplicate anchor node ids")

    return {
        "anchors_ok": anchors_ok,
        "criteria_ok": criteria_ok,
        "anchors_recorded": a_recorded,
        "anchors_actual": a_actual,
        "criteria_recorded": c_recorded,
        "criteria_actual": c_actual,
        "node_count": len(anchors),
        "judgment_count": judgment_count,
        "structural_ok": structural_ok,
        "issues": issues,
        "ok": bool(anchors_ok) and (criteria_ok is not False) and structural_ok,
    }

