"""ria-lint — read-only queries over the RIA L0 verified-anchor graph.

Graph source of truth:
  https://github.com/yimeng2026/materials-ria-audit/blob/main/registry/anchors.json

This package ships a mirror synced by CI. See `graph_meta()['source']` for the
current mirror provenance (sha256 + fetch timestamp). Verified/http_status/checked_at
fields on url/doi nodes are machine-set by `tools/recheck.py` in the upstream repo,
never hand-authored (generate-don't-author).
"""
__version__ = "0.6.0"

from .graph import resolve, find, list_nodes, graph_meta, verify_integrity
from .lint import audit, JUDGMENTS, NON_ANCHOR_JUDGMENTS, anchor_existence_check
from .receipt import build_receipt, verify_receipt, provenance_bundled, sha_obj, sha_array

__all__ = ["resolve", "find", "list_nodes", "graph_meta", "verify_integrity",
           "audit", "JUDGMENTS", "NON_ANCHOR_JUDGMENTS", "anchor_existence_check",
           "build_receipt", "verify_receipt", "provenance_bundled", "sha_obj", "sha_array",
           "__version__"]
