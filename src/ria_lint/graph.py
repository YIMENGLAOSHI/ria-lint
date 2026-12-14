"""Anchor graph reader (offline, zero-dependency).

Data file: ria_lint/_data/anchors.json — mirror of the authoritative L0 graph
maintained at https://github.com/yimeng2026/materials-ria-audit/registry/anchors.json
"""
from __future__ import annotations
import json
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_PATH = os.path.join(_HERE, "_data", "anchors.json")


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
