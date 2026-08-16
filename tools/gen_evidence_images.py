# -*- coding: utf-8 -*-
"""基于真实运行数据生成运行证据可视化图，用于填入方案材料。

生成 4 张图到 docs/run-evidence/：
  1. worker-status.png        —— 5 个 Worker 运行状态（agt get workers 真实数据）
  2. dag-pipeline.png         —— DAG 四节点闭环流水线
  3. metrics-recovery.png     —— 指标恢复对比（before/after）
  4. rootcause-ranking.png    —— 根因候选置信度排序
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

# 中文字体
FONT_PATH = None
for fp in [
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]:
    if os.path.exists(fp):
        FONT_PATH = fp
        break
if FONT_PATH:
    font_manager.fontManager.addfont(FONT_PATH)
    FONT_NAME = font_manager.FontProperties(fname=FONT_PATH).get_name()
else:
    FONT_NAME = "DejaVu Sans"

plt.rcParams["font.family"] = FONT_NAME
plt.rcParams["axes.unicode_minus"] = False

OUT_DIR = "/workspace/opspilot-zero-demo/opspilot-zero-demo/docs/run-evidence"
os.makedirs(OUT_DIR, exist_ok=True)

NAVY = "#2A2F5B"
ORANGE = "#FF6B35"
BLUE = "#3E457E"
TEAL = "#10A5A5"
GREEN = "#1E8E5A"
GRAY = "#6B7280"
RED = "#C0392B"


def fig1_worker_status():
    """5 个 Worker 运行状态。"""
    workers = [
        ("opspilot-zero-demo-leader", "team_leader", "Running", ORANGE),
        ("alert-intake", "worker", "Running", BLUE),
        ("rca-analyst", "worker", "Running", BLUE),
        ("remediation-planner", "worker", "Running", BLUE),
        ("recovery-verifier", "worker", "Running", BLUE),
    ]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    for i, (name, role, status, color) in enumerate(workers):
        y = 4 - i
        ax.barh(y, 1, color=color, height=0.55, alpha=0.9)
        ax.text(0.02, y, f"  {name}", va="center", fontsize=11, color="white", fontweight="bold")
        ax.text(1.0, y, f"   {role}  ·  {status}", va="center", fontsize=10, color=NAVY)
    ax.set_xlim(0, 1.6)
    ax.set_ylim(-0.5, 4.9)
    ax.axis("off")
    ax.set_title("AgentTeams Worker 运行状态（agt get workers）", fontsize=15, color=NAVY, fontweight="bold", pad=12)
    fig.savefig(os.path.join(OUT_DIR, "worker-status.png"), dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig2_dag_pipeline():
    """DAG 四节点闭环流水线。"""
    nodes = [
        ("01 告警归并", "alert-intake", GREEN, "✅ 已完成"),
        ("02 根因分析", "rca-analyst", GREEN, "✅ 已完成"),
        ("03 修复计划", "remediation-planner", GREEN, "✅ 已完成"),
        ("04 恢复验证", "recovery-verifier", GREEN, "✅ 已完成"),
    ]
    fig, ax = plt.subplots(figsize=(12, 2.6))
    n = len(nodes)
    for i, (task, owner, color, status) in enumerate(nodes):
        x = i
        ax.add_patch(plt.Rectangle((x + 0.05, 0.3), 0.8, 1.4, color=color, alpha=0.9, zorder=3))
        ax.text(x + 0.45, 1.35, task, ha="center", va="center", fontsize=10.5, color="white", fontweight="bold", zorder=4)
        ax.text(x + 0.45, 0.75, f"@{owner}", ha="center", va="center", fontsize=9, color="white", zorder=4)
        ax.text(x + 0.45, 0.15, status, ha="center", va="center", fontsize=9, color="white", zorder=4)
        if i < n - 1:
            ax.annotate("", xy=(x + 1.05, 1.0), xytext=(x + 0.85, 1.0),
                        arrowprops=dict(arrowstyle="->", color=GRAY, lw=2))
    ax.set_xlim(-0.1, n + 0.1)
    ax.set_ylim(0, 1.9)
    ax.axis("off")
    ax.set_title("INC-1001 处置 DAG 流水线（TeamLeader 编排）", fontsize=15, color=NAVY, fontweight="bold", pad=8)
    fig.savefig(os.path.join(OUT_DIR, "dag-pipeline.png"), dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig3_metrics_recovery():
    """指标恢复对比。"""
    metrics = ["5xx 错误率(%)", "p99 延迟(ms)", "连接池活跃比"]
    before = [18.4, 6800, 0.99]
    after = [0.3, 420, 0.46]
    x = range(len(metrics))
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    b = ax.bar([i - 0.2 for i in x], before, 0.35, label="修复前", color=RED, alpha=0.85)
    a = ax.bar([i + 0.2 for i in x], after, 0.35, label="修复后", color=GREEN, alpha=0.85)
    ax.set_xticks(list(x))
    ax.set_xticklabels(metrics, fontsize=11)
    ax.set_ylabel("数值", fontsize=11)
    ax.legend(fontsize=11)
    ax.set_title("回滚 maxSize 8→50 后关键指标恢复", fontsize=14, color=NAVY, fontweight="bold", pad=10)
    for rect in list(b) + list(a):
        h = rect.get_height()
        ax.text(rect.get_x() + rect.get_width() / 2, h, f"{h}", ha="center", va="bottom", fontsize=9, color=NAVY)
    ax.grid(axis="y", alpha=0.3)
    fig.savefig(os.path.join(OUT_DIR, "metrics-recovery.png"), dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig4_rootcause_ranking():
    """根因候选置信度排序。"""
    candidates = [
        ("配置变更致连接池耗尽", 0.92),
        ("连接等待超时请求堆积", 0.65),
        ("客户端重试风暴", 0.35),
        ("应用连接泄漏", 0.20),
    ]
    names = [c[0] for c in candidates]
    confs = [c[1] for c in candidates]
    colors = [ORANGE, BLUE, BLUE, GRAY]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    bars = ax.barh(range(len(names))[::-1], confs, color=colors, alpha=0.9)
    ax.set_yticks(range(len(names))[::-1])
    ax.set_yticklabels(names, fontsize=11)
    ax.set_xlim(0, 1.0)
    ax.set_xlabel("置信度", fontsize=11)
    for r, c in zip(bars, confs):
        ax.text(c + 0.02, r.get_y() + r.get_height() / 2, f"{c:.2f}", va="center", fontsize=10, color=NAVY)
    ax.grid(axis="x", alpha=0.3)
    ax.set_title("根因候选置信度排序（rca-analyst）", fontsize=14, color=NAVY, fontweight="bold", pad=10)
    fig.savefig(os.path.join(OUT_DIR, "rootcause-ranking.png"), dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    fig1_worker_status()
    fig2_dag_pipeline()
    fig3_metrics_recovery()
    fig4_rootcause_ranking()
    print("DONE:", OUT_DIR)
