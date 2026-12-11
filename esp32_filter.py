#!/usr/bin/env python3
"""把抓取到的候选仓库过滤为“用 ESP32 开发板开发的机器人”项目。
输入 esp32_raw.json（fetch_esp32.py 合并去重后的候选），输出 esp32_repos.json（保留，按 star 降序）
和 esp32_excluded.json（排除项及原因）。人工复核的覆盖决定放在 esp32_overrides.json。"""
import json, os, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))
def P(f): return os.path.join(BASE, f)

ESP_RE = re.compile(r"esp[\s\-_]?32|esp32[\s\-_]?(s2|s3|c2|c3|c5|c6|p4|h2)|m5stack|m5stick|xiao[\s\-_]?esp32|lilygo|ttgo", re.I)
# 物理机器人形态 / 机器人相关词
ROBOT_RE = re.compile(
    r"robot|robotic|机器人|機械人|机械臂|機器手臂|机械手|機器手|小车|小車|人形|四足|六足|蜘蛛|平衡车|平衡車|机器狗|機器狗|"
    r"humanoid|quadruped|quadpod|hexapod|spider|biped|bipedal|rover|walker|walking|legged|manipulator|"
    r"self[\s\-_]?balanc|balanc(ing|er)|wheel[\s\-_]?legged|otto|sumo|micromouse|line[\s\-_]?follow|maze[\s\-_]?solv|"
    r"desk[\s\-_]?buddy|companion|robotarm|robot[\s\-_]?arm|arm[\s\-_]?robot|rob[oôó]t|roboter|robotique|robótica|robotica|"
    r"\barm\b|gripper|animatronic| cobot|tank|car\b|vehicle|小车|机器", re.I)
STRONG_ROBOT_RE = re.compile(
    r"robot|robotic|机器人|机械臂|机械手|小车|humanoid|quadruped|quadpod|hexapod|spider|biped|rover|legged|"
    r"manipulator|self[\s\-_]?balanc|otto|rob[oôó]t|roboter", re.I)

# 明确不是 ESP32 实体机器人的类型
SOFTWARE_BOT_RE = re.compile(r"discord bot|telegram bot hosted|twitter bot|reddit bot|trading bot", re.I)
NON_ROBOT_RE = re.compile(r"coding agents?\b.*harness|harness for coding|awesome list|curated list", re.I)
PORTFOLIO_RE = re.compile(r"\.github\.io$|^(personal[-_ ])?portfolio\b|\bportfolio\b.*\b(journey|documenting)|github portfolio", re.I)
FLIGHT_RE = re.compile(r"flight[\s\-_]?controller|quadcopter|\bdrone\b|无人机", re.I)
LIST_RE = re.compile(r"^\s*awesome\b|\bawesome[\s\-_]", re.I)

def text_of(x):
    return " ".join([x["full_name"].split("/", 1)[1].replace("_", " ").replace("-", " "),
                     x.get("description") or "", " ".join(x.get("topics") or [])])

def classify(x):
    """返回 (keep: bool, reason: str)"""
    t = text_of(x)
    name = x["full_name"].split("/", 1)[1]
    if not ESP_RE.search(t):
        return False, "未提及 ESP32"
    if SOFTWARE_BOT_RE.search(t):
        return False, "软件机器人/聊天机器人（Discord、Telegram 等 bot），不是实体机器人"
    if NON_ROBOT_RE.search(x.get("description") or ""):
        return False, "软件工具（如编程智能体框架），不是实体机器人"
    if PORTFOLIO_RE.search(name) or PORTFOLIO_RE.search(x.get("description") or ""):
        return False, "个人作品集/主页，不是机器人项目"
    if FLIGHT_RE.search(t) and not STRONG_ROBOT_RE.search(t):
        return False, "无人机/飞控项目，不是地面机器人"
    if LIST_RE.search(name) or LIST_RE.search(x.get("description") or ""):
        return False, "awesome 资源列表"
    if not ROBOT_RE.search(t):
        return False, "与机器人无关"
    return True, ""

def main():
    raw = json.load(open(P("esp32_raw.json")))
    overrides = json.load(open(P("esp32_overrides.json"))) if os.path.exists(P("esp32_overrides.json")) else {}
    keep, excl = [], []
    for x in raw:
        ok, reason = classify(x)
        ov = overrides.get(x["full_name"])
        if ov is not None:
            ok, reason = (True, "") if ov.get("keep") else (False, ov.get("reason", "人工复核排除"))
        (keep if ok else excl).append(dict(x, **({} if ok else {"exclude_reason": reason})))
    keep.sort(key=lambda x: (-x["stargazers_count"], x["full_name"].lower()))
    for i, x in enumerate(keep): x["rank"] = i + 1
    json.dump(keep, open(P("esp32_repos.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(excl, open(P("esp32_excluded.json"), "w"), ensure_ascii=False, indent=1)
    from collections import Counter
    print("raw", len(raw), "keep", len(keep), "excluded", len(excl))
    print(Counter(x["exclude_reason"] for x in excl))

if __name__ == "__main__":
    main()
