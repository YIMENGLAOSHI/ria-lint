"""lint.py — 领域无关的确定性主张判据引擎（零依赖，Python 3.9+ 标准库）。

对"主张记录"(claim record JSON) 跑 10 条确定性判据，返回缺陷 flag 列表。
判据定义(spec)与权威源单点对齐：bundled `_data/criteria.json`（sync 自
materials-ria-audit/registry/criteria.json，见 scripts/sync_anchor.py）。
ANCHOR 判据回查本包 bundled 的 L0 图谱镜像 `_data/anchors.json`（同一节点核验态）。

只判"披露 / 主张-证据一致性"，不判科学效果真伪；不联网。
"""
from __future__ import annotations

from . import graph

HEADLINE_SHARE_THRESHOLD = 0.5


def _iter(obj, key):
    cur = obj
    for k in key.split("."):
        if not isinstance(cur, dict):
            return None
        cur = cur.get(k)
    return cur


def _graph_status(a):
    """L0 图谱回查（bundled 镜像）：verified 为空时用节点核验态。"""
    g = graph.resolve(url=a.get("url"), doi=a.get("doi"))
    return g.get("verified") if g else None


def anchor_existence_check(r, resolver=None):
    resolver = resolver or _graph_status
    out = []
    for a in r.get("anchors", []):
        v = a.get("verified")
        via_graph = False
        if v is None:
            v = resolver(a)
            via_graph = v is not None
        if v is False:
            out.append({"judgment": "RIA-J-ANCHOR", "claim": a.get("kind", "anchor"),
                        "detail": "锚点不存在或核验失败：%s%s"
                                  % (a.get("value"), "（据 L0 图谱）" if via_graph else ""),
                        "action": "修正引用或降级主张"})
    return out


def headline_decomposition(r):
    out = []
    for c in r.get("claims", []):
        ma = c.get("margin_ablation")
        if not ma or not ma.get("avg_margin"):
            continue
        base = ma["avg_margin"]
        for ab in ma.get("ablations", []):
            m2 = ab.get("margin")
            if m2 is None:
                continue
            share = 1.0 - (m2 / base)
            if share > HEADLINE_SHARE_THRESHOLD and not ma.get("decomposition_declared_in_headline", False):
                out.append({"judgment": "RIA-J-HEADLINE", "claim": c.get("text", "")[:80],
                            "detail": "剔除[%s]后领先 %s→%s（单任务组贡献 %.0f%%），标题仅报均值未分解"
                                      % (ab.get("remove"), base, m2, share * 100),
                            "action": "headline 必须并列分解数字"})
            break
    return out


def benchmark_leakage_check(r):
    out = []
    declared = _iter(r, "evaluation.leakage_screening.declared")
    for c in r.get("claims", []):
        avg = c.get("public_benchmark_avg")
        if c.get("headline") and avg and declared is not True:
            out.append({"judgment": "RIA-J-BENCHLEAK", "claim": c.get("text", "")[:80],
                        "detail": "公开基准均分 %s（%s 项）作标题，未声明训练×测试重叠筛查"
                                  % (avg.get("score"), avg.get("n_benchmarks")),
                        "action": "headline 标注 overlap-screening-undeclared；或补筛查证据"})
    return out


def endpoint_surrogate(r):
    out = []
    for c in r.get("claims", []):
        if not c.get("headline") or not c.get("superior_to_humans"):
            continue
        ep = c.get("endpoint") or {}
        if ep.get("type") == "surrogate" and not ep.get("surrogate_declared", False):
            out.append({"judgment": "RIA-J-ENDPOINT", "claim": c.get("text", "")[:80],
                        "detail": "标题主张达标/胜人，测量终点为替代终点（%s）而非确证结局，未声明"
                                  % (ep.get("measure") or "未注明"),
                        "action": "标题并列声明终点为替代测量（surrogate），补确证证据后升级"})
    return out


def license_completeness(r):
    rel = r.get("release") or {}
    claims_open = rel.get("claims_open", bool(rel.get("weights_url") or rel.get("code_url")))
    if claims_open and not str(rel.get("license") or "").strip():
        return [{"judgment": "RIA-J-LICENSE", "claim": r.get("product", ""),
                 "detail": "宣称开源但 license 缺失", "action": "补 license 登记与文件"}]
    return []


def counterfactual_control_disclosure(r):
    out = []
    for c in r.get("claims", []):
        if c.get("synthetic_or_twin_control") and not c.get("control_design_declared", False):
            out.append({"judgment": "RIA-J-COUNTERFACTUAL", "claim": c.get("text", "")[:80],
                        "detail": "以数字孪生/合成对照充当或缩减对照臂，未声明是否保留随机对照/是否仅协变量校正",
                        "action": "并列声明对照设计与可比性依据；否则降级 counterfactual-control-undeclared"})
    return out


def regulatory_status_precision(r):
    reg = r.get("regulatory") or {}
    if reg.get("claims_qualified") and not reg.get("status_declared", False):
        return [{"judgment": "RIA-J-REGSTATUS", "claim": r.get("product", ""),
                 "detail": "宣称监管认可/对齐但未标注精确状态（实际：%s）" % (reg.get("actual_status") or "未注明"),
                 "action": "区分 final/draft/self-reported-covered 逐条标注"}]
    return []


def model_transparency(r):
    mt = r.get("model_transparency") or {}
    if mt.get("model_drives_claim") and not (mt.get("spec_reproducible") or mt.get("third_party_check")):
        return [{"judgment": "RIA-J-MODELTRANSPARENCY", "claim": r.get("product", ""),
                 "detail": "专有模型驱动有效性/监管主张，但无可独立复算规格、亦无第三方核查路径",
                 "action": "公开规格/权重或提供第三方重算；否则不得升级为 machine_checked"}]
    return []


def shadow_definition(r):
    sd = r.get("shadow_definition") or {}
    if sd.get("present") and not sd.get("declared", False):
        return [{"judgment": "RIA-J-SHADOWDEF", "claim": r.get("product", ""),
                 "detail": "结论关于替身对象/定义（%s），与声称对象不同但未声明 → 结论只关于替身"
                           % (sd.get("note") or "未注明"),
                 "action": "改用权威定义/对象，或在标题显式声明'关于替身对象'"}]
    return []


def metric_flip(r):
    mf = r.get("metric_flip") or {}
    claimed, actual = mf.get("claimed_metric"), mf.get("actual_metric")
    if claimed and actual and claimed != actual and not mf.get("declared", False):
        return [{"judgment": "RIA-J-METRICFLIP", "claim": r.get("product", ""),
                 "detail": "标称指标 '%s' 实算为 '%s'（替身指标），未声明 → 排序/结论只关于替身量"
                           % (claimed, actual),
                 "action": "改用真指标或显式声明口径；已披露但未重算历史 → 记 residual gap"}]
    return []


def withdrawal(r):
    """RIA-J-WITHDRAWN：结论所依据的一手来源已被正式撤稿/下架(retraction/withdrawal)，
    但未披露此事实 → 缺陷（结论已失去文献支撑，替身已消散，不是替身对象而是根本不存在）。
    与 SHADOWDEF 互补：SHADOWDEF 抓"对象/定义错位"，WITHDRAWN 抓"来源被撤"。"""
    w = r.get("withdrawal") or {}
    if w.get("retracted") and not w.get("disclosed", False):
        return [{"judgment": "RIA-J-WITHDRAWN", "claim": r.get("product", ""),
                 "detail": "一手来源已被正式撤稿/下架(%s)%s，但记录未披露 → 结论不再可依赖该文献"
                           % (w.get("reason") or "retracted",
                              "; 撤稿通告 DOI=%s" % w["notice_doi"] if w.get("notice_doi") else ""),
                 "action": "移除该来源或明确标注 retracted；改用未撤稿的复现证据；否则不得升级 machine_checked 及以上"}]
    return []


NON_ANCHOR_JUDGMENTS = (headline_decomposition, benchmark_leakage_check,
                        endpoint_surrogate, license_completeness,
                        counterfactual_control_disclosure, regulatory_status_precision,
                        model_transparency, shadow_definition, metric_flip, withdrawal)

JUDGMENTS = (anchor_existence_check,) + NON_ANCHOR_JUDGMENTS


def audit(record, anchor_resolver=None):
    """Run all deterministic judgments on a claim record dict → list of defect flags.

    anchor_resolver(a)->bool|None 可选: 让调用方(materials-ria-audit / evidence-schema)
    注入各自图谱的回查函数, 从而 ANCHOR 也复用同一实现 → 判据代码单一事实源。
    缺省用本包 bundled 镜像。
    """
    out = anchor_existence_check(record, resolver=anchor_resolver) if anchor_resolver \
        else anchor_existence_check(record)
    for fn in NON_ANCHOR_JUDGMENTS:
        out.extend(fn(record))
    return out
