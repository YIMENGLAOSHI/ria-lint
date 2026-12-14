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
import os
import sys

from . import __version__, graph, lint
from . import receipt as receipt_mod

_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_data")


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
    # Windows 控制台默认窄编码(cp936/GBK)会让 CJK/⇒/× 触发 UnicodeEncodeError;
    # 统一切到 UTF-8 且遇错替换, 保证跨终端不崩(内容仍 UTF-8, CI/Linux 无影响)。
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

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
    sub.add_parser("verify", help="recompute mirror sha256 and check integrity (offline)")
    plt = sub.add_parser("lint", help="run deterministic judgments on claim record JSON file(s)")
    plt.add_argument("files", nargs="+")
    plt.add_argument("--receipt", action="store_true",
                     help="wrap flags in a reproducible audit receipt (content-hashed provenance)")
    sub.add_parser("criteria", help="list bundled criteria specs (source/sha/count)")
    pvr = sub.add_parser("verify-receipt", help="recompute a receipt's core hash & check drift")
    pvr.add_argument("file")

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

    if ns.cmd == "verify":
        v = graph.verify_integrity()
        if as_json:
            print(json.dumps(v, ensure_ascii=False))
        else:
            print("anchor mirror : %s (%s nodes, sha256=%s)" % (
                "OK" if v["anchors_ok"] else "FAIL",
                v["node_count"], (v["anchors_actual"] or "")[:12]))
            if v["criteria_ok"] is not None:
                print("criteria mirror: %s (%s judgments, sha256=%s)" % (
                    "OK" if v["criteria_ok"] else "FAIL",
                    v["judgment_count"], (v["criteria_actual"] or "")[:12]))
            print("structural    : %s" % ("OK" if v["structural_ok"] else "FAIL"))
            for it in v["issues"]:
                print("  ! " + it)
            print("INTEGRITY %s" % ("VERIFIED" if v["ok"] else "FAILED"))
        return 0 if v["ok"] else 1

    if ns.cmd == "criteria":
        try:
            c = json.load(open(os.path.join(_DATA, "criteria.json"), encoding="utf-8"))
        except FileNotFoundError:
            print("NO_CRITERIA"); return 4
        payload = c.get("payload", {})
        rows = payload.get("judgments", [])
        if as_json:
            print(json.dumps(rows, ensure_ascii=False)); return 0
        print("# RIA 判据 (mirrored from %s @ %s)" % (c.get("mirror_of"), c.get("mirrored_at")))
        for j in rows:
            print(f"[{j['id']}] {j.get('name','')}")
            print(f"    {j.get('statement','')}")
        print(f"-- {len(rows)} judgments, criteria_sha256={c.get('criteria_sha256','')[:12]} --")
        return 0

    if ns.cmd == "lint":
        total_flags = 0
        results = {}
        for path in ns.files:
            try:
                rec = json.load(open(path, encoding="utf-8"))
            except Exception as e:
                print(f"ERROR {path}: {e}", file=sys.stderr); return 4
            flags = lint.audit(rec)
            total_flags += len(flags)
            if getattr(ns, "receipt", False):
                r = receipt_mod.build_receipt(
                    flags, record_id=rec.get("id"), product=rec.get("product"),
                    judgments_applied=[f["judgment"] for f in flags])
                results[path] = {"id": rec.get("id"), "receipt": r}
                if not as_json:
                    print(f"[{rec.get('id', os.path.basename(path))}] "
                          f"flags={r['flag_count']} core_sha256={r['core_sha256'][:16]}")
                    print(f"  engine=ria-lint {r['engine_version']} "
                          f"anchors_sha256={(r['provenance'].get('anchors_sha256') or '')[:12]} "
                          f"criteria_sha256={(r['provenance'].get('criteria_sha256') or '')[:12]}")
            else:
                results[path] = {"id": rec.get("id"), "flags": flags}
                if not as_json:
                    print(f"[{rec.get('id', os.path.basename(path))}] flags={len(flags)}")
                    for f in flags:
                        print(f"  {f['judgment']}  {f['detail']}")
        if as_json:
            print(json.dumps(results, ensure_ascii=False))
        return 1 if total_flags else 0

    if ns.cmd == "verify-receipt":
        try:
            obj = json.load(open(ns.file, encoding="utf-8"))
        except Exception as e:
            print(f"ERROR {ns.file}: {e}", file=sys.stderr); return 4

        def _extract(o):
            if isinstance(o, dict):
                if "core_sha256" in o:
                    return [o]
                if "receipt" in o and isinstance(o["receipt"], dict):
                    return [_extract_receipt(o["receipt"])]
                out = []
                for v in o.values():
                    out.extend(_extract(v))
                return out
            if isinstance(o, list):
                res = []
                for v in o:
                    res.extend(_extract(v))
                return res
            return []

        def _extract_receipt(r):
            return r

        receipts = _extract(obj)
        if not receipts:
            print("NO_RECEIPT_FOUND", file=sys.stderr); return 4
        all_ok = True
        results = []
        for r in receipts:
            res = receipt_mod.verify_receipt(r, recompute_provenance=receipt_mod.provenance_bundled)
            all_ok = all_ok and res["ok"]
            results.append({"record_id": r.get("record_id"), "core_sha256": r.get("core_sha256"), **res})
        if as_json:
            print(json.dumps({"ok": all_ok, "receipts": results}, ensure_ascii=False))
        else:
            for x in results:
                tag = "OK" if x["ok"] else "FAIL"
                print(f"[{tag}] {x.get('record_id')} {str(x.get('core_sha256'))[:16]}")
                for it in x.get("issues", []):
                    print("   ! " + it)
            print(f"{len(receipts)} receipt(s) verified, all_ok={all_ok}")
        return 0 if all_ok else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
