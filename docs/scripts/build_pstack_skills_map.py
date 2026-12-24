#!/usr/bin/env python3
"""Generate English and Chinese pstack skills map .drawio diagrams."""

from __future__ import annotations

import argparse
import html
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_EN = REPO_ROOT / "docs" / "images" / "pstack-skills-map.drawio"
OUT_ZH = REPO_ROOT / "docs" / "images" / "pstack-skills-map.zh-CN.drawio"

PAGE_W = 2320
PAGE_H = 1528
BG_COLOR = "#FAFBFD"


def text_pixel_width(text: str, ascii_px: float = 6.5, cjk_px: float = 11.0) -> float:
    return sum(cjk_px if ord(ch) > 127 else ascii_px for ch in text)


@dataclass
class Card:
    cell_id: str
    title: str
    subtitle: str
    x: float
    y: float
    w: float
    h: float
    stroke: str
    fill: str = "#FFFFFF"
    title_color: str = "#0F172A"
    sub_color: str = "#475569"
    dashed: bool = False
    badge_text: str | None = None
    badge_bg: str | None = None
    badge_fg: str = "#FFFFFF"
    stroke_width: float = 1.5
    title_size: int = 12
    sub_size: int = 10.5


class DrawioBuilder:
    def __init__(self, name: str, diagram_id: str, font: str) -> None:
        self.font = font
        self.mxfile = ET.Element("mxfile", host="drawio")
        self.diagram = ET.SubElement(self.mxfile, "diagram", name=name, id=diagram_id)
        self.model = ET.SubElement(
            self.diagram,
            "mxGraphModel",
            dx="1422",
            dy="762",
            grid="1",
            gridSize="10",
            guides="1",
            tooltips="1",
            connect="1",
            arrows="1",
            fold="1",
            page="1",
            pageScale="1",
            pageWidth=str(PAGE_W),
            pageHeight=str(PAGE_H),
            background=BG_COLOR,
        )
        self.root = ET.SubElement(self.model, "root")
        ET.SubElement(self.root, "mxCell", id="0")
        ET.SubElement(self.root, "mxCell", id="1", parent="0")
        self._auto_id = 1

    def next_id(self, prefix: str = "el") -> str:
        self._auto_id += 1
        return f"{prefix}-{self._auto_id}"

    def add_rect(
        self,
        cell_id: str,
        x: float,
        y: float,
        w: float,
        h: float,
        value: str = "",
        style: str = "",
    ) -> None:
        cell = ET.SubElement(
            self.root,
            "mxCell",
            id=cell_id,
            value=value,
            style=style,
            vertex="1",
            parent="1",
        )
        ET.SubElement(
            cell,
            "mxGeometry",
            x=f"{x:.1f}",
            y=f"{y:.1f}",
            width=f"{w:.1f}",
            height=f"{h:.1f}",
            **{"as": "geometry"},
        )

    def add_text(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        value: str,
        align: str = "left",
        valign: str = "top",
        cell_id: str | None = None,
    ) -> None:
        cid = cell_id or self.next_id("txt")
        style = (
            f"text;html=1;whiteSpace=wrap;strokeColor=none;fillColor=none;"
            f"align={align};verticalAlign={valign};spacing=0;fontFamily={self.font};"
        )
        self.add_rect(cid, x, y, w, h, value=value, style=style)

    def add_line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: str = "#CBD5E1",
        width: float = 1.0,
        dashed: bool = False,
        end_arrow: str = "none",
    ) -> None:
        cid = self.next_id("line")
        dash = "dashed=1;dashPattern=5 4;" if dashed else ""
        style = (
            f"endArrow={end_arrow};endFill=1;endSize=6;html=1;"
            f"strokeColor={color};strokeWidth={width};{dash}"
        )
        cell = ET.SubElement(
            self.root,
            "mxCell",
            id=cid,
            value="",
            style=style,
            edge="1",
            parent="1",
        )
        geom = ET.SubElement(cell, "mxGeometry", relative="1", **{"as": "geometry"})
        ET.SubElement(geom, "mxPoint", x=f"{x1:.1f}", y=f"{y1:.1f}", **{"as": "sourcePoint"})
        ET.SubElement(geom, "mxPoint", x=f"{x2:.1f}", y=f"{y2:.1f}", **{"as": "targetPoint"})

    def add_card(self, card: Card) -> None:
        dash = "dashed=1;dashPattern=6 4;" if card.dashed else ""
        style = (
            f"rounded=1;absoluteArcSize=1;arcSize=12;whiteSpace=wrap;html=1;"
            f"align=left;verticalAlign=top;spacingTop=9;spacingLeft=10;spacingRight=10;spacingBottom=6;"
            f"fillColor={card.fill};strokeColor={card.stroke};strokeWidth={card.stroke_width};{dash}"
            f"fontFamily={self.font};"
        )
        title_esc = html.escape(card.title)
        sub_esc = html.escape(card.subtitle)
        val = (
            f'<div style="line-height:1.25;">'
            f'<span style="font-size:{card.title_size}px;font-weight:700;color:{card.title_color};">{title_esc}</span>'
            f'<div style="margin-top:4px;font-size:{card.sub_size}px;font-weight:400;color:{card.sub_color};line-height:1.28;">{sub_esc}</div>'
            f"</div>"
        )
        self.add_rect(card.cell_id, card.x, card.y, card.w, card.h, value=val, style=style)

        if card.badge_text:
            bw = max(44.0, text_pixel_width(card.badge_text, 6.5, 11.0) + 14.0)
            bh = 17
            bx = card.x + card.w - bw - 8
            by = card.y - bh / 2 + 1
            bstyle = (
                f"rounded=1;absoluteArcSize=1;arcSize=8;whiteSpace=wrap;html=1;"
                f"align=center;verticalAlign=middle;spacing=0;"
                f"fillColor={card.badge_bg or card.stroke};strokeColor=none;"
                f"fontFamily={self.font};fontSize=9;fontStyle=1;fontColor={card.badge_fg};"
            )
            self.add_rect(
                self.next_id("badge"),
                bx,
                by,
                bw,
                bh,
                value=html.escape(card.badge_text),
                style=bstyle,
            )

    def add_arrow(
        self,
        source_id: str,
        target_id: str,
        exit_x: float,
        exit_y: float,
        entry_x: float,
        entry_y: float,
        color: str = "#64748B",
        waypoints: list[tuple[float, float]] | None = None,
        dashed: bool = False,
    ) -> None:
        cid = self.next_id("edge")
        dash = "dashed=1;dashPattern=5 4;" if dashed else ""
        style = (
            f"edgeStyle=none;rounded=1;html=1;endArrow=block;endFill=1;endSize=6;"
            f"strokeColor={color};strokeWidth=1.4;{dash}"
            f"exitX={exit_x};exitY={exit_y};exitDx=0;exitDy=0;"
            f"entryX={entry_x};entryY={entry_y};entryDx=0;entryDy=0;"
        )
        cell = ET.SubElement(
            self.root,
            "mxCell",
            id=cid,
            value="",
            style=style,
            edge="1",
            parent="1",
            source=source_id,
            target=target_id,
        )
        geom = ET.SubElement(cell, "mxGeometry", relative="1", **{"as": "geometry"})
        if waypoints:
            arr = ET.SubElement(geom, "Array", **{"as": "points"})
            for wx, wy in waypoints:
                ET.SubElement(arr, "mxPoint", x=f"{wx:.1f}", y=f"{wy:.1f}")

    def write(self, out_path: Path) -> None:
        ET.indent(self.mxfile, space="  ")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(ET.tostring(self.mxfile, encoding="unicode"), encoding="utf-8")


COPY = {
    "en": {
        "font": "Helvetica",
        "diagram_name": "pstack Skills & Playbooks Map",
        "diagram_id": "pstack-skills-map",
        "title": "pstack Agent Skills &amp; Playbooks Map",
        "subtitle": (
            "Verified against <b>plugins/pstack</b> (v0.15.51 · 60 upstream skills: 36 workflow + 24 principles) "
            "&amp; local ports (<b>+1 deslop</b>) · 22 playbooks inside <b>/poteto-mode</b>"
        ),
        "badges": {
            "start": "START",
            "playbook": "PLAYBOOK",
            "port": "PORT / EXT",
            "auto": "CURSOR AUTO",
            "cross": "CROSS-STAGE",
        },
        "legend": [
            ("Skill (/name)", "#FFFFFF", "#334155", False, None, None, 154),
            ("Stage entry", "#FFFFFF", "#16A34A", False, "START", "#15803D", 174),
            ("Playbook (/poteto-mode)", "#FEF2F2", "#DC2626", True, "PLAYBOOK", "#B91C1C", 276),
            ("Local port / cursor-team-kit", "#FFFBEB", "#D97706", True, "PORT / EXT", "#B45309", 304),
            ("Needs webhook / scheduler", "#F8FAFC", "#CBD5E1", True, "CURSOR AUTO", "#64748B", 332),
        ],
        "stages": [
            ("Plan", "Stage 1"),
            ("Design", "Stage 2"),
            ("Build", "Stage 3"),
            ("Test & Verify", "Stage 4"),
            ("Ship / PR", "Stage 5"),
            ("Maintain", "Stage 6"),
        ],
        "groups": {
            "s1_g1": "Frame & sharpen the request",
            "s1_g2": "Learn the code first",
            "s1_g3": "Plan a big or unattended job",
            "s2_g1": "Settle the code shape",
            "s2_g2": "Settle open questions",
            "s3_g1": "Write it test-first",
            "s3_g2": "Clean up the diff",
            "s3_g3": "Build playbooks (in /poteto-mode)",
            "s4_g1": "Prove it on the real app",
            "s4_g2": "Formally verify hard properties",
            "s4_g3": "Vet the change & numbers",
            "s4_g4": "Attack the diff",
            "s5_g1": "Single PR & stack (/poteto-mode)",
            "s5_g2": "Multi-PR queue (parallel orchestrator)",
            "s6_g1": "Keep verification in sync",
            "s6_g2": "Eliminate repeat mistakes & bloat",
            "s6_g3": "Cleanup & automation",
            "anytime_title": "&#8734;&nbsp;&nbsp;Anytime",
            "any_g1": "Router",
            "any_g2": "Setup & help",
            "any_g3": "Catch up & plain talk",
            "any_g4": "Writing",
            "any_g5": "Personalize",
            "any_g6": "Extras (Webhook / Automation)",
        },
        "cards": {
            "reframe": "name the problem with expert terms",
            "sharpen": "make prompt deeper, not bigger",
            "in-your-own-words": "restate goal & problem before start",
            "how": "explain how a subsystem works",
            "why": "dig up history & design rationale",
            "teach": "weave how + why with diagrams",
            "figure-it-out": "design custom auditable playbook",
            "show-me-your-work": "keep reviewable TSV decision log",
            "architect": "settle types, boundaries & shape before code",
            "arena": "run N parallel attempts, pick base & graft best parts",
            "interrogate": "adversarial multi-model review; drops unproven claims",
            "pb_prototype_title": "Prototype",
            "pb_prototype_sub": "throwaway sketches behind a switcher; pick from real evidence",
            "tdd": "write failing test first, then fix",
            "typescript-best-practices": "strict TS types & exhaustive unions",
            "deslop": "strip AI slop from branch diff",
            "no-comments": "Comment Sicko strips needless comments",
            "pb_fb_title": "Feature · Bug fix",
            "pb_fb_sub": "data shape first · repro before fix",
            "pb_rp_title": "Refactoring · Perf",
            "pb_rp_sub": "pin behavior · profile before tuning",
            "pb_hf_title": "Hillclimb · Forensics (3)",
            "pb_hf_sub": "perf loop · runtime & trace diagnosis",
            "pb_vp_title": "Visual parity",
            "pb_vp_sub": "pixel-exact UI diff against baseline",
            "create-verification-skill": "generate local verify-* app harness",
            "swarm": "fan out N parallel workers & aggregate",
            "create-formal-verification-skill": "model-check races, invariants & proofs",
            "statechart": "draw TLA+ / Lean 4 as Mermaid + paths",
            "blast-radius": "find breakage outside diff & prove safety",
            "benchmark-checklist": "7-question audit of perf measurements",
            "ref_interrogate_title": "interrogate  (from Design)",
            "ref_interrogate_sub": "multi-model adversarial attack on the diff; only proven bugs survive",
            "pb_open_title": "Opening a PR",
            "pb_open_sub": "worktree, small atomic commits, clean ready PR",
            "pb_babysit_title": "Babysit",
            "pb_babysit_sub": "triage reviews & CI; report conflicts & stop; never merges",
            "pb_ship_title": "Shipping",
            "pb_ship_sub": "independent verifier per PR; land verified stack bottom-up",
            "pb_auto_title": "Autopilot-stack / full",
            "pb_auto_sub": "parallel PR owners + verifier swarm; stack (review) or full (merge)",
            "maintain-verification-skill": "sync app verify skill & feature map",
            "maintain-formal-verification-skill": "sync formal model & separate drift vs bug",
            "correct": "encode repeat mistakes in code, types & lint",
            "no-prose": "prune agent prose via blinded ablation",
            "reflect": "mine session lessons into skill edits",
            "pb_wt_title": "Worktree cleanup",
            "pb_wt_sub": "prune merged worktrees & simulators",
            "benny_title": "benny (dormant pack)",
            "benny_sub": "Slack triage & bug-repro (Cursor pack; on-demand in pstack-codex)",
            "poteto-mode": "main entry; routes goal to 22 playbooks",
            "setup-pstack": "pick per-role models & budget",
            "poteto-help": "pick skill, playbook, or principle",
            "recall": "rebuild context from recent chats",
            "ketchup": "recap chat + every waiting call",
            "ketchup-video": "subtitled slide video catch-up",
            "bro": "restate last reply in plain words",
            "technical-writing": "Diátaxis + Google style docs",
            "unslop": "cut AI tells from prose",
            "automate-me": "draft personal -mode skill from history",
            "make-bot-ui": "build webhook UI to wake Grok Bot (needs Cursor webhook or custom trigger)",
        },
        "notes": {
            "s1": "No standalone PRD or spec skill (pstack plans via code). /poteto-mode runs Investigation & Multi-phase plan playbooks.",
            "s2": "/interrogate challenges code or designs, keeping only findings proven by a real run or probe.",
            "s3": "deslop ships in local Claude / Codex / Gemini ports (and upstream cursor-team-kit per README), not upstream plugins/pstack.",
            "s4": "Prove live app behavior, formally check invariants, vet perf claims, and attack the diff before shipping.",
            "s5": "All PR flows are /poteto-mode playbooks (each can start standalone). Scope ends at merge (no deploy/rollback).",
            "s6": "Other /poteto-mode playbooks: Autonomous run, Session pickup, Pause safely, Authoring a skill, and Eval.",
        },
        "principles": [
            (
                "Principles: Keep it small (5)",
                [
                    ("laziness-protocol", "delete first, change least"),
                    ("subtract-before-you-add", "remove dead weight first"),
                    ("minimize-reader-load", "cut what readers must trace"),
                    ("outcome-oriented-execution", "aim at the target design"),
                    ("migrate-callers-then-delete-legacy-apis", "move callers & delete old API"),
                ],
            ),
            (
                "Principles: Design the shape (5)",
                [
                    ("foundational-thinking", "get data shapes right first"),
                    ("redesign-from-first-principles", "redesign as if always planned"),
                    ("attack-the-premise", "test shared premise directly"),
                    ("experience-first", "pick user delight over ease"),
                    ("exhaust-the-design-space", "compare 2-3 real prototypes"),
                ],
            ),
            (
                "Principles: Code structure & safety (5)",
                [
                    ("model-the-domain", "encode rules in data shapes"),
                    ("boundary-discipline", "validate at edges only"),
                    ("type-system-discipline", "forbid impossible states"),
                    ("make-operations-idempotent", "reruns converge to same state"),
                    ("separate-before-serializing-shared-state", "eliminate sharing before locks"),
                ],
            ),
            (
                "Principles: Prove it (5)",
                [
                    ("prove-it-works", "verify on the real artifact"),
                    ("fix-root-causes", "fix cause, not symptom"),
                    ("sequence-verifiable-units", "small units, each checked"),
                    ("test-behavior-not-implementation", "test observable behavior"),
                    ("explain-the-number", "find what limits the metric"),
                ],
            ),
            (
                "Principles: Work well with agents (4)",
                [
                    ("build-the-lever", "build the tool that proves it"),
                    ("guard-the-context-window", "route bulk work to subagents"),
                    ("never-block-on-the-human", "proceed on reversible work"),
                    ("encode-lessons-in-structure", "turn repeat advice into checks"),
                ],
            ),
        ],
        "footer": (
            "Source of truth: <b>plugins/pstack/skills/</b> (v0.15.51 · 60 skills) + local ports <b>pstack-{claude,codex,gemini}</b> (+deslop) "
            "· Playbooks: <b>22 upstream</b> (+benny in pstack-codex) · Verified via <b>docs/scripts/verify_skills_map.py</b>"
        ),
    },
    "zh": {
        "font": "PingFang SC, Helvetica",
        "diagram_name": "pstack 技能与剧本全景图",
        "diagram_id": "pstack-skills-map-zh",
        "title": "pstack Agent Skills 与 Playbooks 全景图",
        "subtitle": (
            "基于 <b>plugins/pstack</b>（v0.15.51 · 60 个上游技能：36 个工作流 + 24 条原则）与本地端口（<b>+1 deslop</b>）"
            "· <b>/poteto-mode</b> 内置 22 个上游剧本"
        ),
        "badges": {
            "start": "入口",
            "playbook": "剧本",
            "port": "端口/扩展",
            "auto": "需自动化",
            "cross": "跨阶段",
        },
        "legend": [
            ("独立技能（/名称）", "#FFFFFF", "#334155", False, None, None, 188),
            ("阶段入口", "#FFFFFF", "#16A34A", False, "入口", "#15803D", 168),
            ("/poteto-mode 剧本", "#FEF2F2", "#DC2626", True, "剧本", "#B91C1C", 252),
            ("本地端口 / cursor-team-kit", "#FFFBEB", "#D97706", True, "端口/扩展", "#B45309", 322),
            ("需 Webhook / 定时调度", "#F8FAFC", "#CBD5E1", True, "需自动化", "#64748B", 310),
        ],
        "stages": [
            ("规划与理解", "阶段 1 · Plan"),
            ("方案设计", "阶段 2 · Design"),
            ("编码构建", "阶段 3 · Build"),
            ("测试与验证", "阶段 4 · Test & Verify"),
            ("交付与 PR", "阶段 5 · Ship / PR"),
            ("维护与演进", "阶段 6 · Maintain"),
        ],
        "groups": {
            "s1_g1": "界定问题与打磨 Prompt",
            "s1_g2": "先读懂现有代码",
            "s1_g3": "规划大型或无人值守任务",
            "s2_g1": "先敲定代码形态",
            "s2_g2": "用原型消解分歧",
            "s3_g1": "测试优先编写",
            "s3_g2": "提交前清理 Diff",
            "s3_g3": "构建类剧本（/poteto-mode 内置）",
            "s4_g1": "在真实应用上实证",
            "s4_g2": "形式化验证高危属性",
            "s4_g3": "核查影响面与性能数字",
            "s4_g4": "对抗式攻击 Diff",
            "s5_g1": "单 PR 与栈式 PR（/poteto-mode）",
            "s5_g2": "多 PR 队列（并行编排器）",
            "s6_g1": "保持验证资产与代码同步",
            "s6_g2": "根除重复错误与文档膨胀",
            "s6_g3": "环境清理与自动化",
            "anytime_title": "&#8734;&nbsp;&nbsp;随时可用（Anytime）",
            "any_g1": "总控路由",
            "any_g2": "配置与引导",
            "any_g3": "进度接续与白话复述",
            "any_g4": "技术写作",
            "any_g5": "个人定制",
            "any_g6": "扩展（Webhook / 自动化）",
        },
        "cards": {
            "reframe": "用专业术语重命名问题边界",
            "sharpen": "把提示词挖深，而非盲目拉长",
            "in-your-own-words": "动工前先复述目标与问题",
            "how": "梳理子系统当前运行机制",
            "why": "追溯提交历史与设计动机",
            "teach": "结合 how + why 用图讲透",
            "figure-it-out": "为复杂任务定制可审计剧本",
            "show-me-your-work": "维护可复核的 TSV 决策日志",
            "architect": "写代码前先定类型、边界与模块结构",
            "arena": "并发 N 份方案，选基底并嫁接最优部分",
            "interrogate": "多模型对抗审查，仅保留实跑证实的缺陷",
            "pb_prototype_title": "Prototype 原型验证",
            "pb_prototype_sub": "隔离目录快速搭切换原型，靠实测证据选型",
            "tdd": "先写失败测试，再最小修复",
            "typescript-best-practices": "严格 TS 类型与穷举联合约束",
            "deslop": "剔除分支 diff 中的 AI 冗余",
            "no-comments": "由 Comment Sicko 清除多余注释",
            "pb_fb_title": "Feature · Bug fix",
            "pb_fb_sub": "先定数据结构 · 先复现再修复",
            "pb_rp_title": "Refactoring · Perf",
            "pb_rp_sub": "先锁定行为 · 先剖析再优化",
            "pb_hf_title": "Hillclimb · Forensics (3)",
            "pb_hf_sub": "指标爬坡 · 运行时与 Profile 诊断",
            "pb_vp_title": "Visual parity 视觉对齐",
            "pb_vp_sub": "像素级对比基线验收 UI 一致性",
            "create-verification-skill": "生成本地 verify-* 验收技能",
            "swarm": "扇出 N 个并发 Worker 汇总",
            "create-formal-verification-skill": "模型检验竞态、不变量与定理证明",
            "statechart": "将 TLA+ / Lean 4 转为 Mermaid 与反例路径",
            "blast-radius": "排查 diff 外破坏点并实跑验证",
            "benchmark-checklist": "七问核查性能数据，防误测假提速",
            "ref_interrogate_title": "interrogate（源自方案设计）",
            "ref_interrogate_sub": "多模型对抗审查整个变更，只保留实跑复现的真实缺陷",
            "pb_open_title": "Opening a PR 提交 PR",
            "pb_open_sub": "独立 worktree、原子提交与就绪 PR",
            "pb_babysit_title": "Babysit 守护 PR",
            "pb_babysit_sub": "分诊评论与 CI；遇冲突即报告停步；不自动合并",
            "pb_ship_title": "Shipping 栈式合入",
            "pb_ship_sub": "每 PR 独立验证员实证后自底向上合入",
            "pb_auto_title": "Autopilot-stack / full",
            "pb_auto_sub": "多 PR 并行负责 + 验证蜂群；待审或自动合并",
            "maintain-verification-skill": "同步应用验收技能与功能地图",
            "maintain-formal-verification-skill": "同步形式化模型并区分漂移与真 Bug",
            "correct": "把高频错误固化为架构、类型与 Lint 拦截",
            "no-prose": "用盲测消融裁剪冗余 Agent 文档",
            "reflect": "沉淀会话教训为具体技能修改",
            "pb_wt_title": "Worktree cleanup",
            "pb_wt_sub": "清理已合并 worktree 与模拟器",
            "benny_title": "benny（休眠自动化包）",
            "benny_sub": "Slack 缺陷分诊与复现（Codex 含按需剧本）",
            "poteto-mode": "默认总入口，将目标路由至 22 个剧本",
            "setup-pstack": "配置各角色模型与推理预算",
            "poteto-help": "帮你挑选技能、剧本或原则",
            "recall": "从近期对话重建工作上下文",
            "ketchup": "汇总本轮变更与待你拍板事项",
            "ketchup-video": "生成带字幕的幻灯片进度短视频",
            "bro": "用大白话重写上一条回复",
            "technical-writing": "Diátaxis + Google 风格技术文档",
            "unslop": "清除文案里的 AI 腔与套话",
            "automate-me": "从历史对话提炼个人专属 -mode 技能",
            "make-bot-ui": "搭建 Webhook 按钮页唤醒 Grok Bot（需自动化触发器）",
        },
        "notes": {
            "s1": "无独立 PRD/规格技能（pstack 主张用代码规划）。只读调研与多阶段拆 PR 由 /poteto-mode 调用 Investigation 与 Multi-phase plan 剧本。",
            "s2": "/interrogate 可审查代码或设计方案，但未通过实跑或探测证实的结论一律丢弃。",
            "s3": "deslop 打包在本地 Claude / Codex / Gemini 端口（上游据 README 归属 cursor-team-kit），不在上游 plugins/pstack 中。",
            "s4": "合入前依次实证应用真实行为、形式化校验关键不变量、核查性能数据并对 diff 做对抗审查。",
            "s5": "所有 PR 流程均为 /poteto-mode 剧本（均可独立触发）。职责止于合入，不含发布或回滚。",
            "s6": "其余 /poteto-mode 剧本：Autonomous run、Session pickup、Pause safely、Authoring a skill、Eval（盲测评估）。",
        },
        "principles": [
            (
                "工程原则：保持克制精简 (5)",
                [
                    ("laziness-protocol", "优先删除，以最小改动解题"),
                    ("subtract-before-you-add", "先清理死代码，再做新增"),
                    ("minimize-reader-load", "减少读者需追踪的层级与状态"),
                    ("outcome-oriented-execution", "直奔目标架构，不留过渡兼容层"),
                    ("migrate-callers-then-delete-legacy-apis", "迁完调用方后同波次删旧 API"),
                ],
            ),
            (
                "工程原则：设计先行定形态 (5)",
                [
                    ("foundational-thinking", "写逻辑前先定核心数据结构"),
                    ("redesign-from-first-principles", "按“从第一天就有此需求”重设计"),
                    ("attack-the-premise", "屡修不通过时直接验证共同前提"),
                    ("experience-first", "用户体验优先于实现省事"),
                    ("exhaust-the-design-space", "无先例时做 2-3 个原型横向对比"),
                ],
            ),
            (
                "工程原则：结构清晰与安全 (5)",
                [
                    ("model-the-domain", "用数据结构表达规则，少写散落分支"),
                    ("boundary-discipline", "仅在系统边界校验，信任内部类型"),
                    ("type-system-discipline", "用类型让非法状态无法表示"),
                    ("make-operations-idempotent", "重跑与重试收敛到同一终态"),
                    ("separate-before-serializing-shared-state", "先消除共享状态，再考虑加锁串行"),
                ],
            ),
            (
                "工程原则：以实证验收 (5)",
                [
                    ("prove-it-works", "必须对真实产物实跑验收，不凭编译放行"),
                    ("fix-root-causes", "追溯首次出错根因修复，而非打补丁"),
                    ("sequence-verifiable-units", "拆小可验证单元，步步过检再推进"),
                    ("test-behavior-not-implementation", "测外部可观测行为，不绑死内部实现"),
                    ("explain-the-number", "报数字前先查清瓶颈与是否真干了活"),
                ],
            ),
            (
                "工程原则：高效驾驭 Agent (4)",
                [
                    ("build-the-lever", "写脚本或工具完成并证明工作，少靠手改"),
                    ("guard-the-context-window", "大吞吐阅读交给子代理，主线程留摘要"),
                    ("never-block-on-the-human", "可逆工作先推进再汇报，不频繁请示"),
                    ("encode-lessons-in-structure", "重复两次的叮嘱固化为 Lint/检查/脚本"),
                ],
            ),
        ],
        "footer": (
            "事实来源：<b>plugins/pstack/skills/</b>（v0.15.51 · 60 技能）+ 本地端口 <b>pstack-{claude,codex,gemini}</b>（+deslop）"
            "· 剧本：<b>22 个上游</b>（pstack-codex 另含 benny）· 校验脚本：<b>docs/scripts/verify_skills_map.py</b>"
        ),
    },
}


def build(lang: str) -> Path:
    t = COPY[lang]
    bdg = t["badges"]
    g = t["groups"]
    c = t["cards"]
    n = t["notes"]
    out_path = OUT_EN if lang == "en" else OUT_ZH

    b = DrawioBuilder(t["diagram_name"], t["diagram_id"], t["font"])

    # Background canvas rect for crisp export bounds
    b.add_rect(
        "canvas-bg",
        0,
        0,
        PAGE_W,
        PAGE_H,
        value="",
        style=f"rounded=0;whiteSpace=wrap;html=1;fillColor={BG_COLOR};strokeColor=none;",
    )

    # =========================================================================
    # HEADER & LEGEND
    # =========================================================================
    b.add_text(
        36,
        20,
        960,
        66,
        (
            '<div style="line-height:1.25;">'
            f'<span style="font-size:24px;font-weight:700;color:#0F172A;">{t["title"]}</span>'
            f'<div style="margin-top:5px;font-size:12.5px;color:#475569;">{t["subtitle"]}</div></div>'
        ),
    )

    # Legend container
    leg_x, leg_y, leg_w, leg_h = 1004, 22, 1280, 62
    b.add_rect(
        "legend-box",
        leg_x,
        leg_y,
        leg_w,
        leg_h,
        value="",
        style="rounded=1;absoluteArcSize=1;arcSize=12;fillColor=#FFFFFF;strokeColor=#E2E8F0;strokeWidth=1.2;",
    )
    lx = leg_x + 20
    for label, fill, stroke, dashed, badge, bcol, span in t["legend"]:
        dash = "dashed=1;dashPattern=4 3;" if dashed else ""
        bw = max(36.0, text_pixel_width(badge, 5.2, 9.5) + 10.0) if badge else 0.0
        sw_w = 46.0 if not badge else max(52.0, bw + 12.0)
        b.add_rect(
            b.next_id("leg-sw"),
            lx,
            leg_y + 20,
            sw_w,
            24,
            value="",
            style=f"rounded=1;arcSize=20;fillColor={fill};strokeColor={stroke};strokeWidth=1.4;{dash}",
        )
        if badge:
            b.add_rect(
                b.next_id("leg-bdg"),
                lx + (sw_w - bw) / 2,
                leg_y + 11,
                bw,
                14,
                value=html.escape(badge),
                style=(
                    f"rounded=1;arcSize=30;fillColor={bcol};strokeColor=none;"
                    f"fontFamily={t['font']};fontSize=7.5;fontStyle=1;fontColor=#FFFFFF;"
                    f"align=center;verticalAlign=middle;spacing=0;"
                ),
            )
        txt_x = lx + sw_w + 10
        b.add_text(
            txt_x,
            leg_y + 24,
            span - sw_w - 18,
            20,
            f'<span style="font-size:11.5px;font-weight:600;color:#334155;">{html.escape(label)}</span>',
            cell_id=b.next_id("leg-txt"),
        )
        lx += span

    # =========================================================================
    # SECTION 1: 6 SDLC STAGES
    # =========================================================================
    stage_meta = [
        (36, 390, "#C25E00", "#D97706", "#FFF7ED"),
        (446, 250, "#6D28D9", "#7C3AED", "#F5F3FF"),
        (716, 390, "#1D4ED8", "#2563EB", "#EFF6FF"),
        (1126, 420, "#15803D", "#16A34A", "#F0FDF4"),
        (1566, 280, "#B91C1C", "#DC2626", "#FEF2F2"),
        (1866, 418, "#0F766E", "#0D9488", "#F0FDFA"),
    ]
    stages = [
        (sname, ssub, sx, sw, accent, border, tint)
        for (sname, ssub), (sx, sw, accent, border, tint) in zip(t["stages"], stage_meta)
    ]

    stage_top = 104
    stage_timeline_y = 162
    stage_bottom = 854

    for idx in range(1, len(stages)):
        div_x = stages[idx][2] - 10
        b.add_line(div_x, stage_top, div_x, stage_bottom, color="#E2E8F0", width=1.0)

    b.add_line(36, stage_timeline_y, PAGE_W - 36, stage_timeline_y, color="#94A3B8", width=1.5, end_arrow="block")

    for i, (sname, ssub, sx, sw, accent, border, tint) in enumerate(stages, start=1):
        b.add_rect(
            b.next_id("stg-num"),
            sx + 10,
            stage_top + 10,
            28,
            28,
            value=str(i),
            style=(
                f"ellipse;whiteSpace=wrap;html=1;fillColor={tint};strokeColor={border};strokeWidth=1.8;"
                f"fontFamily={t['font']};fontSize=13;fontStyle=1;fontColor={accent};"
                f"align=center;verticalAlign=middle;spacing=0;"
            ),
        )
        b.add_text(
            sx + 46,
            stage_top + 6,
            sw - 56,
            42,
            (
                f'<div style="line-height:1.15;">'
                f'<span style="font-size:17px;font-weight:700;color:{accent};">{html.escape(sname)}</span>'
                f'<div style="margin-top:2px;font-size:11px;color:#64748B;">{html.escape(ssub)}</div>'
                f"</div>"
            ),
        )

    def group_header(x: float, y: float, w: float, text: str, color: str) -> None:
        b.add_text(
            x,
            y,
            w,
            20,
            f'<span style="font-size:12.5px;font-weight:700;color:{color};">{html.escape(text)}</span>',
            cell_id=b.next_id("grp"),
        )

    def stage_note(x: float, y: float, w: float, h: float, text: str) -> None:
        italic = "" if lang == "zh" else "font-style:italic;"
        b.add_rect(
            b.next_id("note"),
            x,
            y,
            w,
            h,
            value=(
                f'<div style="font-size:10.5px;{italic}color:#64748B;line-height:1.4;">'
                f"{html.escape(text)}</div>"
            ),
            style=(
                f"rounded=1;absoluteArcSize=1;arcSize=10;whiteSpace=wrap;html=1;"
                f"align=left;verticalAlign=top;spacingTop=8;spacingLeft=10;spacingRight=10;spacingBottom=6;"
                f"fillColor=#F8FAFC;strokeColor=#E2E8F0;strokeWidth=1;fontFamily={t['font']};"
            ),
        )

    # STAGE 1: PLAN
    s1_x, s1_c1, s1_c2, s1_cw = 50, 50, 246, 166
    s1_accent, s1_border = "#C25E00", "#D97706"

    group_header(s1_x, 178, 362, g["s1_g1"], s1_accent)
    b.add_card(Card("skill:reframe", "reframe", c["reframe"], s1_c1, 212, s1_cw, 74, s1_border, badge_text=bdg["start"], badge_bg=s1_accent))
    b.add_card(Card("skill:sharpen", "sharpen", c["sharpen"], s1_c2, 212, s1_cw, 74, s1_border))
    b.add_card(Card("skill:in-your-own-words", "in-your-own-words", c["in-your-own-words"], s1_c1, 306, s1_cw, 74, s1_border))
    b.add_arrow("skill:reframe", "skill:sharpen", 1, 0.5, 0, 0.5, s1_border)
    b.add_arrow("skill:sharpen", "skill:in-your-own-words", 0.5, 1, 1, 0.5, s1_border, waypoints=[(s1_c2 + s1_cw / 2, 343)])

    group_header(s1_x, 404, 362, g["s1_g2"], s1_accent)
    b.add_card(Card("skill:how", "how", c["how"], s1_c1, 438, s1_cw, 74, s1_border, badge_text=bdg["start"], badge_bg=s1_accent))
    b.add_card(Card("skill:why", "why", c["why"], s1_c2, 438, s1_cw, 74, s1_border))
    b.add_card(Card("skill:teach", "teach", c["teach"], s1_c1, 532, s1_cw, 74, s1_border))
    b.add_arrow("skill:how", "skill:why", 1, 0.5, 0, 0.5, s1_border)
    b.add_arrow("skill:why", "skill:teach", 0.5, 1, 1, 0.5, s1_border, waypoints=[(s1_c2 + s1_cw / 2, 569)])

    group_header(s1_x, 630, 362, g["s1_g3"], s1_accent)
    b.add_card(Card("skill:figure-it-out", "figure-it-out", c["figure-it-out"], s1_c1, 664, s1_cw, 76, s1_border, badge_text=bdg["start"], badge_bg=s1_accent))
    b.add_card(Card("skill:show-me-your-work", "show-me-your-work", c["show-me-your-work"], s1_c2, 664, s1_cw, 76, s1_border))
    b.add_arrow("skill:figure-it-out", "skill:show-me-your-work", 1, 0.5, 0, 0.5, s1_border)

    stage_note(s1_x, 768, 362, 72, n["s1"])

    # STAGE 2: DESIGN
    s2_x, s2_cw = 460, 222
    s2_accent, s2_border, s2_tint = "#6D28D9", "#7C3AED", "#F5F3FF"

    group_header(s2_x, 178, s2_cw, g["s2_g1"], s2_accent)
    b.add_card(Card("skill:architect", "architect", c["architect"], s2_x, 212, s2_cw, 80, s2_border, badge_text=bdg["start"], badge_bg=s2_accent))
    b.add_card(Card("skill:arena", "arena", c["arena"], s2_x, 322, s2_cw, 80, s2_border))
    b.add_card(Card("skill:interrogate", "interrogate", c["interrogate"], s2_x, 432, s2_cw, 84, s2_border))
    b.add_arrow("skill:architect", "skill:arena", 0.5, 1, 0.5, 0, s2_border)
    b.add_arrow("skill:arena", "skill:interrogate", 0.5, 1, 0.5, 0, s2_border)

    group_header(s2_x, 548, s2_cw, g["s2_g2"], s2_accent)
    b.add_card(
        Card(
            "playbook:prototype",
            c["pb_prototype_title"],
            c["pb_prototype_sub"],
            s2_x,
            582,
            s2_cw,
            84,
            s2_border,
            fill=s2_tint,
            dashed=True,
            badge_text=bdg["playbook"],
            badge_bg=s2_accent,
        )
    )

    stage_note(s2_x, 768, s2_cw, 72, n["s2"])

    # STAGE 3: BUILD
    s3_x, s3_c1, s3_c2, s3_cw = 730, 730, 926, 166
    s3_accent, s3_border, s3_tint = "#1D4ED8", "#2563EB", "#EFF6FF"

    group_header(s3_x, 178, 362, g["s3_g1"], s3_accent)
    b.add_card(Card("skill:tdd", "tdd", c["tdd"], s3_c1, 212, s3_cw, 80, s3_border, badge_text=bdg["start"], badge_bg=s3_accent))
    b.add_card(Card("skill:typescript-best-practices", "typescript-best-practices", c["typescript-best-practices"], s3_c2, 212, s3_cw, 80, s3_border))
    b.add_arrow("skill:tdd", "skill:typescript-best-practices", 1, 0.5, 0, 0.5, s3_border)

    group_header(s3_x, 322, 362, g["s3_g2"], s3_accent)
    b.add_card(
        Card(
            "port-skill:deslop",
            "deslop",
            c["deslop"],
            s3_c1,
            356,
            s3_cw,
            82,
            "#D97706",
            fill="#FFFBEB",
            dashed=True,
            badge_text=bdg["port"],
            badge_bg="#B45309",
        )
    )
    b.add_card(Card("skill:no-comments", "no-comments", c["no-comments"], s3_c2, 356, s3_cw, 82, s3_border))
    b.add_arrow("port-skill:deslop", "skill:no-comments", 1, 0.5, 0, 0.5, s3_border)

    group_header(s3_x, 468, 362, g["s3_g3"], s3_accent)
    b.add_card(Card("playbook:feature-bugfix", c["pb_fb_title"], c["pb_fb_sub"], s3_c1, 502, s3_cw, 78, s3_border, fill=s3_tint, dashed=True, badge_text=bdg["playbook"], badge_bg=s3_accent))
    b.add_card(Card("playbook:refactor-perf", c["pb_rp_title"], c["pb_rp_sub"], s3_c2, 502, s3_cw, 78, s3_border, fill=s3_tint, dashed=True, badge_text=bdg["playbook"], badge_bg=s3_accent))
    b.add_card(Card("playbook:hillclimb-forensics", c["pb_hf_title"], c["pb_hf_sub"], s3_c1, 604, s3_cw, 78, s3_border, fill=s3_tint, dashed=True, badge_text=bdg["playbook"], badge_bg=s3_accent))
    b.add_card(Card("playbook:visual-parity", c["pb_vp_title"], c["pb_vp_sub"], s3_c2, 604, s3_cw, 78, s3_border, fill=s3_tint, dashed=True, badge_text=bdg["playbook"], badge_bg=s3_accent))

    stage_note(s3_x, 768, 362, 72, n["s3"])

    # STAGE 4: TEST & VERIFY
    s4_x, s4_c1, s4_c2, s4_cw = 1140, 1140, 1351, 181
    s4_accent, s4_border = "#15803D", "#16A34A"

    group_header(s4_x, 178, 392, g["s4_g1"], s4_accent)
    b.add_card(Card("skill:create-verification-skill", "create-verification-skill", c["create-verification-skill"], s4_c1, 212, s4_cw, 80, s4_border, badge_text=bdg["start"], badge_bg=s4_accent))
    b.add_card(Card("skill:swarm", "swarm", c["swarm"], s4_c2, 212, s4_cw, 80, s4_border))
    b.add_arrow("skill:create-verification-skill", "skill:swarm", 1, 0.5, 0, 0.5, s4_border)

    group_header(s4_x, 316, 392, g["s4_g2"], s4_accent)
    b.add_card(Card("skill:create-formal-verification-skill", "create-formal-verification-skill", c["create-formal-verification-skill"], s4_c1, 350, s4_cw, 86, s4_border, badge_text=bdg["start"], badge_bg=s4_accent))
    b.add_card(Card("skill:statechart", "statechart", c["statechart"], s4_c2, 350, s4_cw, 86, s4_border))
    b.add_arrow("skill:create-formal-verification-skill", "skill:statechart", 1, 0.5, 0, 0.5, s4_border)

    group_header(s4_x, 460, 392, g["s4_g3"], s4_accent)
    b.add_card(Card("skill:blast-radius", "blast-radius", c["blast-radius"], s4_c1, 494, s4_cw, 80, s4_border, badge_text=bdg["start"], badge_bg=s4_accent))
    b.add_card(Card("skill:benchmark-checklist", "benchmark-checklist", c["benchmark-checklist"], s4_c2, 494, s4_cw, 80, s4_border))
    b.add_arrow("skill:blast-radius", "skill:benchmark-checklist", 1, 0.5, 0, 0.5, s4_border)

    group_header(s4_x, 598, 392, g["s4_g4"], s4_accent)
    b.add_card(
        Card(
            "ref:interrogate-test",
            c["ref_interrogate_title"],
            c["ref_interrogate_sub"],
            s4_c1,
            632,
            392,
            78,
            s2_border,
            badge_text=bdg["cross"],
            badge_bg=s2_accent,
        )
    )

    stage_note(s4_x, 768, 392, 72, n["s4"])

    # STAGE 5: SHIP / PR
    s5_x, s5_cw = 1580, 252
    s5_accent, s5_border, s5_tint = "#B91C1C", "#DC2626", "#FEF2F2"

    group_header(s5_x, 178, s5_cw, g["s5_g1"], s5_accent)
    b.add_card(Card("playbook:opening-a-pr", c["pb_open_title"], c["pb_open_sub"], s5_x, 212, s5_cw, 78, s5_border, fill=s5_tint, dashed=True, badge_text=bdg["playbook"], badge_bg=s5_accent))
    b.add_card(Card("playbook:babysit", c["pb_babysit_title"], c["pb_babysit_sub"], s5_x, 322, s5_cw, 86, s5_border, fill=s5_tint, dashed=True, badge_text=bdg["playbook"], badge_bg=s5_accent))
    b.add_card(Card("playbook:shipping", c["pb_ship_title"], c["pb_ship_sub"], s5_x, 440, s5_cw, 84, s5_border, fill=s5_tint, dashed=True, badge_text=bdg["playbook"], badge_bg=s5_accent))
    b.add_arrow("playbook:opening-a-pr", "playbook:babysit", 0.5, 1, 0.5, 0, s5_border, dashed=True)
    b.add_arrow("playbook:babysit", "playbook:shipping", 0.5, 1, 0.5, 0, s5_border, dashed=True)

    group_header(s5_x, 550, s5_cw, g["s5_g2"], s5_accent)
    b.add_card(Card("playbook:autopilot", c["pb_auto_title"], c["pb_auto_sub"], s5_x, 584, s5_cw, 86, s5_border, fill=s5_tint, dashed=True, badge_text=bdg["playbook"], badge_bg=s5_accent))

    stage_note(s5_x, 768, s5_cw, 72, n["s5"])

    # STAGE 6: MAINTAIN
    s6_x, s6_c1, s6_c2, s6_cw = 1880, 1880, 2090, 180
    s6_accent, s6_border, s6_tint = "#0F766E", "#0D9488", "#F0FDFA"

    group_header(s6_x, 178, 390, g["s6_g1"], s6_accent)
    b.add_card(Card("skill:maintain-verification-skill", "maintain-verification-skill", c["maintain-verification-skill"], s6_c1, 212, s6_cw, 84, s6_border, badge_text=bdg["start"], badge_bg=s6_accent))
    b.add_card(Card("skill:maintain-formal-verification-skill", "maintain-formal-verification-skill", c["maintain-formal-verification-skill"], s6_c2, 212, s6_cw, 84, s6_border))

    group_header(s6_x, 322, 390, g["s6_g2"], s6_accent)
    b.add_card(Card("skill:correct", "correct", c["correct"], s6_c1, 356, s6_cw, 84, s6_border, badge_text=bdg["start"], badge_bg=s6_accent))
    b.add_card(Card("skill:no-prose", "no-prose", c["no-prose"], s6_c2, 356, s6_cw, 84, s6_border))
    b.add_card(Card("skill:reflect", "reflect", c["reflect"], s6_c1, 460, s6_cw, 78, s6_border))
    b.add_arrow("skill:correct", "skill:no-prose", 1, 0.5, 0, 0.5, s6_border)

    group_header(s6_x, 566, 390, g["s6_g3"], s6_accent)
    b.add_card(Card("playbook:worktree-cleanup", c["pb_wt_title"], c["pb_wt_sub"], s6_c1, 600, s6_cw, 80, s6_border, fill=s6_tint, dashed=True, badge_text=bdg["playbook"], badge_bg=s6_accent))
    b.add_card(
        Card(
            "extra:benny",
            c["benny_title"],
            c["benny_sub"],
            s6_c2,
            600,
            s6_cw,
            80,
            "#CBD5E1",
            fill="#F8FAFC",
            title_color="#64748B",
            sub_color="#94A3B8",
            dashed=True,
            badge_text=bdg["auto"],
            badge_bg="#64748B",
        )
    )

    stage_note(s6_x, 768, 390, 72, n["s6"])

    # =========================================================================
    # SECTION 2: ANYTIME
    # =========================================================================
    b.add_line(36, 866, PAGE_W - 36, 866, color="#CBD5E1", width=1.2)
    b.add_text(
        36,
        878,
        360,
        28,
        f'<span style="font-size:17px;font-weight:700;color:#0F172A;">{g["anytime_title"]}</span>',
    )

    any_y_hdr = 914
    any_y1 = 948
    any_y2 = 1042
    any_h = 80
    any_stroke = "#475569"

    group_header(36, any_y_hdr, 250, g["any_g1"], "#1E293B")
    b.add_card(Card("skill:poteto-mode", "poteto-mode", c["poteto-mode"], 36, any_y1, 240, any_h, "#1E293B", fill="#F8FAFC", stroke_width=2.0))
    b.add_line(292, any_y_hdr, 292, 1124, color="#E2E8F0", width=1.0)

    group_header(308, any_y_hdr, 408, g["any_g2"], "#1E293B")
    b.add_card(Card("skill:setup-pstack", "setup-pstack", c["setup-pstack"], 308, any_y1, 198, any_h, any_stroke))
    b.add_card(Card("skill:poteto-help", "poteto-help", c["poteto-help"], 518, any_y1, 198, any_h, any_stroke))
    b.add_line(732, any_y_hdr, 732, 1124, color="#E2E8F0", width=1.0)

    group_header(748, any_y_hdr, 440, g["any_g3"], "#1E293B")
    b.add_card(Card("skill:recall", "recall", c["recall"], 748, any_y1, 214, any_h, any_stroke))
    b.add_card(Card("skill:ketchup", "ketchup", c["ketchup"], 974, any_y1, 214, any_h, any_stroke))
    b.add_card(Card("skill:ketchup-video", "ketchup-video", c["ketchup-video"], 748, any_y2, 214, any_h, any_stroke))
    b.add_card(Card("skill:bro", "bro", c["bro"], 974, any_y2, 214, any_h, any_stroke))
    b.add_line(1204, any_y_hdr, 1204, 1124, color="#E2E8F0", width=1.0)

    group_header(1220, any_y_hdr, 420, g["any_g4"], "#1E293B")
    b.add_card(Card("skill:technical-writing", "technical-writing", c["technical-writing"], 1220, any_y1, 204, any_h, any_stroke))
    b.add_card(Card("skill:unslop", "unslop", c["unslop"], 1436, any_y1, 204, any_h, any_stroke))
    b.add_line(1656, any_y_hdr, 1656, 1124, color="#E2E8F0", width=1.0)

    group_header(1672, any_y_hdr, 268, g["any_g5"], "#1E293B")
    b.add_card(Card("skill:automate-me", "automate-me", c["automate-me"], 1672, any_y1, 268, any_h, any_stroke))
    b.add_line(1956, any_y_hdr, 1956, 1124, color="#E2E8F0", width=1.0)

    group_header(1972, any_y_hdr, 312, g["any_g6"], "#64748B")
    b.add_card(
        Card(
            "skill:make-bot-ui",
            "make-bot-ui",
            c["make-bot-ui"],
            1972,
            any_y1,
            312,
            any_h,
            "#CBD5E1",
            fill="#F8FAFC",
            title_color="#64748B",
            sub_color="#94A3B8",
            dashed=True,
            badge_text=bdg["auto"],
            badge_bg="#64748B",
        )
    )

    # =========================================================================
    # SECTION 3: 24 PRINCIPLES
    # =========================================================================
    b.add_line(36, 1140, PAGE_W - 36, 1140, color="#CBD5E1", width=1.2, dashed=True)

    col_w = 434
    col_gap = 19.5
    p_card_w = 208
    p_card_h = 74
    p_gap_x = 10
    p_gap_y = 12
    p_hdr_y = 1158
    p_start_y = 1186

    for g_idx, (g_title, items) in enumerate(t["principles"]):
        gx = 36 + g_idx * (col_w + col_gap)
        if g_idx > 0:
            b.add_line(gx - col_gap / 2, p_hdr_y, gx - col_gap / 2, 1464, color="#E2E8F0", width=1.0)
        group_header(gx, p_hdr_y, col_w, g_title, "#334155")
        for idx, (pname, psub) in enumerate(items):
            row = idx // 2
            col = idx % 2
            px = gx + col * (p_card_w + p_gap_x)
            py = p_start_y + row * (p_card_h + p_gap_y)
            tsize = 10.5 if len(pname) > 30 else 11.5
            b.add_card(
                Card(
                    f"principle:{pname}",
                    pname,
                    psub,
                    px,
                    py,
                    p_card_w,
                    p_card_h,
                    "#475569",
                    fill="#FFFFFF",
                    title_size=tsize,
                    sub_size=10.0,
                )
            )

    # Footer
    b.add_text(
        36,
        1486,
        PAGE_W - 72,
        24,
        f'<span style="font-size:11px;color:#64748B;">{t["footer"]}</span>',
    )

    b.write(out_path)
    print(f"Wrote {out_path}")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate pstack skills map .drawio files.")
    parser.add_argument("--lang", choices=["en", "zh", "all"], default="all", help="Language version to build.")
    args = parser.parse_args()
    langs = ["en", "zh"] if args.lang == "all" else [args.lang]
    for lang in langs:
        build(lang)


if __name__ == "__main__":
    main()
