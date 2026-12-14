#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zenodo_publish.py — 发布 ria-lint 到 Zenodo, 生成可引用 DOI。

单向操作: 发布后 DOI 不可删除(只能改为 withdrawn)。仅在用户明确授权后运行。

token 只从环境变量 ZENODO_TOKEN 读取, 绝不写入仓库/日志。

用法:
  set ZENODO_TOKEN=...        (或 export)
  python scripts/zenodo_publish.py --dry-run   # 预览 metadata + 待传文件, 不联网
  python scripts/zenodo_publish.py             # 建 draft + 上传 + publish

退出码: 0 成功(打印 DOI), 1 失败, 2 缺 token/文件。
"""
from __future__ import annotations
import argparse, json, mimetypes, os, sys, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
BASE = "https://zenodo.org/api"


def _meta():
    ver = "0.2.0"
    try:
        from ria_lint import __version__ as ver  # type: ignore
    except Exception:
        pass
    desc = ("ria-lint: read-only CLI + Python API over the RIA L0 verified-anchor graph, "
            "plus a domain-agnostic deterministic criteria linter (10 judgments) for research-integrity "
            "claim records. Anchors/criteria are machine-verified mirrors synced from the authoritative "
            "materials-ria-audit repository (generate-don't-author). Zero runtime dependencies.")
    return {
        "metadata": {
            "title": "ria-lint — RIA L0 verified-anchor graph query tool & claim linter",
            "version": "v" + ver,
            "upload_type": "software",
            "license": {"id": "MIT"},
            "language": "eng",
            "keywords": ["research-integrity", "meta-research", "verification", "anchor-graph",
                         "doi", "cli", "formalization-audit", "reproducibility"],
            "description": desc,
            "creators": [{"name": "Yimeng", "affiliation": "independent", "orcid": ""}],
            "related_identifiers": [
                {"identifier": "https://github.com/yimeng2026/ria-lint", "relation": "isVersionOf",
                 "resource_type": "software"},
                {"identifier": "https://github.com/yimeng2026/materials-ria-audit", "relation": "isDerivedFrom",
                 "resource_type": "software"},
                {"identifier": "https://github.com/yimeng2026/evidence-schema", "relation": "references",
                 "resource_type": "software"},
            ],
            "code_repository": {"url": "https://github.com/yimeng2026/ria-lint"},
        }
    }


def _files():
    out = []
    if os.path.isdir(DIST):
        for f in os.listdir(DIST):
            if f.endswith(".whl") or f.endswith(".tar.gz"):
                out.append(os.path.join(DIST, f))
    return out


def _req(url, method="GET", token=None, data=None, headers=None):
    h = dict(headers or {})
    if token:
        h["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, method=method, headers=h,
                                 data=(json.dumps(data).encode() if isinstance(data, (dict, list)) else data))
    return urllib.request.urlopen(req, timeout=60)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ns = ap.parse_args()
    meta = _meta()
    files = _files()
    print("=== metadata ===")
    print(json.dumps(meta, ensure_ascii=False, indent=1))
    print("=== files ===")
    for f in files:
        print("  ", os.path.basename(f))
    if ns.dry_run:
        return 0
    token = os.environ.get("ZENODO_TOKEN")
    if not token:
        print("ERROR: 需要环境变量 ZENODO_TOKEN", file=sys.stderr); return 2
    if not files:
        print("ERROR: dist/ 无 wheel/sdist; 先 python -m build", file=sys.stderr); return 2
    try:
        r = _req(BASE + "/deposit/depositions", "POST", token,
                 data=meta, headers={"Content-Type": "application/json"})
        dep = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        print("create failed:", e.code, e.read().decode()[:300], file=sys.stderr); return 1
    depid = dep["id"]
    print("deposition:", depid, "draft link:", dep.get("links", {}).get("html"))
    for f in files:
        name = os.path.basename(f)
        ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        with open(f, "rb") as fh:
            body = fh.read()
        url = "%s/deposit/depositions/%s/files" % (BASE, depid)
        boundary = "----rialint"
        pre = ("--%s\r\nContent-Disposition: form-data; name=\"name\"\r\n\r\n%s\r\n"
               "--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n"
               "Content-Type: %s\r\n\r\n") % (boundary, name, boundary, name, ctype)
        post = ("\r\n--%s--\r\n") % boundary
        payload = pre.encode() + body + post.encode()
        try:
            rr = _req(url, "POST", token, data=payload,
                      headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
            print("uploaded", name, rr.status)
        except urllib.error.HTTPError as e:
            print("upload failed", name, e.code, e.read().decode()[:300], file=sys.stderr); return 1
    try:
        pr = _req("%s/deposit/depositions/%s/actions/publish" % (BASE, depid), "POST", token)
        doi = json.loads(pr.read().decode())["metadata"]["doi"]
        print("PUBLISHED DOI:", doi)
        return 0
    except urllib.error.HTTPError as e:
        print("publish failed:", e.code, e.read().decode()[:400], file=sys.stderr); return 1


if __name__ == "__main__":
    raise SystemExit(main())
