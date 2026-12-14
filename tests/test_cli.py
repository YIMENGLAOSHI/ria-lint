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


if __name__ == "__main__":
    unittest.main()
