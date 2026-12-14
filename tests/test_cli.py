# -*- coding: utf-8 -*-
import contextlib
import io
import json
import unittest

from ria_lint import cli


def run_cli(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cli.main(argv)
    return rc, buf.getvalue()


class CliBehavior(unittest.TestCase):
    def test_resolve_url_exit0(self):
        rc, out = run_cli(["resolve", "https://arxiv.org/abs/2307.12008"])
        self.assertEqual(rc, 0)
        self.assertIn("lk99-claim-arxiv", out)
        self.assertIn("conclusion", out)

    def test_resolve_bare_doi_exit0(self):
        rc, _ = run_cli(["resolve", "10.48550/arXiv.2605.12832"])
        self.assertEqual(rc, 0)

    def test_resolve_doi_prefixed(self):
        rc, _ = run_cli(["resolve", "doi:10.48550/arXiv.2605.12832"])
        self.assertEqual(rc, 0)

    def test_resolve_doi_org_url(self):
        rc, _ = run_cli(["resolve", "https://doi.org/10.48550/arXiv.2605.12832"])
        self.assertEqual(rc, 0)

    def test_resolve_miss_exit3(self):
        rc, out = run_cli(["resolve", "https://nonexistent.example/zzz"])
        self.assertEqual(rc, 3)
        self.assertIn("NOT_IN_GRAPH", out)

    def test_find_miss_exit3(self):
        rc, _ = run_cli(["find", "zzzzqqq-no-such-thing"])
        self.assertEqual(rc, 3)

    def test_json_mode_resolve(self):
        rc, out = run_cli(["--json", "resolve", "https://arxiv.org/abs/2307.12008"])
        self.assertEqual(rc, 0)
        d = json.loads(out)
        self.assertEqual(d["id"], "lk99-claim-arxiv")
        self.assertTrue(d["verified"])

    def test_json_mode_resolve_miss_null(self):
        rc, out = run_cli(["--json", "resolve", "https://nonexistent.example/zzz"])
        self.assertEqual(rc, 3)
        self.assertEqual(json.loads(out), None)

    def test_json_mode_find(self):
        rc, out = run_cli(["--json", "find", "matbench"])
        self.assertEqual(rc, 0)
        arr = json.loads(out)
        self.assertIsInstance(arr, list)
        self.assertGreaterEqual(len(arr), 3)

    def test_list_all(self):
        rc, out = run_cli(["list"])
        self.assertEqual(rc, 0)
        self.assertIn("nodes --", out)

    def test_list_by_kind(self):
        rc, out = run_cli(["--json", "list", "--kind", "doi"])
        self.assertEqual(rc, 0)
        arr = json.loads(out)
        self.assertTrue(arr)
        self.assertTrue(all(a["kind"] == "doi" for a in arr))

    def test_meta_json(self):
        rc, out = run_cli(["--json", "meta"])
        self.assertEqual(rc, 0)
        m = json.loads(out)
        for k in ("version", "node_count", "anchors_sha256", "mirror_of", "source"):
            self.assertIn(k, m)

    def test_criteria_lists_judgments(self):
        rc, out = run_cli(["--json", "criteria"])
        self.assertEqual(rc, 0)
        arr = json.loads(out)
        self.assertGreaterEqual(len(arr), 10)
        self.assertTrue(all("id" in j for j in arr))

    def test_lint_clean_file_exit0(self, ):
        import tempfile, os, json as _json
        d = tempfile.mkdtemp()
        p = os.path.join(d, "clean.json")
        _json.dump({"id": "c", "product": "p", "release": {"claims_open": False}, "claims": []},
                   open(p, "w", encoding="utf-8"))
        rc, out = run_cli(["lint", p])
        self.assertEqual(rc, 0)

    def test_lint_dirty_file_exit1(self):
        import tempfile, os, json as _json
        d = tempfile.mkdtemp()
        p = os.path.join(d, "dirty.json")
        _json.dump({"id": "c", "product": "p", "release": {"claims_open": True, "license": None},
                    "claims": [], "shadow_definition": {"present": True, "declared": False}},
                   open(p, "w", encoding="utf-8"))
        rc, out = run_cli(["--json", "lint", p])
        self.assertEqual(rc, 1)
        res = _json.loads(out)
        flags = res[p]["flags"]
        self.assertEqual(sorted(f["judgment"] for f in flags),
                         ["RIA-J-LICENSE", "RIA-J-SHADOWDEF"])

    def test_lint_receipt_then_verify_roundtrip(self):
        import tempfile, os, json as _json
        d = tempfile.mkdtemp()
        p = os.path.join(d, "r.json")
        _json.dump({"id": "REC1", "product": "p", "release": {"claims_open": False},
                    "claims": [], "shadow_definition": {"present": True, "declared": False}},
                   open(p, "w", encoding="utf-8"))
        rc, out = run_cli(["--json", "lint", "--receipt", p])
        self.assertEqual(rc, 1)  # has a flag
        r = _json.loads(out)[p]["receipt"]
        self.assertEqual(len(r["core_sha256"]), 64)
        self.assertEqual(r["judgments_applied"], ["RIA-J-SHADOWDEF"])
        # write & verify-receipt round trip
        rp = os.path.join(d, "out.json")
        _json.dump({p: {"id": "REC1", "receipt": r}}, open(rp, "w", encoding="utf-8"))
        rc2, out2 = run_cli(["--json", "verify-receipt", rp])
        self.assertEqual(rc2, 0)
        self.assertTrue(_json.loads(out2)["ok"])


if __name__ == "__main__":
    unittest.main()
