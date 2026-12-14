# -*- coding: utf-8 -*-
"""跨引擎契约锁定: ria_lint.lint 的输出必须与权威 materials-ria-audit/claims_check
的 selftest 期望逐案一致。任何一侧改行为 → 本测试失败 → 代码单一事实源得到保证。

这些记录是从 tools/claims_check.py 的 ANCHOR_* 逐字复制的; want 来自其 selftest()。
"""
import unittest
from ria_lint import lint

# 逐字复制自 materials-ria-audit/tools/claims_check.py (ANCHOR_* ) + selftest 期望
CASES = [
    ("matbench-disclosed (正控)", {
        "id": "MATBENCH-DECLARED", "product": "Matbench v0.1 classification (ROC-AUC=BA, disclosed)",
        "release": {"claims_open": True, "code_url": "https://github.com/materialsproject/matbench", "license": "BSD-3-Clause"},
        "evaluation": {"leakage_screening": {"declared": True}},
        "claims": [{"text": "分类榜以 ROC-AUC 排序", "headline": True}],
        "metric_flip": {"claimed_metric": "ROC-AUC", "actual_metric": "balanced_accuracy@0.5", "declared": True},
        "anchors": [{"kind": "url", "value": "matbench", "url": "https://github.com/materialsproject/matbench", "verified": True}],
    }, []),
    ("metricflip-undeclared", {
        "id": "MF-UNDECLARED", "product": "hypothetical-leaderboard",
        "release": {"claims_open": False},
        "claims": [{"text": "榜首按 ROC-AUC", "headline": True}],
        "metric_flip": {"claimed_metric": "ROC-AUC", "actual_metric": "balanced_accuracy@0.5", "declared": False},
    }, ["RIA-J-METRICFLIP"]),
    ("toe-shadow-def", {
        "id": "TOE-SHADOW", "product": "TOE-SYLVA (riemannZeta shadow def)",
        "release": {"claims_open": False},
        "claims": [{"text": "已形式化证明 RH 相关结论", "headline": True}],
        "shadow_definition": {"present": True, "declared": False, "note": "自定义 riemannZeta 遮蔽 Mathlib 权威定义"},
    }, ["RIA-J-SHADOWDEF"]),
    ("lk99-shadow-object", {
        "id": "LK99", "product": "LK-99 room-temperature superconductor claim",
        "release": {"claims_open": False},
        "claims": [{"text": "首个室温常压超导体（Tc≥400K）", "headline": True}],
        "shadow_definition": {"present": True, "declared": False,
                              "note": "超导证据可归因于 Cu2S 杂质相变, 结论只关于杂质替身"},
        "anchors": [{"kind": "url", "value": "arXiv claim", "url": "https://arxiv.org/abs/2307.12008", "verified": True}],
    }, ["RIA-J-SHADOWDEF"]),
]


class CrossEngineParity(unittest.TestCase):
    def test_parity_with_authoritative_engine(self):
        for name, rec, want in CASES:
            got = sorted({f["judgment"] for f in lint.audit(rec)})
            self.assertEqual(got, sorted(want), msg="parity broken on: " + name)

    def test_anchor_graph_parity_lk99_live(self):
        # LK-99 锚点 verified 缺省, 应回查 bundled 图谱确认存在 -> 不额外触发 ANCHOR
        rec = {
            "id": "LK99", "product": "LK-99", "release": {"claims_open": False},
            "claims": [],
            "shadow_definition": {"present": True, "declared": False},
            "anchors": [{"kind": "url", "value": "arXiv", "url": "https://arxiv.org/abs/2307.12008", "verified": None}],
        }
        got = sorted({f["judgment"] for f in lint.audit(rec)})
        self.assertEqual(got, ["RIA-J-SHADOWDEF"])  # ANCHOR 被图谱回查消解


if __name__ == "__main__":
    unittest.main()
