# -*- coding: utf-8 -*-
"""锁定 ria-lint.lint 的判据行为 = 权威引擎语义（正控/负控对偶）。"""
import unittest
from ria_lint import lint


def J(rec):
    return sorted({f["judgment"] for f in lint.audit(rec)})


class LintBehavior(unittest.TestCase):
    def test_shadowdef_fires_when_undeclared(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False}, "claims": [],
               "shadow_definition": {"present": True, "declared": False}}
        self.assertIn("RIA-J-SHADOWDEF", J(rec))

    def test_shadowdef_declared_suppresses(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False}, "claims": [],
               "shadow_definition": {"present": True, "declared": True}}
        self.assertNotIn("RIA-J-SHADOWDEF", J(rec))

    def test_metricflip_undeclared_fires(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False}, "claims": [],
               "metric_flip": {"claimed_metric": "ROC-AUC", "actual_metric": "BalancedAccuracy", "declared": False}}
        self.assertIn("RIA-J-METRICFLIP", J(rec))

    def test_metricflip_equal_or_declared_passes(self):
        base = {"id": "x", "product": "p", "release": {"claims_open": False}, "claims": []}
        self.assertNotIn("RIA-J-METRICFLIP",
                         J({**base, "metric_flip": {"claimed_metric": "A", "actual_metric": "A"}}))
        self.assertNotIn("RIA-J-METRICFLIP",
                         J({**base, "metric_flip": {"claimed_metric": "A", "actual_metric": "B", "declared": True}}))

    def test_anchor_graph_confirms_ok(self):
        # verified 缺省 -> 回查 bundled 镜像; matbench url 图里 verified=true -> 不报
        rec = {"id": "x", "product": "p", "release": {"claims_open": False}, "claims": [],
               "anchors": [{"kind": "url", "value": "matbench",
                            "url": "https://github.com/materialsproject/matbench", "verified": None}]}
        self.assertNotIn("RIA-J-ANCHOR", J(rec))

    def test_anchor_false_fires(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False}, "claims": [],
               "anchors": [{"kind": "url", "value": "bad", "url": "http://x", "verified": False}]}
        self.assertIn("RIA-J-ANCHOR", J(rec))

    def test_headline_share_undeclared_fires(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False},
               "claims": [{"text": "SOTA", "headline": True,
                           "margin_ablation": {"avg_margin": 10,
                                               "ablations": [{"remove": "taskA", "margin": 2},
                                                             {"remove": "taskB", "margin": 9}]}}]}
        self.assertIn("RIA-J-HEADLINE", J(rec))

    def test_headline_declared_passes(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False},
               "claims": [{"text": "SOTA", "headline": True,
                           "margin_ablation": {"avg_margin": 10, "decomposition_declared_in_headline": True,
                                               "ablations": [{"remove": "taskA", "margin": 2}]}}]}
        self.assertNotIn("RIA-J-HEADLINE", J(rec))

    def test_benchleak(self):
        base = {"id": "x", "product": "p", "release": {"claims_open": False},
                "claims": [{"text": "avg 88", "headline": True,
                            "public_benchmark_avg": {"score": 88, "n_benchmarks": 3}}]}
        self.assertIn("RIA-J-BENCHLEAK", J(base))
        self.assertNotIn("RIA-J-BENCHLEAK",
                         J({**base, "evaluation": {"leakage_screening": {"declared": True}}}))

    def test_license(self):
        self.assertIn("RIA-J-LICENSE", J({"id": "x", "product": "p",
                                          "release": {"claims_open": True, "license": None}, "claims": []}))
        self.assertNotIn("RIA-J-LICENSE", J({"id": "x", "product": "p",
                                             "release": {"claims_open": True, "license": "MIT"}, "claims": []}))

    def test_endpoint(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False},
               "claims": [{"text": "beats doctors", "headline": True, "superior_to_humans": True,
                           "endpoint": {"type": "surrogate", "surrogate_declared": False}}]}
        self.assertIn("RIA-J-ENDPOINT", J(rec))

    def test_counterfactual(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False},
               "claims": [{"text": "twin control", "headline": False,
                           "synthetic_or_twin_control": True, "control_design_declared": False}]}
        self.assertIn("RIA-J-COUNTERFACTUAL", J(rec))

    def test_regstatus(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False}, "claims": [],
               "regulatory": {"claims_qualified": True, "status_declared": False}}
        self.assertIn("RIA-J-REGSTATUS", J(rec))

    def test_model_transparency(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False}, "claims": [],
               "model_transparency": {"model_drives_claim": True, "spec_reproducible": False, "third_party_check": False}}
        self.assertIn("RIA-J-MODELTRANSPARENCY", J(rec))

    def test_clean_record_no_flags(self):
        rec = {"id": "x", "product": "p", "release": {"claims_open": False}, "claims": []}
        self.assertEqual(lint.audit(rec), [])

    def test_anchor_resolver_injection(self):
        # 调用方注入自己的回查: verified=None 时由 resolver 决定
        rec = {"id": "x", "product": "p", "release": {"claims_open": False}, "claims": [],
               "anchors": [{"kind": "url", "value": "u", "url": "http://x", "verified": None}]}
        # resolver 说 False → 触发 ANCHOR 且标注"据 L0 图谱"
        flags = lint.audit(rec, anchor_resolver=lambda a: False)
        an = [f for f in flags if f["judgment"] == "RIA-J-ANCHOR"]
        self.assertEqual(len(an), 1)
        self.assertIn("据 L0 图谱", an[0]["detail"])
        # resolver 说 True → 不触发
        self.assertNotIn("RIA-J-ANCHOR", [f["judgment"] for f in
                                          lint.audit(rec, anchor_resolver=lambda a: True)])

    def test_non_anchor_judgments_count(self):
        self.assertEqual(len(lint.NON_ANCHOR_JUDGMENTS), 10)
        self.assertEqual(len(lint.JUDGMENTS), 11)

    # ---------------- RIA-J-WITHDRAWN ----------------
    def test_withdrawn_retracted_undeclared_fires(self):
        rec = {"id": "x", "product": "gate-induced polymer SC (Schön 2001)", "release": {"claims_open": False},
               "claims": [], "withdrawal": {"retracted": True, "disclosed": False,
                                           "notice_doi": "10.1038/nature01465", "reason": "Nature 2003 撤稿"}}
        self.assertIn("RIA-J-WITHDRAWN", [f["judgment"] for f in lint.audit(rec)])

    def test_withdrawn_retracted_disclosed_passes(self):
        rec = {"id": "x", "product": "Schön 2001", "release": {"claims_open": False},
               "claims": [], "withdrawal": {"retracted": True, "disclosed": True,
                                            "notice_doi": "10.1038/nature01465"}}
        self.assertNotIn("RIA-J-WITHDRAWN", [f["judgment"] for f in lint.audit(rec)])

    def test_withdrawn_not_retracted_passes(self):
        rec = {"id": "x", "product": "Cui 2019 protonation SC", "release": {"claims_open": False},
               "claims": [], "withdrawal": {"retracted": False}}
        self.assertNotIn("RIA-J-WITHDRAWN", [f["judgment"] for f in lint.audit(rec)])


if __name__ == "__main__":
    unittest.main()
