"""CLI entrypoint for ria-lint.

Sub-commands:
  resolve TARGET   exact hit by URL or bare DOI (or doi: prefixed)
  find QUERY       substring match across node fields
  list             enumerate nodes (--group / --kind to filter)
  meta             mirror provenance: version, sha256, node_count, source

Global flags:
  --json           machine-readable output
  --version        print package version

Exit codes:
  0 ok / hit;  3 miss (resolve / find with no match);  2 argparse error.
"""
from __future__ import annotations
import argparse
import json
import sys

from . import __version__, graph


def _print_node(n):
    u = n.get("url") or ("https://doi.org/" + n["doi"] if n.get("doi") else None)
    print(f"[{n.get('group')}] {n.get('kind')} {n.get('id')}")
    if u:
        print(f"  url:        {u}")
    print(f"  verified:   {n.get('verified')}   http: {n.get('http_status')}   checked_at: {n.get('checked_at')}")
    if n.get("recheck_after"):
        print(f"  recheck_after: {n.get('recheck_after')}")
    print(f"  value:      {n.get('value')}")
    print(f"  conclusion: {n.get('conclusion')}")
    if n.get("source"):
        print(f"  source:     {n.get('source')}")


def _resolve(target):
    t = target.strip()
    # 具体形式优先, 再退回通用 URL/DOI
    if t.lower().startswith(("http://doi.org/", "https://doi.org/")):
        bare = t.split("doi.org/", 1)[1]
        return graph.resolve(doi=bare) or graph.resolve(url=t)
    if t.lower().startswith("doi:"):
        return graph.resolve(doi=t[4:])
    if t.startswith(("http://", "https://")):
        return graph.resolve(url=t)
    if t.startswith("10."):
        return graph.resolve(doi=t)
    # fallback: try url then doi
    return graph.resolve(url=t) or graph.resolve(doi=t)


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="ria-lint",
        description="Query the RIA L0 verified-anchor graph (read-only).",
    )
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    pr = sub.add_parser("resolve", help="exact hit by URL or DOI")
    pr.add_argument("target")
    pf = sub.add_parser("find", help="substring search over node fields")
    pf.add_argument("query")
    pl = sub.add_parser("list", help="list all nodes (or filter)")
    pl.add_argument("--group")
    pl.add_argument("--kind")
    sub.add_parser("meta", help="mirror provenance (source/sha256/count)")

    ns = p.parse_args(argv)
    as_json = ns.json

    if ns.cmd == "resolve":
        node = _resolve(ns.target)
        if as_json:
            print(json.dumps(node, ensure_ascii=False))
        elif node is None:
            print(f"NOT_IN_GRAPH: {ns.target}")
        else:
            _print_node(node)
        return 0 if node else 3

    if ns.cmd == "find":
        hits = graph.find(ns.query)
        if as_json:
            print(json.dumps(hits, ensure_ascii=False))
        elif not hits:
            print("no matches")
        else:
            for a in hits:
                _print_node(a)
        return 0 if hits else 3

    if ns.cmd == "list":
        nodes = graph.list_nodes(group=ns.group, kind=ns.kind)
        if as_json:
            print(json.dumps(nodes, ensure_ascii=False))
        else:
            for a in nodes:
                print(f"[{a.get('group')}] {a.get('kind')} {a.get('id')}  verified={a.get('verified')}")
            print(f"-- {len(nodes)} nodes --")
        return 0

    if ns.cmd == "meta":
        m = graph.graph_meta()
        if as_json:
            print(json.dumps(m, ensure_ascii=False))
        else:
            for k, v in m.items():
                print(f"{k}: {v}")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
