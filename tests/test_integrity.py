# -*- coding: utf-8 -*-
"""supply-chain integrity: 镜像内容必须哈希到其声称的 sha256; 篡改必须被抓到。"""
import unittest
import json
from ria_lint import graph


def _good_anchors_mirror():
    anchors = [
        {"id": "a", "kind": "url", "url": "https://x", "verified": True},
        {"id": "b", "kind": "doi", "doi": "10.1/2", "verified": True},
    ]
    return {"anchors": anchors, "anchors_sha256": graph._sha(anchors),
            "mirror_of": "materials-ria-audit/registry/anchors.json"}


def _good_criteria_mirror():
    payload = {"version": "0.1", "judgments": [{"id": "RIA-J-X"}]}
    return {"payload": payload, "criteria_sha256": graph._sha(payload)}


class Integrity(unittest.TestCase):
    def test_bundled_mirrors_pass(self):
        v = graph.verify_integrity()
        self.assertTrue(v["anchors_ok"], v["issues"])
        self.assertTrue(v["criteria_ok"])
        self.assertTrue(v["structural_ok"])
        self.assertTrue(v["ok"])
        self.assertGreaterEqual(v["node_count"], 40)
        self.assertEqual(v["judgment_count"], 11)

    def test_recorded_matches_actual(self):
        v = graph.verify_integrity()
        self.assertEqual(v["anchors_recorded"], v["anchors_actual"])
        self.assertEqual(v["criteria_recorded"], v["criteria_actual"])

    def test_tamper_detected(self):
        m = _good_anchors_mirror()
        m["anchors"][0]["verified"] = False  # 改内容, 不改 sha → 篡改
        v = graph.verify_integrity(data=m, crit=_good_criteria_mirror())
        self.assertFalse(v["anchors_ok"])
        self.assertFalse(v["ok"])
        self.assertTrue(any("ANCHOR INTEGRITY FAILURE" in i for i in v["issues"]))

    def test_criteria_tamper_detected(self):
        c = _good_criteria_mirror()
        c["payload"]["judgments"].append({"id": "RIa-J-FAKE"})
        v = graph.verify_integrity(data=_good_anchors_mirror(), crit=c)
        self.assertFalse(v["criteria_ok"])
        self.assertFalse(v["ok"])
        self.assertTrue(any("CRITERIA INTEGRITY FAILURE" in i for i in v["issues"]))

    def test_missing_sha_flagged(self):
        m = _good_anchors_mirror()
        del m["anchors_sha256"]
        v = graph.verify_integrity(data=m, crit=None)
        self.assertFalse(v["anchors_ok"])
        self.assertTrue(any("no anchors_sha256" in i for i in v["issues"]))

    def test_duplicate_ids_flagged(self):
        anchors = [{"id": "dup", "kind": "url", "url": "1"},
                   {"id": "dup", "kind": "url", "url": "2"}]
        m = {"anchors": anchors, "anchors_sha256": graph._sha(anchors)}
        v = graph.verify_integrity(data=m, crit=None)
        self.assertFalse(v["structural_ok"])
        self.assertTrue(any("duplicate" in i for i in v["issues"]))


class CliVerify(unittest.TestCase):
    def _run(self, argv):
        import contextlib, io
        from ria_lint import cli
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(argv)
        return rc, buf.getvalue()

    def test_verify_ok_exit0(self):
        rc, out = self._run(["verify"])
        self.assertEqual(rc, 0)
        self.assertIn("INTEGRITY VERIFIED", out)

    def test_verify_json(self):
        rc, out = self._run(["--json", "verify"])
        self.assertEqual(rc, 0)
        d = json.loads(out)
        self.assertTrue(d["ok"])


if __name__ == "__main__":
    unittest.main()
