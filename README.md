# ria-lint

> [!NOTE]
> **📌 仓库状态** · 🟢 活跃 · `Python` · 最近推送 2026-12-24 · 提交历史见 [commits](https://github.com/YIMENGLAOSHI/ria-lint/commits/main) · **审计工具族**
> 🏠 [账户主页](https://github.com/YIMENGLAOSHI) ｜ 🗂 [全目录 garden-index](https://github.com/YIMENGLAOSHI/garden-index) ｜ 📜 [运营登记 garden-registry](https://github.com/YIMENGLAOSHI/garden-registry)

Read-only CLI + Python API over the **RIA L0 verified-anchor graph**.

The L0 graph is a machine-verified registry of DOI/URL/metric/commit/finding anchors
used by research-integrity audit tooling. Each `url`/`doi` node carries `verified`,
`http_status`, `checked_at` filled by `tools/recheck.py` in the authoritative repo
(monthly live re-verification), never hand-authored — *generate-don't-author*.

Authoritative graph: [YIMENGLAOSHI/materials-ria-audit](https://github.com/YIMENGLAOSHI/materials-ria-audit/blob/main/registry/anchors.json)
This package ships a mirror synced weekly by CI, with provenance (source + sha256 + timestamp).

## Install

```
pip install ria-lint
```

Version: **本仓版本 0.6.0 / PyPI 最新 0.6.0**（以 `pyproject.toml` 为准，两处当前一致）。
Available on PyPI from v0.4.0 onward. No runtime dependencies; Python 3.9+; standard library only.

For a specific version pin (recommended for reproducible audits):

```
pip install "ria-lint==0.6.0"
```

Future versions are published automatically by `.github/workflows/publish.yml` (PyPI Trusted
Publishing / OIDC) whenever a GitHub release is cut.


## CLI

```
ria-lint resolve <URL or DOI>      # exact match; 200/verified → exit 0, miss → exit 3
ria-lint find <QUERY>              # substring across value/url/doi/id/group/conclusion/source
ria-lint list [--group G] [--kind K]
ria-lint meta                      # mirror provenance (sha256, node_count, source, mirrored_at)
ria-lint verify                    # recompute mirror sha256 & check integrity (offline; exit 1 on tamper)
ria-lint lint FILE...             # run 10 deterministic judgments on claim-record JSON (exit 1 if any flag)
ria-lint lint --receipt FILE...   # wrap flags in a reproducible audit receipt (content-hashed provenance)
ria-lint verify-receipt FILE      # recompute receipt core hash & check for graph/criteria drift
ria-lint criteria                  # list bundled judgment specs (source/sha256/count)
```

## Reproducible audit receipts

`lint --receipt` emits a deterministic core (sorted flags + engine version + graph/criteria
sha256 + node/judgment counts) hashed to `core_sha256`. Anyone with the same claim record,
anchor graph and criteria version can byte-reproduce the same hash — so a finding can be cited
as *"flags X under receipt `core_sha256=abc…` (anchors=… criteria=…)"* rather than a bare
assertion. `verify-receipt` recomputes the hash and additionally flags **drift** if the
bundled graph/criteria no longer match the receipt's provenance.

```
$ ria-lint --json lint --receipt claim.json
{"claim.json": {"id": "CLAIM-LK99-2023", "receipt": {
   "flags": [{"judgment": "RIA-J-SHADOWDEF", ...}], "flag_count": 1,
   "engine": "ria-lint", "engine_version": "0.6.0",
   "judgments_applied": ["RIA-J-SHADOWDEF"],
   "provenance": {"anchors_sha256": "982bef91...", "criteria_sha256": "c7ef6f5b...", "node_count": 40},
   "core_sha256": "dcc9d180..."}}}
```

Python API: `ria_lint.build_receipt(flags, record_id=..., provenance=...)` /
`ria_lint.verify_receipt(receipt, recompute_provenance=ria_lint.provenance_bundled)`.
Callers (materials-ria-audit, evidence-schema) inject their own graph provenance so the receipt
reflects the **authoritative** mirrors.


Global flag `--json` for machine-readable output:

```
$ ria-lint --json resolve 10.48550/arXiv.2605.12832
{"id": "procova-arxiv-doi", "group": "PROCOVA", "kind": "doi", "doi": "10.48550/arXiv.2605.12832", ..., "verified": true, "http_status": 200, "checked_at": "2026-12-14T13:19:37", ...}

$ ria-lint --json list --kind url
[ ... 13 nodes ... ]

$ ria-lint lint claim.json          # 10 条判据跑在主张记录上
[CLAIM-KAIROS-PROPHET-2026] flags=3
  RIA-J-BENCHLEAK  公开基准均分作标题，未声明训练×测试重叠筛查
  RIA-J-LICENSE    宣称开源但 license 缺失
  RIA-J-MODELTRANSPARENCY  专有模型驱动有效性主张，无可复算规格/第三方核查
```

Accepted forms for `resolve`:
- `https://arxiv.org/abs/2307.12008` (url)
- `10.48550/arXiv.2605.12832` (bare DOI)
- `doi:10.48550/arXiv.2605.12832`
- `https://doi.org/10.48550/arXiv.2605.12832`

## Python API

```python
import ria_lint

ria_lint.resolve(url="https://arxiv.org/abs/2307.12008")   # dict or None
ria_lint.resolve(doi="10.1088/1361-6668/ad2b78")           # dict or None
ria_lint.find("LK-99")                                      # list of dicts
ria_lint.list_nodes(group="Matbench", kind="url")          # filtered
ria_lint.graph_meta()
# {'version': '0.2', 'schema_version': '0.3',
#  'node_count': 40, 'anchors_sha256': '982bef91...',
#  'mirrored_at': '2026-12-14T...',
#  'mirror_of': 'materials-ria-audit/registry/anchors.json',
#  'source': 'https://raw.githubusercontent.com/...',
#  'recheck_policy': '...'}

ria_lint.audit(record)      # run the 10 deterministic judgments on a claim-record dict
# -> [{"judgment": "RIA-J-SHADOWDEF", "claim": ..., "detail": ..., "action": ...}, ...]

v = ria_lint.verify_integrity()   # recompute sha256 over bundled mirrors vs recorded provenance
# v['ok'] True → mirrors untampered; v['anchors_ok']/v['criteria_ok']/v['structural_ok']
```

## Supply-chain integrity (self-verifying)

`verify` / `verify_integrity()` recomputes the sha256 over the bundled `anchors.json` and
`criteria.json` payloads and compares to the hashes recorded at sync time. This makes the
*generate-don't-author* property **machine-checkable at the consumer**: if a mirror is
tampered with, hand-edited, or truncated after sync (so its content no longer hashes to the
sha256 it claims), `ria-lint verify` exits non-zero instead of silently serving misattributed
data. Fully offline. CI runs `verify` on every build.

Returned dicts are copies — safe to mutate locally, no state leak.

## Node kinds

| kind | meaning | verified set by |
|---|---|---|
| `url` | HTTP(S) anchor | upstream `url_verify.py` / `recheck.py` — HTTP probe (2xx/3xx/401/403→true, 404/410→false, else null) |
| `doi` | resolver-checked DOI | upstream `url_verify.py` via `https://doi.org/<doi>` |
| `metric` | numeric claim re-derived locally | recorded `verification_method` (SHA256, recount script) |
| `axiom` | named axiom from a formalization corpus | verbatim source read |
| `commit` | git commit / content hash | SHA256 of manifest / git blob |
| `finding` | downstream audit conclusion | deterministic criteria (e.g. `claims_check.py`) |

## Semantics and boundaries

- **Read-only.** No writes; the mirror is generated by `scripts/sync_anchor.py`.
- **Offline.** Queries never touch the network. Freshness is bounded by upstream `recheck_policy` (url/doi ≈ 180 days) and `mirrored_at`.
- **Stale ≠ dead.** A node past `recheck_after` is *stale*, not *dead*. Use upstream `tools/recheck.py` or watch the `anchor-drift` issue label in `materials-ria-audit` for authoritative state.
- **No claims about research correctness.** This tool confirms anchor existence + verification provenance; it does not certify any claim's scientific validity.

## Sync mechanism

`scripts/sync_anchor.py`:
- `--check` — fetch upstream, compare sha256 of the `anchors` array AND the `criteria` payload (sorted-key canonicalization); exit 3 on drift, 2 on network failure, 0 on match.
- default — refresh `src/ria_lint/_data/anchors.json` and `criteria.json`, stamping `mirrored_at` / `anchors_sha256` / `criteria_sha256`.

Weekly CI (`.github/workflows/sync-anchor.yml`) opens a PR on drift.

## Testing

```
pip install -e .
python -m pytest tests -q
```

Matrix CI on Python 3.10 / 3.11 / 3.12 (package targets 3.9+, stdlib only).

## Citation

```
Yimeng. (2026). ria-lint — RIA L0 verified-anchor graph query tool & claim linter
(v0.4.0). Zenodo. https://doi.org/10.5281/zenodo.25180762
```

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25180762.svg)](https://doi.org/10.5281/zenodo.25180762)

_Concept DOI `10.5281/zenodo.25180762` always resolves to the latest release_
(v0.4.0 → `10.5281/zenodo.25183345`; v0.2.0 → `10.5281/zenodo.25180763`).


## License

MIT.
