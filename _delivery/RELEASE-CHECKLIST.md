# PyPI 发布准备清单 · yimeng2026

盘点：yimeng2026 名下 **98 个仓库**，其中 **69 个活跃（非归档、非 fork）Python 仓库**。全量扫描根目录 `pyproject.toml` / `setup.py` / `setup.cfg`，确认 **5 个仓库**具备可发布条件（或可快速补齐）。

---

## 一、总表

| # | 仓库 | PyPI 包名 | 版本 | 构建后端 | deps | console_scripts | README | LICENSE | `python -m build` | `twine check dist/*` | PyPI 名称状态 | 远程 publish.yml | 本地改动状态 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | [ria-lint](https://github.com/yimeng2026/ria-lint) | `ria-lint` | 0.6.0 | setuptools.build_meta | 0 | ✅ `ria-lint` | ✅ | ✅ MIT | ✅ PASSED | ✅ PASSED | **已发布**（我们自己的，author=Yimeng）| ✅ 已有（OIDC） | 补了 PUBLISH.md 文档 |
| 2 | [ai-capsule](https://github.com/yimeng2026/ai-capsule) | `ai-capsule` | 1.0.0 | setuptools.build_meta | 0 | ✅ `capsule` | ✅ | ✅ MIT | ✅ PASSED | ✅ PASSED | **空闲** | ❌ | ✅ 已补 pyproject.toml + publish.yml + PUBLISH.md |
| 3 | [seam-audit](https://github.com/yimeng2026/seam-audit) | `seam-audit` | 0.2.0 | setuptools.build_meta | 0 | ✅ `seam-audit` | ✅ | ✅ MIT | ✅ PASSED | ✅ PASSED | **空闲** | ❌ | ✅ 已补 pyproject.toml + publish.yml + PUBLISH.md |
| 4 | [conformance-kit](https://github.com/yimeng2026/conformance-kit) | `conformance-kit` | 0.1.0 | setuptools.build_meta | 0 | ❌（只有 `python -m conformance.run`）| ✅ | ✅ MIT | ✅ PASSED | ✅ PASSED | **空闲** | ❌ | ✅ 已加 publish.yml + PUBLISH.md |
| 5 | [product-forge](https://github.com/yimeng2026/product-forge) | `product-forge` | 0.1.0 | setuptools.build_meta | 4（jsonschema, PyYAML, python-docx, Pillow）| ✅ `forge` | ✅ | ✅（MIT 待确认）| ✅ PASSED | ✅ PASSED | **❌ 阻塞**（PyPI 上 EdgarSocrates98 已发布 v0.2.5） | ❌ | 未改 |

---

## 二、已排除的仓库（全部 69 个活跃 Python 仓库）

### 不是可发布 Python 包（64 个）

| 类别 | 仓库 | 排除原因 |
|---|---|---|
| 门户/治理/数据仓 | garden-*（约 25 个）、petro-*（约 13 个）、garden-index、garden-registry、petro-index、petro-registry、yimeng2026 | 放数据、索引、状态，表体由脚本生成，不是可 import 的 Python 包 |
| 研究/验证项目 | sylva-*（6 个）、scale-origination-killtest、materials-ria-audit、flora-vcell-audit、drug-line、fyp109-map、observer-method-gardener（归档）、frontier-breakthrough（归档） | 单一研究主题，不构成通用 Python 产品 |
| 纯脚本/非单一包 | [ria-instruments](https://github.com/yimeng2026/ria-instruments)、[evidence-schema](https://github.com/yimeng2026/evidence-schema)、delivery-os、bloom-scores、scholar-ip-kit、score-universal-ir、onefact、ai-revit-refactored 等 | 脚本各自独立运行（无单一 __init__.py），或数据/规范仓为主 |
| pyproject.toml 只有 pytest 配置 | drug-line、fyp109-map | `[tool.pytest.ini_options]` 存在，但**没有** `[build-system]` 或 `[project]`，不构成打包配置 |
| 无任何打包文件 | 剩余 ~30 个 | 根目录无 pyproject.toml / setup.py / setup.cfg |

---

## 三、PyPI Pending Publisher 清单（需手动在 PyPI 上创建）

以下 3 个包首次发布，需要在 PyPI 项目页面 **Settings → Publishing → Manage trusted publishers** 添加 GitHub publisher：

| 字段 | ai-capsule | seam-audit | conformance-kit |
|---|---|---|---|
| PyPI Project Name | `ai-capsule` | `seam-audit` | `conformance-kit` |
| Owner | `yimeng2026` | `yimeng2026` | `yimeng2026` |
| Repository | `ai-capsule` | `seam-audit` | `conformance-kit` |
| Workflow name | `publish.yml` | `publish.yml` | `publish.yml` |
| Environment name | `pypi` | `pypi` | `pypi` |

> **ria-lint 的 pending publisher 已配置** — 它已在 PyPI 上发布过 v0.6.0，publish.yml 也已是标准 Trusted Publishing 模板，无需再配。

---

## 四、各仓改动详情（均在 `feat/pypi-trusted-publishing` 分支，未 push main）

### workspace 内 3 仓（本地分支 + commit 已就绪）

| 仓库 | commit | 新增文件 |
|---|---|---|
| ria-lint | `32fb857` | `PUBLISH.md`（文档化已有 Trusted Publishing 配置）|
| ai-capsule | `9fb5dbc` | `pyproject.toml`（新增）+ `.github/workflows/publish.yml`（新增）+ `PUBLISH.md`（新增）|
| seam-audit | `690c2e0` | `pyproject.toml`（新增）+ `.github/workflows/publish.yml`（新增）+ `PUBLISH.md`（新增）|

### 外部仓 conformance-kit（diff 已保存到 workspace）

| 仓库 | commit | 新增文件 | 交付位置 |
|---|---|---|---|
| conformance-kit | `30cf867` | `.github/workflows/publish.yml` + `PUBLISH.md` | `ria-lint-zfm9jgnc/_delivery/conformance-kit/` |

---

## 五、归属确认：conformance-kit 是独立仓库

> **2026-12-16 归属核实** — 有人怀疑 conformance-kit 是不是 ria-instruments 的一个子目录。查证如下：

| 项目 | 结果 |
|---|---|
| `gh api repos/yimeng2026/conformance-kit` | ✅ 存在，独立仓库，ID=1497932177 |
| 创建时间 | 2026-12-15（非常新，昨天刚建）|
| 最近 push | 2026-12-15，2 个 commit（"预注册 0001" + "实现三个域的符合性 kit"）|
| 默认分支 | `main` |
| 根目录结构 | `conformance/` 包目录 + `pyproject.toml` + `standards/` + `kits/` + `prereg/` + `docs/`（完整独立结构）|
| `gh api repos/yimeng2026/ria-instruments/contents/conformance` | ❌ 404 Not Found（ria-instruments 根目录**没有** conformance 子目录）|
| ria-instruments 本地 clone 内容 | 只有 `instruments/` 脚本目录，无 conformance |

**结论**：conformance-kit 是 **yimeng2026 下独立的 Python 仓库**，与 ria-instruments 没有物理包含关系。两者概念上同属审计/合规工具族，但代码完全分离。

- `conformance-kit` → `conformance/` 包（import 名 `conformance`），pyproject.toml、publish.yml 都应放在 `conformance-kit` 仓库根目录
- ria-instruments → 纯复算脚本族，不构成单一 importable 包，**不**是 PyPI 候选

**无需调整 pending publisher 表**——`Repository: conformance-kit` 这一行本来就是对的。工作流也不需要覆盖子目录，`actions/checkout@v4` + `python -m build` 从仓库根直接构建即可。

---

## 六、发布前还缺哪一步

| 仓库 | 还需要做的 | 阻塞项 |
|---|---|---|
| ria-lint | **无**（已就绪，等用户触发 release）| — |
| ai-capsule | ① 在 PyPI 上手动创建 pending publisher（五元组见第三节）<br>② push 分支到远程 → 打 tag → 创建 Release | 无 |
| seam-audit | 同上 | 无 |
| conformance-kit | ① 在 PyPI 上手动创建 pending publisher<br>② push 分支到远程 → 打 tag → 创建 Release<br>③ 可选：pyproject.toml 追加 `[project.scripts] conformance = "conformance.run:main"` 入口（当前只有 `python -m conformance.run`）| 无 |
| product-forge | **换包名**（`product-forge` 已被 EdgarSocrates98 占用 v0.2.5），然后才能继续配 publish.yml | **PyPI 名称阻塞** |

---

## 七、发布后校验（每个包）

发布后在干净 venv 里验证：

```bash
pip install <包名>
# 验证 CLI（如果有 console_scripts）
<CLI命令> --version
# 验证 import
python -c "import <import_name>; print(<import_name>.__version__)"
# 验证 PyPI API
curl -s https://pypi.org/pypi/<包名>/json | python3 -c "import sys,json; print(json.load(sys.stdin)['info']['version'])"
```

> 注意：本次未执行任何发布操作，也未往远程 push 分支。所有改动均在本地 `feat/pypi-trusted-publishing` 分支上。
