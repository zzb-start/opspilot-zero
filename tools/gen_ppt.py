# -*- coding: utf-8 -*-
"""OpsPilot Zero 初赛方案 PPT 生成器（严格对齐官方模板框架）。

模板结构（19 页，8 章）：
  1  封面
  2  P0 一页纸速览（作品简介 6 卡片）
  3  目录（8 章）
  4-5  第一章 场景与价值（25%）
  6-7  第二章 方案总览
  8-9  第三章 多 Agent 协同设计（25%）
  10-11 第四章 Skill 工程体系（25%）
  12-13 第五章 工程落地、运行验证与安全可审计（20%）
  14-15 第六章 开放/开源计划（5%）
  16-17 第七章 落地计划与进展
  18-19 第八章 团队介绍

配色（取自模板）：
  藏青 #2A2F5B  橙 #FF6B35  标题 #1B1F3B
  浅底 #E9EEFB  淡橙底 #FFEDE4  灰 #6B7280  占位灰 #9AA1B8
字体：微软雅黑
"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# ---- 模板配色 ----
NAVY = RGBColor(0x2A, 0x2F, 0x5B)      # 藏青 主背景
ORANGE = RGBColor(0xFF, 0x6B, 0x35)    # 橙 强调
TITLE = RGBColor(0x1B, 0x1F, 0x3B)     # 深色标题
CARD = RGBColor(0xE9, 0xEE, 0xFB)      # 浅蓝底卡片
CARD_ORANGE = RGBColor(0xFF, 0xED, 0xE4)  # 淡橙底
GRAY = RGBColor(0x6B, 0x72, 0x80)      # 正文灰
PLACEHOLDER = RGBColor(0x9A, 0xA1, 0xB8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
NAVY_LIGHT = RGBColor(0x34, 0x3A, 0x6B)  # 稍亮藏青（装饰圆）
FONT = "微软雅黑"

OUT = "/workspace/opspilot-zero-demo/opspilot-zero-demo/docs/OpsPilot-Zero-方案.pptx"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
SW = prs.slide_width
SH = prs.slide_height

PAGE_TOTAL = 19


def add_slide():
    return prs.slides.add_slide(BLANK)


def fill_bg(slide, color=WHITE):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color


def rect(slide, x, y, w, h, color, line=None, rounded=False):
    shp_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shp_type, x, y, w, h)
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(0.75)
    shp.shadow.inherit = False
    return shp


def circle(slide, x, y, d, color):
    shp = slide.shapes.add_shape(MSO_SHAPE.OVAL, x, y, d, d)
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def text(slide, x, y, w, h, content, size=14, bold=False, color=TITLE,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.0):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = content.split("\n")
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = ln
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = FONT
    return tb


def rich_text(slide, x, y, w, h, segments, size=14, align=PP_ALIGN.LEFT,
              anchor=MSO_ANCHOR.TOP, line_spacing=1.0):
    """segments: list of list of (txt, dict) —— 每个内层 list 是一行，元素是 run 片段。"""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for i, line_runs in enumerate(segments):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        for txt, fmt in line_runs:
            r = p.add_run()
            r.text = txt
            r.font.size = Pt(fmt.get("size", size))
            r.font.bold = fmt.get("bold", False)
            r.font.color.rgb = fmt.get("color", TITLE)
            r.font.name = FONT
    return tb


def page_number(slide, num):
    text(slide, Inches(12.33), Inches(7.0), Inches(0.6), Inches(0.3),
         str(num), size=10, color=GRAY)


# ---- 页眉元素 ----
def chapter_tag(slide, tag, title):
    """内容页顶部：章节小标签 + 大标题。"""
    text(slide, Inches(0.65), Inches(0.42), Inches(7.5), Inches(0.32),
         tag, size=12, bold=False, color=ORANGE)
    text(slide, Inches(0.65), Inches(0.72), Inches(8.2), Inches(0.7),
         title, size=29, bold=True, color=TITLE)


def score_badge(slide, dim_name, pct):
    """右上角评分维度标签（淡橙底 + 橙色百分比块）。"""
    rect(slide, Inches(7.78), Inches(0.50), Inches(4.90), Inches(0.86), CARD_ORANGE, rounded=True)
    text(slide, Inches(8.00), Inches(0.60), Inches(3.40), Inches(0.26),
         "对应评分维度", size=10, color=ORANGE)
    text(slide, Inches(8.00), Inches(0.84), Inches(3.40), Inches(0.44),
         dim_name, size=12.5, bold=True, color=TITLE)
    rect(slide, Inches(11.53), Inches(0.68), Inches(0.95), Inches(0.50), ORANGE, rounded=True)
    text(slide, Inches(11.53), Inches(0.68), Inches(0.95), Inches(0.50),
         pct, size=15, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)


def section_divider(chapter_no, chapter_name, dim_name=None, pct=None):
    """章节过渡页（居中标题）。"""
    s = add_slide()
    fill_bg(s)
    text(s, Inches(0.65), Inches(3.24), Inches(7.5), Inches(0.32),
         chapter_no, size=12, color=ORANGE)
    text(s, Inches(0.65), Inches(3.54), Inches(8.2), Inches(0.7),
         chapter_name, size=29, bold=True, color=TITLE)
    if dim_name:
        score_badge(s, dim_name, pct)
    page_number(s, 4)
    return s


def guide_text(slide, content):
    """内容页顶部的引导说明文字。"""
    text(slide, Inches(0.57), Inches(1.32), Inches(8.76), Inches(0.71),
         content, size=12, color=GRAY)


# ============================================================
# SLIDE 1 —— 封面
# ============================================================
s = add_slide()
fill_bg(s, NAVY)
# 装饰圆（模板有 3 个角落圆形，稍亮色形成层次）
circle(s, Inches(10.30), Inches(-1.40), Inches(4.50), NAVY_LIGHT)
circle(s, Inches(11.60), Inches(4.60), Inches(3.20), NAVY_LIGHT)
circle(s, Inches(-0.90), Inches(5.40), Inches(3.00), NAVY_LIGHT)

text(s, Inches(0.65), Inches(1.70), Inches(8.0), Inches(0.4),
     "GOAI 世界人工智能开源大赛", size=15, color=ORANGE)
text(s, Inches(0.65), Inches(2.15), Inches(9.5), Inches(1.9),
     "OpsPilot Zero\n零人工运维多 Agent 闭环", size=44, bold=True, color=WHITE, line_spacing=1.1)
text(s, Inches(0.65), Inches(4.30), Inches(6.67), Inches(0.35),
     "Agent Infra 新智基座 初赛 · 方案 PPT", size=15, color=ORANGE)
text(s, Inches(0.65), Inches(6.75), Inches(8.0), Inches(0.35),
     "告警聚合 → 根因定位 → 修复执行 → 恢复验证 → 事故复盘", size=12, color=RGBColor(0xAE, 0xB6, 0xD6))

# ============================================================
# SLIDE 2 —— P0 一页纸速览（作品简介 6 卡片）
# ============================================================
s = add_slide()
fill_bg(s)
text(s, Inches(0.65), Inches(0.42), Inches(7.5), Inches(0.32),
     "P0 · 一页纸速览", size=12, color=ORANGE)
text(s, Inches(0.65), Inches(0.72), Inches(8.2), Inches(0.7),
     "作品简介", size=29, bold=True, color=TITLE)

cards = [
    ("项目名称", "OpsPilot Zero",
     "基于 AgentTeams 的零人工运维多 Agent 闭环，为 SRE 团队自动处置生产故障。"),
    ("问题与场景", "告警风暴 · 定位缓慢 · 审批链长",
     "SRE 面对多源告警淹没、根因定位耗时小时级、高风险操作审批拖长恢复窗口、事故经验难沉淀。"),
    ("核心解决方案", "1 Leader + 4 业务 Agent 闭环",
     "用 AgentTeams 编排「告警聚合→根因定位→修复执行→恢复验证→复盘」，Skill 抽象能力、证据驱动决策、风险分级执行。"),
    ("创新点与差异化", "证据链强制 · 五态状态机 · 风险闸门",
     "① 根因必须多源证据互证并量化置信度；② observed/inferred/proposed/executed/verified 五态防漂移；③ L0-L3 风险闸门分离自动执行与审批。"),
    ("开放 / 复用价值", "AgentSpec/Skill/场景结构化资产",
     "Skill、AgentSpec、TeamSpec、事故场景均可发布到 Nacos AI Registry，跨团队、跨云复用。"),
    ("当前进展", "真实 AgentTeams 跑通全闭环",
     "已在真实 AgentTeams 环境跑通 INC-1001 完整闭环（5 Worker 真实 LLM 协作 + 风险分级自动执行）；另有可独立运行的 engine 引擎 + Web API + 两起事故场景。"),
]
positions = [
    (Inches(0.65), Inches(2.15)), (Inches(4.76), Inches(2.15)), (Inches(8.87), Inches(2.15)),
    (Inches(0.65), Inches(4.13)), (Inches(4.76), Inches(4.13)), (Inches(8.87), Inches(4.13)),
]
for i, (title, sub, body) in enumerate(cards):
    x, y = positions[i]
    rect(s, x, y, Inches(3.81), Inches(1.70), CARD, rounded=True)
    circle(s, x + Inches(0.28), y + Inches(0.28), Inches(0.16), ORANGE)
    text(s, x + Inches(0.55), y + Inches(0.18), Inches(3.06), Inches(0.36),
         title, size=15, bold=True, color=TITLE)
    text(s, x + Inches(0.28), y + Inches(0.60), Inches(3.31), Inches(0.42),
         sub, size=11.5, bold=True, color=GRAY)
    text(s, x + Inches(0.28), y + Inches(1.02), Inches(3.35), Inches(0.62),
         body, size=9.5, color=GRAY, line_spacing=1.05)
page_number(s, 3)

# ============================================================
# SLIDE 3 —— 目录
# ============================================================
s = add_slide()
fill_bg(s, NAVY)
circle(s, Inches(10.60), Inches(-1.50), Inches(4.50), NAVY_LIGHT)
circle(s, Inches(-1.00), Inches(5.20), Inches(3.20), NAVY_LIGHT)
text(s, Inches(0.65), Inches(1.15), Inches(10.0), Inches(0.7),
     "目录", size=30, bold=True, color=WHITE)
toc = [
    ("1", "场景与价值"),
    ("2", "方案总览"),
    ("3", "多 Agent 协同设计"),
    ("4", "Skills 工具体系"),
    ("5", "工程落地、运行验证与安全可审计"),
    ("6", "开源开放计划"),
    ("7", "落地计划与进展"),
    ("8", "Demo 视频（如有）"),
]
toc_pos = [
    (Inches(0.65), Inches(2.25)), (Inches(6.92), Inches(2.25)),
    (Inches(0.65), Inches(3.39)), (Inches(6.92), Inches(3.39)),
    (Inches(0.65), Inches(4.53)), (Inches(6.92), Inches(4.53)),
    (Inches(0.65), Inches(5.67)), (Inches(6.92), Inches(5.67)),
]
for i, (num, name) in enumerate(toc):
    x, y = toc_pos[i]
    rect(s, x, y, Inches(5.77), Inches(0.86), NAVY, rounded=True)
    # 序号圆圈
    circle(s, x + Inches(0.22), y + Inches(0.27), Inches(0.32), ORANGE)
    text(s, x + Inches(0.22), y + Inches(0.27), Inches(0.32), Inches(0.32),
         num, size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + Inches(0.68), y + Inches(0.18), Inches(4.92), Inches(0.5),
         name, size=18, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)

# ============================================================
# SLIDE 4 —— 第一章 章节页
# ============================================================
section_divider("第一章", "场景与价值", "场景价值与行业可复制性", "25%")

# ============================================================
# SLIDE 5 —— 第一章 场景与价值（内容）
# ============================================================
s = add_slide()
fill_bg(s)
chapter_tag(s, "第一章", "场景与价值")
guide_text(s, "目标用户：企业 SRE / 运维 / 平台工程团队。核心痛点：告警降噪靠经验、根因定位耗时、高风险操作审批链长、事故经验难以沉淀复用。")

# 左侧：痛点 → 价值
rect(s, Inches(0.37), Inches(2.20), Inches(6.08), Inches(3.60), CARD, rounded=True)
text(s, Inches(0.62), Inches(2.40), Inches(5.6), Inches(0.4),
     "真实场景与核心痛点", size=15, bold=True, color=TITLE)
pain = [
    "告警风暴：200+ 条/天，误报率高，人工逐条比对降噪",
    "定位缓慢：翻日志/查 Trace/对变更，MTTR 以小时计",
    "审批链长：高风险操作需多层审批，恢复窗口被拉长",
    "经验难复用：复盘靠人肉，处置经验无法沉淀为能力",
]
for i, p in enumerate(pain):
    y = Inches(2.90) + Inches(0.62) * i
    circle(s, Inches(0.62), y + Inches(0.06), Inches(0.14), ORANGE)
    text(s, Inches(0.88), y, Inches(5.4), Inches(0.5), p, size=12, color=TITLE)

# 右侧：价值
rect(s, Inches(6.70), Inches(2.20), Inches(6.20), Inches(3.60), CARD, rounded=True)
text(s, Inches(6.95), Inches(2.40), Inches(5.7), Inches(0.4),
     "可量化的价值收益", size=15, bold=True, color=TITLE)
value = [
    ("MTTR", "从 40 min 降至 5 min 以内（目标）"),
    ("告警误报", "多证据投票降噪，误报率降 85%（目标）"),
    ("定位质量", "根因置信度量化，证据链可追溯可审计"),
    ("人工成本", "低风险动作自动执行，专家聚焦高风险决策"),
    ("知识沉淀", "Skill/Runbook 版本化，跨事故跨团队复用"),
]
for i, (k, v) in enumerate(value):
    y = Inches(2.90) + Inches(0.62) * i
    text(s, Inches(6.95), y, Inches(1.5), Inches(0.5), k, size=12, bold=True, color=ORANGE)
    text(s, Inches(8.45), y, Inches(4.3), Inches(0.5), v, size=12, color=TITLE)

text(s, Inches(0.37), Inches(6.00), Inches(12.5), Inches(0.4),
     "行业可复制性：告警聚合、根因定位、变更审批是跨行业通用运维场景，可复制到电商、金融、互联网、云服务商等所有依赖复杂微服务架构的企业。",
     size=12, color=GRAY)
page_number(s, 5)

# ============================================================
# SLIDE 6 —— 第二章 章节页
# ============================================================
section_divider("第二章", "方案总览")

# ============================================================
# SLIDE 7 —— 第二章 方案总览（架构图）
# ============================================================
s = add_slide()
fill_bg(s)
chapter_tag(s, "第二章 · 承上启下", "方案总览")
guide_text(s, "一张架构图呈现整体方案：端到端主流程 + 关键技术选型。自上而下四层：协同编排层 → Agent 职能层 → Skill 能力层 → 工具/数据连接层。")

layers = [
    ("协同编排层", NAVY, "AgentTeams（Hiclaw）：Manager 治理 · TeamLeader 调度 · Matrix 房间上下文 · 状态追踪", WHITE),
    ("Agent 职能层", RGBColor(0x3E, 0x45, 0x7E), "TeamLeader → Alert Intake → RCA Analyst → Remediation Planner → Recovery Verifier", WHITE),
    ("Skill 能力层", RGBColor(0x52, 0x5A, 0x9E), "alert-fusion · impact-mapping · log-trace-rca · data-advisor · remediation-plan · risk-guard · recovery-verify", WHITE),
    ("工具/数据连接层", RGBColor(0x6B, 0x74, 0xBE), "监控 · 日志 · Trace · 配置(Nacos) · 数据库 · 探针 · 工单 · Runbook（HTTP 等价契约 → 迁移 MCP）", WHITE),
]
y = Inches(2.0)
for name, color, desc, tc in layers:
    rect(s, Inches(1.0), y, Inches(11.3), Inches(0.95), color, rounded=True)
    text(s, Inches(1.25), y + Inches(0.12), Inches(2.2), Inches(0.7),
         name, size=15, bold=True, color=tc, anchor=MSO_ANCHOR.MIDDLE)
    text(s, Inches(3.55), y + Inches(0.12), Inches(8.5), Inches(0.7),
         desc, size=11, color=tc, anchor=MSO_ANCHOR.MIDDLE)
    y += Inches(1.10)

# 右侧治理纵条
rect(s, Inches(0.55), Inches(2.0), Inches(0.35), Inches(4.25), ORANGE)
text(s, Inches(0.55), Inches(6.40), Inches(11.3), Inches(0.4),
     "治理与数据底座（规划）：Higress AI 网关（鉴权/路由/限流/观测）· Nacos（Registry）· PolarDB（向量/长记忆）· RocketMQ（事件）· AgentScope Studio（可观测）",
     size=11, color=GRAY)
page_number(s, 5)

# ============================================================
# SLIDE 8 —— 第三章 章节页
# ============================================================
section_divider("第三章", "多 Agent 协同设计", "多 Agent 协同与自主闭环能力", "25%")

# ============================================================
# SLIDE 9 —— 第三章 多 Agent 协同设计（分工 + 闭环）
# ============================================================
s = add_slide()
fill_bg(s)
chapter_tag(s, "第三章", "多 Agent 协同设计")
guide_text(s, "覆盖 Agent 分工、任务拆解、上下文传递与状态流转、异常与冲突处理，以及高风险动作的安全边界。核心原则：职责分离，调查/决策/验证由不同 Agent 承担。")

# 左：Agent 分工流水线
rect(s, Inches(0.57), Inches(2.20), Inches(5.78), Inches(4.30), CARD, rounded=True)
text(s, Inches(0.82), Inches(2.36), Inches(5.3), Inches(0.4),
     "Agent 分工与任务拆解", size=14, bold=True, color=TITLE)
agents = [
    ("TeamLeader", "任务接收、拆解、状态追踪、报告汇总", ORANGE),
    ("Alert Intake", "告警聚合降噪、影响面、严重等级", RGBColor(0x52, 0x5A, 0x9E)),
    ("RCA Analyst", "根因定位、证据链、置信度排序", RGBColor(0x52, 0x5A, 0x9E)),
    ("Remediation Planner", "修复规划、风险分级、审批计划", RGBColor(0x52, 0x5A, 0x9E)),
    ("Recovery Verifier", "执行 L0/L1、验证恢复、复盘", RGBColor(0x52, 0x5A, 0x9E)),
]
for i, (name, desc, c) in enumerate(agents):
    y = Inches(2.82) + Inches(0.68) * i
    rect(s, Inches(0.82), y, Inches(1.9), Inches(0.55), c, rounded=True)
    text(s, Inches(0.82), y, Inches(1.9), Inches(0.55), name, size=11.5,
         bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, Inches(2.85), y + Inches(0.03), Inches(3.4), Inches(0.5),
         desc, size=10.5, color=TITLE, anchor=MSO_ANCHOR.MIDDLE)

# 右：闭环八环节
rect(s, Inches(6.60), Inches(2.20), Inches(6.20), Inches(4.30), CARD, rounded=True)
text(s, Inches(6.85), Inches(2.36), Inches(5.7), Inches(0.4),
     "端到端闭环（8 环节 → AgentTeams 能力）", size=14, bold=True, color=TITLE)
loop = [
    ("任务输入", "Team 房间 @ 提及"),
    ("任务拆解", "TeamLeader 分发"),
    ("上下文传递", "Input/Output Contract"),
    ("工具调用", "Skill + 等价契约"),
    ("结果验证", "after 指标 + 探针"),
    ("证据沉淀", "evidence_refs + Trace"),
    ("审批回滚", "L0-L3 风险闸门"),
    ("经验沉淀", "Registry 版本化"),
]
for i, (k, v) in enumerate(loop):
    col = i % 2
    row = i // 2
    x = Inches(6.85) + Inches(3.0) * col
    y = Inches(2.82) + Inches(0.85) * row
    rect(s, x, y, Inches(2.85), Inches(0.72), WHITE, rounded=True, line=RGBColor(0xD5, 0xDC, 0xF0))
    text(s, x + Inches(0.15), y + Inches(0.08), Inches(2.6), Inches(0.3),
         k, size=11.5, bold=True, color=NAVY)
    text(s, x + Inches(0.15), y + Inches(0.40), Inches(2.6), Inches(0.28),
         v, size=9.5, color=GRAY)

# ============================================================
# SLIDE 10 —— 第四章 章节页
# ============================================================
section_divider("第四章", "Skill 工程体系", "Skill 工程体系与生态复用", "25%")

# ============================================================
# SLIDE 11 —— 第四章 Skill 工程体系（清单 + 规格）
# ============================================================
s = add_slide()
fill_bg(s)
chapter_tag(s, "第四章 · 本赛题必选项", "Skill 工程体系")
guide_text(s, "覆盖 Skill 清单与任务覆盖、单个 Skill 规格（输入输出/依赖/失败处理）、复用性、生命周期管理，以及对官方 Skills 的复用。")
score_badge(s, "Skill 工程体系与生态复用", "25%")

skills = [
    ("alert-fusion", "告警聚合降噪", "alert-intake", "客诉/告警/指标 → 事故候选"),
    ("impact-mapping", "影响面与分级", "alert-intake", "告警簇 → 影响面/严重等级"),
    ("log-trace-rca", "证据驱动根因", "rca-analyst", "多源遥测 → 根因候选+置信度"),
    ("data-advisor", "遥测采集建议", "rca/recovery", "证据缺口 → 采集建议"),
    ("remediation-plan", "修复/验证/回滚计划", "remediation-planner", "根因 → 修复/回滚计划"),
    ("risk-guard", "L0-L3 风险门控", "remediation-planner", "动作 → 风险分级决策"),
    ("recovery-verify", "恢复验证复盘", "recovery-verifier", "after指标 → 恢复结论+复盘"),
]
y = Inches(2.15)
for name, desc, owner, io in skills:
    rect(s, Inches(0.65), y, Inches(2.5), Inches(0.62), NAVY, rounded=True)
    text(s, Inches(0.75), y + Inches(0.06), Inches(2.3), Inches(0.5),
         name, size=11.5, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    rect(s, Inches(3.25), y, Inches(2.4), Inches(0.62), CARD)
    text(s, Inches(3.35), y + Inches(0.06), Inches(2.2), Inches(0.5),
         desc, size=11, color=TITLE, anchor=MSO_ANCHOR.MIDDLE)
    rect(s, Inches(5.75), y, Inches(1.95), Inches(0.62), WHITE, line=RGBColor(0xD5, 0xDC, 0xF0))
    text(s, Inches(5.85), y + Inches(0.06), Inches(1.75), Inches(0.5),
         owner, size=10, color=GRAY, anchor=MSO_ANCHOR.MIDDLE)
    rect(s, Inches(7.80), y, Inches(4.90), Inches(0.62), CARD)
    text(s, Inches(7.90), y + Inches(0.06), Inches(4.7), Inches(0.5),
         io, size=10, color=TITLE, anchor=MSO_ANCHOR.MIDDLE)
    y += Inches(0.70)

text(s, Inches(0.65), Inches(7.05), Inches(12.0), Inches(0.4),
     "每个 Skill 含：适用条件 / 输入输出契约 / 失败处理 / 安全边界（Guardrails）/ 复用价值，并沉淀为 Nacos AI Registry 资源（dev/stable/rollback 版本标签）。",
     size=11, color=GRAY)

# ============================================================
# SLIDE 12 —— 第五章 章节页
# ============================================================
section_divider("第五章", "工程落地、运行验证与安全可审计", "工程落地与安全可审计", "20%")

# ============================================================
# SLIDE 13 —— 第五章 工程落地与安全可审计（四宫格）
# ============================================================
s = add_slide()
fill_bg(s)
chapter_tag(s, "第五章", "工程落地、运行验证与安全可审计")
guide_text(s, "覆盖可运行性、运行证据、可观测与检索链路、安全治理机制，以及云产品选型的必要性与边界。")

grid = [
    ("可运行性", "真实 AgentTeams 环境跑通全闭环：5 Worker（1 TeamLeader + 4 业务）全部 Running，deepseek-v4-flash 真实 LLM；另有可独立运行的 engine/ 引擎 + Web API；两起事故闭环。"),
    ("运行证据", "证据链强制：RCA 结论必须回到工具证据（日志/Trace/配置/指标），置信度 0.92 + 排除性证据；五态状态机 observed/inferred/proposed/executed/verified 防止结论漂移。"),
    ("可观测与检索", "Trace 覆盖 LLM 推理/Skill/MCP 调用；AgentScope Studio 可视化；规划 PolarDB 向量 RAG 检索 Runbook 与历史事故；Nacos Registry 版本化检索 Skill。"),
    ("安全治理", "风险闸门 L0-L3：L1 自动回滚、L2/L3 仅生成审批计划；权限矩阵（RCA 只读 / Planner 只出计划 / DDL 受控执行端）；工具密钥经 Higress 网关统一治理。"),
]
grid_pos = [
    (Inches(0.65), Inches(2.20)), (Inches(6.85), Inches(2.20)),
    (Inches(0.65), Inches(4.55)), (Inches(6.85), Inches(4.55)),
]
titles = ["可运行性", "运行证据", "可观测与检索", "安全治理"]
for i, (t, body) in enumerate(grid):
    x, y = grid_pos[i]
    rect(s, x, y, Inches(5.85), Inches(2.15), CARD, rounded=True)
    rect(s, x, y, Inches(5.85), Inches(0.5), NAVY, rounded=True)
    text(s, x + Inches(0.2), y + Inches(0.06), Inches(5.4), Inches(0.4),
         t, size=14, bold=True, color=WHITE)
    text(s, x + Inches(0.2), y + Inches(0.62), Inches(5.45), Inches(1.45),
         body, size=11, color=TITLE, line_spacing=1.1)

# ============================================================
# SLIDE 14 —— 第五章附：运行证据（真实 AgentTeams 运行截图）
# ============================================================
EVIDENCE_DIR = "/workspace/opspilot-zero-demo/opspilot-zero-demo/docs/run-evidence"


def add_picture(slide, path, x, y, w=None, h=None):
    """插入图片，保持宽高比。"""
    from PIL import Image
    with Image.open(path) as im:
        iw, ih = im.size
    if w is None and h is None:
        w = Inches(6)
    if w is not None and h is None:
        h = Emu(int(w * ih / iw))
    elif h is not None and w is None:
        w = Emu(int(h * iw / ih))
    slide.shapes.add_picture(path, x, y, width=w, height=h)


# 证据页 1：Worker 状态 + DAG 流水线
s = add_slide()
fill_bg(s)
chapter_tag(s, "第五章 · 运行证据", "真实 AgentTeams 运行实证（一）")
guide_text(s, "以下为真实 AgentTeams 环境中 INC-1001 事故处置的运行截图：5 个 Worker 全部 Running，DAG 四节点闭环全部完成。")

w1 = os.path.join(EVIDENCE_DIR, "worker-status.png")
w2 = os.path.join(EVIDENCE_DIR, "dag-pipeline.png")
if os.path.exists(w1):
    add_picture(s, w1, Inches(0.65), Inches(2.20), w=Inches(5.9))
    text(s, Inches(0.65), Inches(6.05), Inches(5.9), Inches(0.4),
         "图 1：5 个 Worker 运行状态（team_leader + 4 worker）", size=11, color=GRAY, align=PP_ALIGN.CENTER)
if os.path.exists(w2):
    add_picture(s, w2, Inches(6.85), Inches(2.20), w=Inches(5.9))
    text(s, Inches(6.85), Inches(6.05), Inches(5.9), Inches(0.4),
         "图 2：INC-1001 处置 DAG 四节点闭环", size=11, color=GRAY, align=PP_ALIGN.CENTER)
page_number(s, 9)

# 证据页 2：指标恢复 + 根因排序
s = add_slide()
fill_bg(s)
chapter_tag(s, "第五章 · 运行证据", "真实 AgentTeams 运行实证（二）")
guide_text(s, "回滚 db.pool.maxSize 8→50 后关键指标全部恢复；rca-analyst 输出带置信度的根因候选排序与排除性证据。")

w3 = os.path.join(EVIDENCE_DIR, "metrics-recovery.png")
w4 = os.path.join(EVIDENCE_DIR, "rootcause-ranking.png")
if os.path.exists(w3):
    add_picture(s, w3, Inches(0.65), Inches(2.20), w=Inches(5.9))
    text(s, Inches(0.65), Inches(6.05), Inches(5.9), Inches(0.4),
         "图 3：修复后关键指标恢复（5xx 18.4%→0.3% 等）", size=11, color=GRAY, align=PP_ALIGN.CENTER)
if os.path.exists(w4):
    add_picture(s, w4, Inches(6.85), Inches(2.20), w=Inches(5.9))
    text(s, Inches(6.85), Inches(6.05), Inches(5.9), Inches(0.4),
         "图 4：根因候选置信度排序（0.92 确认）", size=11, color=GRAY, align=PP_ALIGN.CENTER)
page_number(s, 10)

# ============================================================
# SLIDE 16 —— 第六章 章节页
# ============================================================
section_divider("第六章", "开放 / 开源计划", "开放 / 开源贡献", "5%")

# ============================================================
# SLIDE 15 —— 第六章 开放/开源计划
# ============================================================
s = add_slide()
fill_bg(s)
chapter_tag(s, "第六章", "开放 / 开源计划")
guide_text(s, "覆盖可复用成果、接口契约与文档示例，以及开源协议与第三方依赖。")

opens = [
    ("可复用成果", "7 个 Skill（含输入输出契约 + Guardrails）、4 份 AgentSpec、TeamSpec、2 组事故场景、工具契约目录（tool_catalog.json），均为结构化资产，可直接迁移复用。"),
    ("接口契约", "HTTP 等价工具契约统一 `POST /tools/{scenario_id}/{tool}.{fn}`，每个工具声明 `future_mcp_mapping`，迁移到 MCP 仅需协议适配，无需重设计调用链。"),
    ("开源协议", "主仓库拟采用 Apache-2.0；依赖 AgentTeams（Hiclaw）开源框架、QwenPaw 运行时，均遵循上游开源协议，第三方依赖清单在 README 中完整声明。"),
    ("社区共建", "规划开源 Skill 市场：接受社区贡献告警降噪、RCA、恢复验证类 Skill；提供 Skill 编写规范与示例；通过 Nacos AI Registry 分发。"),
]
y = Inches(2.20)
for t, body in opens:
    rect(s, Inches(0.65), y, Inches(2.4), Inches(1.05), NAVY, rounded=True)
    text(s, Inches(0.75), y + Inches(0.15), Inches(2.2), Inches(0.7),
         t, size=13, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    rect(s, Inches(3.20), y, Inches(9.50), Inches(1.05), CARD)
    text(s, Inches(3.45), y + Inches(0.12), Inches(9.0), Inches(0.8),
         body, size=11, color=TITLE, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.1)
    y += Inches(1.20)

# ============================================================
# SLIDE 16 —— 第七章 章节页
# ============================================================
section_divider("第七章 · 对应「当前进展」与整体可行性", "落地计划与进展")

# ============================================================
# SLIDE 17 —— 第七章 落地计划与进展
# ============================================================
s = add_slide()
fill_bg(s)
chapter_tag(s, "第七章 · 对应「当前进展」与整体可行性", "落地计划与进展")
guide_text(s, "覆盖当前进展、里程碑与落地计划，以及风险控制。")
page_number(s, 10)

# 左：里程碑时间线
rect(s, Inches(0.65), Inches(2.20), Inches(5.9), Inches(4.30), CARD, rounded=True)
text(s, Inches(0.90), Inches(2.36), Inches(5.4), Inches(0.4),
     "里程碑与落地计划", size=14, bold=True, color=TITLE)
mile = [
    ("初赛（当前）", "真实 AgentTeams 跑通全闭环 + 独立引擎 + Web API", True),
    ("初赛（当前）", "5 Worker 真实 LLM（deepseek-v4-flash）协作", True),
    ("复赛", "真实 MCP Server / Higress MCP 代理接入", False),
    ("复赛", "Nacos Registry 动态加载 Skill/AgentSpec", False),
    ("决赛", "PolarDB 向量 RAG + RocketMQ 事件驱动", False),
    ("决赛", "可观测埋点 + 离线评估体系", False),
]
for i, (k, v, done) in enumerate(mile):
    y = Inches(2.86) + Inches(0.68) * i
    c = ORANGE if done else RGBColor(0x52, 0x5A, 0x9E)
    circle(s, Inches(0.90), y + Inches(0.08), Inches(0.18), c)
    text(s, Inches(1.20), y, Inches(1.6), Inches(0.5), k, size=11.5, bold=True, color=TITLE)
    text(s, Inches(2.85), y + Inches(0.02), Inches(3.6), Inches(0.5), v, size=10.5, color=GRAY)

# 右：风险控制
rect(s, Inches(6.80), Inches(2.20), Inches(5.90), Inches(4.30), CARD, rounded=True)
text(s, Inches(7.05), Inches(2.36), Inches(5.4), Inches(0.4),
     "风险控制", size=14, bold=True, color=TITLE)
risks = [
    ("幻觉风险", "证据链强制 + 置信度量化，无证据结论标记为假设"),
    ("越权执行", "L0-L3 风险闸门，破坏性动作永不自动执行"),
    ("状态漂移", "五态状态机区分建议/已执行/已验证"),
    ("工具故障", "3 次退避重试，降级为只读/转人工"),
    ("版本兼容", "锁定 AgentTeams 版本，文档/镜像/Skill 同源"),
]
for i, (k, v) in enumerate(risks):
    y = Inches(2.86) + Inches(0.68) * i
    circle(s, Inches(7.05), y + Inches(0.08), Inches(0.14), RGBColor(0xC0, 0x39, 0x2B))
    text(s, Inches(7.30), y, Inches(1.4), Inches(0.5), k, size=11.5, bold=True, color=TITLE)
    text(s, Inches(8.75), y + Inches(0.02), Inches(3.8), Inches(0.5), v, size=10.5, color=GRAY)

# ============================================================
# SLIDE 18 —— 第八章 章节页
# ============================================================
section_divider("第八章 ·", "团队介绍")

# ============================================================
# SLIDE 19 —— 第八章 团队介绍
# ============================================================
s = add_slide()
fill_bg(s)
chapter_tag(s, "第八章 ", "团队介绍")
text(s, Inches(0.65), Inches(1.66), Inches(10.43), Inches(5.55),
     "可从以下方面介绍团队基本情况：\n\n"
     "1. 成员背景：\n基本背景信息（学校/公司、岗位/专业）\n每位成员的核心技能（技术、专业领域）\n\n"
     "2. 团队分工：\n列出每位核心成员的角色\n\n"
     "3. 团队成果：\n过往项目经历 / 获奖经历\n作品合集链接",
     size=14, color=TITLE, line_spacing=1.4)
page_number(s, 11)

# ============================================================
os.makedirs(os.path.dirname(OUT), exist_ok=True)
prs.save(OUT)
with open("/workspace/opspilot-zero-demo/opspilot-zero-demo/docs/_gen_result.txt", "w") as f:
    f.write("saved:%s slides:%d" % (OUT, len(prs.slides._sldIdLst)))
print("DONE")
