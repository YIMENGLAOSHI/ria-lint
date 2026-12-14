# -*- coding: utf-8 -*-
import unittest
from ria_lint import graph


class GraphApi(unittest.TestCase):
    def test_resolve_by_url(self):
        n = graph.resolve(url="https://arxiv.org/abs/2307.12008")
        self.assertIsNotNone(n)
        self.assertEqual(n["id"], "lk99-claim-arxiv")
        self.assertTrue(n["verified"])

    def test_resolve_by_doi(self):
        n = graph.resolve(doi="10.48550/arXiv.2605.12832")
        self.assertIsNotNone(n)
        self.assertEqual(n["id"], "procova-arxiv-doi")

    def test_resolve_miss(self):
        self.assertIsNone(graph.resolve(url="https://nonexistent.example/zzz"))
        self.assertIsNone(graph.resolve(doi="10.0/does-not-exist"))

    def test_find_matbench(self):
        hits = graph.find("matbench")
        self.assertGreaterEqual(len(hits), 3)

    def test_find_by_group(self):
        hits = graph.find("TOE-SYLVA")
        self.assertTrue(any(h["group"] == "TOE-SYLVA" for h in hits))

    def test_list_filter(self):
        self.assertGreaterEqual(len(graph.list_nodes()), 20)
        self.assertGreaterEqual(len(graph.list_nodes(kind="url")), 10)
        self.assertGreaterEqual(len(graph.list_nodes(group="LK-99")), 2)

    def test_graph_meta_shape(self):
        m = graph.graph_meta()
        self.assertIn("node_count", m)
        self.assertGreaterEqual(m["node_count"], 20)
        self.assertEqual(len(m["anchors_sha256"]), 64)
        self.assertTrue(m["mirror_of"].endswith("anchors.json"))
        self.assertIn("materials-ria-audit", m["mirror_of"])

    def test_generate_dont_author(self):
        # 权威镜像中 url/doi 节点的 verified 字段仅由上游工具写入; 允许 true 或 null(不可达), 不接受 false(会显示为 dead, 触发 recheck issue)
        for a in graph.list_nodes():
            if a.get("kind") in ("url", "doi"):
                self.assertIn(a.get("verified"), (True, None), msg=a["id"])

    def test_nodes_are_copies_not_live_refs(self):
        # 修改返回值不应影响后续查询
        a = graph.list_nodes()[0]
        a["__mutated__"] = True
        b = graph.list_nodes()[0]
        self.assertNotIn("__mutated__", b)


if __name__ == "__main__":
    unittest.main()
