"""receipt.py — 可复现审计回执（deterministic audit receipt）。

把一次审计的结果 + 其"运行语境"固化成一份带内容哈希的回执：任何人拿着记录 + 同一
图谱/判据版本，都能重新跑出**逐字节一致**的 core（不含时间戳），从而核验结论确由这套
已验证锚点/判据得出，而非口头声称。时间戳放在 core 之外，不破坏可复现性。

generate-don't-author 的延伸: 回执把"依据什么"也哈希进去 → 结论可被第三方重算核验。
"""
from __future__ import annotations

import hashlib
import json

from . import __version__


def sha_obj(obj):
    """与全仓一致的规范化 sha256（sort_keys, 紧凑分隔符, UTF-8）。"""
    blob = json.dumps(obj, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def sha_array(arr):
    """对节点/判据数组取 sha256（与 sync 脚本 payload_sha 同算法, sort_keys=True）。"""
    blob = json.dumps(arr, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _sorted_flags(flags):
    return sorted(flags, key=lambda f: (str(f.get("judgment", "")),
                                        str(f.get("claim", "")),
                                        str(f.get("detail", ""))))


def provenance_bundled():
    """默认 provenance：从本包 bundled 镜像取图谱/判据 sha256（与 verify_integrity 一致）。"""
    from . import graph as G
    v = G.verify_integrity()
    return {
        "anchors_sha256": v["anchors_actual"],
        "criteria_sha256": v["criteria_actual"],
        "node_count": v["node_count"],
        "judgment_count": v["judgment_count"],
        "source": "ria-lint bundled mirror",
    }


def build_receipt(flags, *, record_id=None, product=None, provenance=None,
                  judgments_applied=None):
    """构造确定性回执 core + core_sha256。

    flags: audit() 返回的缺陷列表；调用方决定用哪个引擎(materials 注入本仓图谱、
    evidence 追加 2 条模型专属判据)，本函数只负责可复现固化。
    """
    core = {
        "record_id": record_id,
        "product": product,
        "flag_count": len(flags),
        "flags": _sorted_flags(flags),
        "engine": "ria-lint",
        "engine_version": __version__,
        "judgments_applied": sorted(judgments_applied or []),
        "provenance": provenance if provenance is not None else provenance_bundled(),
    }
    return {**core, "core_sha256": sha_obj(core)}


def verify_receipt(receipt, *, recompute_provenance=None):
    """重算 core_sha256 并核对；可选再核对 provenance 与当前镜像是否一致。

    recompute_provenance: 若给定 callable()→dict，则把回执内 provenance 与之比对，
    检出"图谱/判据已漂移"的情况。
    """
    if not isinstance(receipt, dict) or "core_sha256" not in receipt:
        return {"ok": False, "error": "not a receipt object", "issues": ["missing core_sha256"]}
    claimed = receipt["core_sha256"]
    core = {k: v for k, v in receipt.items() if k != "core_sha256"}
    actual = sha_obj(core)
    issues = []
    if actual != claimed:
        issues.append("RECEIPT TAMPER: content hashes to %s, receipt claims %s"
                      % (actual[:12], claimed[:12]))
    if recompute_provenance is not None:
        cur = recompute_provenance()
        rec_prov = receipt.get("provenance") or {}
        for key in ("anchors_sha256", "criteria_sha256"):
            if cur.get(key) and rec_prov.get(key) and cur[key] != rec_prov[key]:
                issues.append("DRIFT %s: receipt=%s current=%s"
                              % (key, str(rec_prov[key])[:12], str(cur[key])[:12]))
    return {"ok": not issues, "expected": claimed, "actual": actual, "issues": issues}
