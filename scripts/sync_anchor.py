#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_anchor.py — refresh the L0 anchor graph mirror bundled in ria_lint/_data/.

generate-don't-author: this script ONLY copies from the authoritative upstream
and records provenance (source URL, sha256 of anchors array, fetch timestamp).
It never modifies verified/http_status/checked_at fields.

Usage:
  python scripts/sync_anchor.py            # fetch + write
  python scripts/sync_anchor.py --check    # compare bundled vs upstream sha256 only

Exit codes: 0 in-sync / written; 1 invalid graph; 2 fetch fail; 3 --check drift.
"""
from __future__ import annotations
import argparse, datetime, hashlib, json, os, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MIRROR = os.path.join(HERE, "..", "src", "ria_lint", "_data", "anchors.json")
CRIT_MIRROR = os.path.join(HERE, "..", "src", "ria_lint", "_data", "criteria.json")
RAW = ("https://raw.githubusercontent.com/yimeng2026/materials-ria-audit/"
       "main/registry/anchors.json")
RAW_CRIT = ("https://raw.githubusercontent.com/yimeng2026/materials-ria-audit/"
            "main/registry/criteria.json")
UA = "Mozilla/5.0 (ria-lint; +anchor-mirror-sync)"


def payload_sha(anchors):
    blob = json.dumps(anchors, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def build_mirror(data, origin):
    anchors = data.get("anchors")
    if not isinstance(anchors, list) or not anchors:
        return None
    return {
        "mirror_of": "materials-ria-audit/registry/anchors.json",
        "source": origin,
        "anchors_sha256": payload_sha(anchors),
        "node_count": len(anchors),
        "mirrored_at": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "version": data.get("version"),
        "schema_version": data.get("schema_version"),
        "recheck_policy": data.get("recheck_policy"),
        "note": ("派生镜像，勿手改。权威源 materials-ria-audit（该仓 tools/recheck.py "
                 "每月复验 url/doi）；重跑 scripts/sync_anchor.py 刷新。"),
        "anchors": anchors,
    }


def fetch():
    try:
        req = urllib.request.Request(RAW, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8")), RAW
    except Exception as e:
        sys.stderr.write(f"fetch failed: {e}\n")
        return None, None


def fetch_url(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        sys.stderr.write("fetch %s failed: %s\n" % (url, e))
        return None


def build_criteria_mirror(cdata):
    if not isinstance(cdata, dict) or not cdata.get("judgments"):
        return None
    blob = json.dumps(cdata, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return {
        "mirror_of": "materials-ria-audit/registry/criteria.json",
        "source": RAW_CRIT,
        "criteria_sha256": hashlib.sha256(blob).hexdigest(),
        "judgment_count": len(cdata["judgments"]),
        "mirrored_at": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "version": cdata.get("version"),
        "note": "派生镜像,勿手改。权威源 materials-ria-audit。",
        "payload": cdata,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ns = ap.parse_args(argv)
    data, origin = fetch()
    if data is None:
        return 2
    mirror = build_mirror(data, origin)
    if mirror is None:
        sys.stderr.write("authoritative source is not a valid anchor graph\n")
        return 1

    # criteria mirror (best-effort; network blip on criteria should not block anchor sync)
    cdata = fetch_url(RAW_CRIT)
    cmirror = build_criteria_mirror(cdata) if cdata else None

    if ns.check:
        rc = 0
        if not os.path.exists(MIRROR):
            print("MIRROR_MISSING"); return 3
        cur = json.load(open(MIRROR, encoding="utf-8"))
        if cur.get("anchors_sha256") != mirror["anchors_sha256"]:
            print(f"ANCHOR DRIFT bundled={cur.get('anchors_sha256')} upstream={mirror['anchors_sha256']}")
            rc = 3
        else:
            print("anchors in_sync")
        if cmirror and os.path.exists(CRIT_MIRROR):
            cc = json.load(open(CRIT_MIRROR, encoding="utf-8"))
            if cc.get("criteria_sha256") != cmirror["criteria_sha256"]:
                print(f"CRITERIA DRIFT bundled={cc.get('criteria_sha256')} upstream={cmirror['criteria_sha256']}")
                rc = 3
            else:
                print("criteria in_sync")
        return rc

    json.dump(mirror, open(MIRROR, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"synced {mirror['node_count']} anchors | sha256={mirror['anchors_sha256'][:12]}")
    if cmirror:
        json.dump(cmirror, open(CRIT_MIRROR, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"synced {cmirror['judgment_count']} criteria | sha256={cmirror['criteria_sha256'][:12]}")
    # self-verify: re-read what we just wrote and confirm content hashes to recorded sha
    import sys as _s
    _s.path.insert(0, os.path.join(HERE, "..", "src"))
    try:
        from ria_lint.graph import verify_integrity
        v = verify_integrity()
        if not v["ok"]:
            sys.stderr.write("INTEGRITY CHECK FAILED after sync: %s\n" % "; ".join(v["issues"]))
            return 1
        print("integrity: VERIFIED (anchors=%s nodes, criteria=%s judgments)"
              % (v["node_count"], v["judgment_count"]))
    except Exception as e:
        sys.stderr.write("integrity self-check skipped: %s\n" % e)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
