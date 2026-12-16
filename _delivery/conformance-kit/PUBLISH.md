# PyPI 发布说明

本项目通过 **GitHub Actions OIDC（Trusted Publishing）** 发布到 PyPI，仓库中**不存储任何 API token 或密码**。

## 发布触发

`.github/workflows/publish.yml` 在两种情况下触发：
1. GitHub Release 标记为 `published`
2. 在 Actions 页面手动 `workflow_dispatch` 运行

## PyPI 侧配置（一次性）

PyPI 项目页面 → **Settings** → **Publishing** → **Manage trusted publishers** → 添加 GitHub publisher：

| 字段 | 值 |
|---|---|
| PyPI Project Name | `conformance-kit` |
| Owner | `yimeng2026` |
| Repository | `conformance-kit` |
| Workflow name | `publish.yml` |
| Environment name | `pypi` |

配置完成后，首次发布只需打 tag → 创建 Release → 等 Actions 跑完即可。

## 本地构建验证

```bash
python -m build
twine check dist/*
```

（已在干净 venv 验证：tar.gz 和 wheel 均通过。）

## 注：当前无 console_scripts 入口

本项目当前只有 `python -m conformance.run` 形式的 CLI，pyproject.toml 中未配置 `[project.scripts]`。如需 `conformance` 命令入口，可追加：

```toml
[project.scripts]
conformance = "conformance.run:main"
```
