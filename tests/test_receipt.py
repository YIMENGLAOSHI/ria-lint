# -*- coding: utf-8 -*-
"""可复现回执: core 逐字节确定 + 篡改可检 + provenance 漂移可检。"""
import unittest
from ria_lint import receipt, audit


REC = {"id": "CASE-1", "product": "p", "release": {"claims_open": True, "license": None},
       "claims": [], "shadow_definition": {"present": True, "declared": False}}


class Receipt(unittest.TestCase):
    def _flags(self):
        return audit(REC)

    def test_deterministic_core(self):
        prov = {"anchors_sha256": "a" * 64, "criteria_sha256": "b" * 64, "node_count": 40}
        r1 = receipt.build_receipt(self._flags(), record_id="CASE-1", provenance=prov)
        r2 = receipt.build_receipt(self._flags(), record_id="CASE-1", provenance=prov)
        self.assertEqual(r1["core_sha256"], r2["core_sha256"])

    def test_verify_roundtrip(self):
        prov = {"anchors_sha256": "a" * 64, "criteria_sha256": "b" * 64}
        r = receipt.build_receipt(self._flags(), record_id="CASE-1", provenance=prov)
        self.assertTrue(receipt.verify_receipt(r)["ok"])

    def test_tamper_detected(self):
        prov = {"anchors_sha256": "a" * 64, "criteria_sha256": "b" * 64}
        r = receipt.build_receipt(self._flags(), record_id="CASE-1", provenance=prov)
        r["flags"].append({"judgment": "FAKE", "claim": "x", "detail": "y"})
        res = receipt.verify_receipt(r)
        self.assertFalse(res["ok"])
        self.assertTrue(any("RECEIPT TAMPER" in i for i in res["issues"]))

    def test_flag_order_irrelevant(self):
        prov = {"anchors_sha256": "a" * 64, "criteria_sha256": "b" * 64}
        f = self._flags()
        r1 = receipt.build_receipt(f, provenance=prov)
        r2 = receipt.build_receipt(list(reversed(f)), provenance=prov)
        self.assertEqual(r1["core_sha256"], r2["core_sha256"])

    def test_provenance_drift_detected(self):
        prov = {"anchors_sha256": "a" * 64, "criteria_sha256": "b" * 64}
        r = receipt.build_receipt(self._flags(), provenance=prov)
        # 当前图谱已变 → drift
        res = receipt.verify_receipt(r, recompute_provenance=lambda: {
            "anchors_sha256": "c" * 64, "criteria_sha256": "b" * 64})
        self.assertFalse(res["ok"])
        self.assertTrue(any("DRIFT anchors_sha256" in i for i in res["issues"]))

    def test_bundled_provenance_uses_real_mirrors(self):
        prov = receipt.provenance_bundled()
        self.assertEqual(len(prov["anchors_sha256"]), 64)
        self.assertGreaterEqual(prov["node_count"], 40)

    def test_sha_array_matches_graph_integrity(self):
        from ria_lint import graph
        data = graph._data()
        # sha_array 与镜像记录的 anchors_sha256 同算法 → 一致
        self.assertEqual(receipt.sha_array(data["anchors"]), data["anchors_sha256"])


if __name__ == "__main__":
    unittest.main()
