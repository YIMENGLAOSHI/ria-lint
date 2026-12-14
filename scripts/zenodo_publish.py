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


def _meta(version=None):
    ver = version or "0.3.0"
    try:
        from ria_lint import __version__ as v  # type: ignore
        if version is None:
            ver = v
    except Exception:
        pass
    title = "ria-lint — RIA L0 verified-anchor graph query tool & claim linter"
    desc = ("ria-lint: read-only CLI + Python API over the RIA L0 verified-anchor graph, "
            "plus a domain-agnostic deterministic criteria linter (10 judgments) for research-integrity "
            "claim records, and a self-verifying mirror integrity check (sha256 recomputation on the "
            "consumer). Anchors/criteria are machine-verified mirrors synced from the authoritative "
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


def _files(version=None):
    out = []
    if os.path.isdir(DIST):
        for f in sorted(os.listdir(DIST)):
            if f.endswith(".whl") or f.endswith(".tar.gz"):
                if version and version.lstrip("v") not in f:
                    continue
                out.append(os.path.join(DIST, f))
    return out


def _req(url, method="GET", token=None, data=None, headers=None):
    h = dict(headers or {})
    if token:
        h["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, method=method, headers=h,
                                 data=(json.dumps(data).encode() if isinstance(data, (dict, list)) else data))
    return urllib.request.urlopen(req, timeout=60)


def _retry(fn, tries=4, base=6):
    """网络抖动重试; 返回 fn() 结果, 耗尽则抛出最后一次异常。"""
    import time
    last = None
    for i in range(tries):
        try:
            return fn()
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = e
            if i < tries - 1:
                time.sleep(base * (i + 1))
    raise last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--version")
    ap.add_argument("--parent-recid", help="published recid of a prior version → create new version under same concept")
    ap.add_argument("--draft-id", help="operate on an existing draft deposition id (skip creation)")
    ns = ap.parse_args()
    meta = _meta(version=ns.version)
    ver = meta["metadata"]["version"]
    files = _files(version=ver)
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
        print("ERROR: dist/ 无匹配 %s 的 wheel/sdist; 先 python -m build" % ver, file=sys.stderr); return 2

    title = meta["metadata"]["title"]
    version = ver

    def _get(url):
        return json.loads(_retry(lambda: _req(url, "GET", token)).read().decode())

    def _post(url, **kw):
        return _retry(lambda: _req(url, "POST", token, **kw))

    def _put(url, body):
        return _retry(lambda: _req(url, "PUT", token, data=body,
                                   headers={"Content-Type": "application/json"}))

    depid = None
    if ns.draft_id:
        depid = ns.draft_id
        print("operating on existing draft:", depid)
        _put("%s/deposit/depositions/%s" % (BASE, depid), meta)
    elif ns.parent_recid:
        # 在同 concept 下创建新版本(继承 concept DOI); 新版 Zenodo 用 actions/newversion
        try:
            dep = json.loads(_post("%s/deposit/depositions/%s/actions/newversion" % (BASE, ns.parent_recid)).read().decode())
            depid = dep["id"]
            print("created new version under parent", ns.parent_recid, "-> draft", depid)
            _put("%s/deposit/depositions/%s" % (BASE, depid), meta)
        except urllib.error.HTTPError as e:
            print("versions failed:", e.code, e.read().decode()[:300], file=sys.stderr); return 1
    else:
        # 幂等: 先看是否已有同 title/version 的 draft 可复用, 避免重试造成重复 deposition
        try:
            deps = _get(BASE + "/deposit/depositions?size=100")
            for d in deps:
                md = d.get("metadata", {})
                if md.get("title") == title and md.get("version") == version and d.get("state") != "published":
                    depid = d["id"]; break
        except Exception as e:
            print("list depositions failed (will create):", e, file=sys.stderr)
        if depid:
            print("reusing existing draft deposition:", depid)
        else:
            dep = json.loads(_post(BASE + "/deposit/depositions",
                                   data=meta, headers={"Content-Type": "application/json"}).read().decode())
            depid = dep["id"]
            print("deposition:", depid, "draft link:", dep.get("links", {}).get("html"))

    # 已上传文件(按名)跳过
    have = set()
    try:
        fl = _get("%s/deposit/depositions/%s/files" % (BASE, depid))
        have = {f.get("filename") for f in fl}
    except Exception as e:
        print("listing files failed (will attempt all):", e, file=sys.stderr)

    for f in files:
        name = os.path.basename(f)
        if name in have:
            print("already uploaded:", name); continue
        ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        body = open(f, "rb").read()
        boundary = "----rialint"
        pre = ("--%s\r\nContent-Disposition: form-data; name=\"name\"\r\n\r\n%s\r\n"
               "--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n"
               "Content-Type: %s\r\n\r\n") % (boundary, name, boundary, name, ctype)
        post = ("\r\n--%s--\r\n") % boundary
        payload = pre.encode() + body + post.encode()
        try:
            rr = _post("%s/deposit/depositions/%s/files" % (BASE, depid), data=payload,
                       headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
            print("uploaded", name, rr.status)
        except urllib.error.HTTPError as e:
            print("upload failed", name, e.code, e.read().decode()[:300], file=sys.stderr); return 1

    # publish 幂等: 若已 published 直接取 DOI
    try:
        pr = _post("%s/deposit/depositions/%s/actions/publish" % (BASE, depid))
        doi = json.loads(pr.read().decode())["metadata"]["doi"]
        print("PUBLISHED DOI:", doi)
    except urllib.error.HTTPError as e:
        bodytxt = e.read().decode()[:400]
        if e.code == 409 and "already public" in bodytxt.lower():
            print("already published; fetching DOI")
            rec = _get(BASE + "/deposit/depositions/%s" % depid)
            print("PUBLISHED DOI:", rec["metadata"].get("doi"))
        else:
            print("publish failed:", e.code, bodytxt, file=sys.stderr); return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
