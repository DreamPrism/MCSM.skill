from __future__ import annotations

import json
from typing import Any

INSTANCE_STATUS = {
    -1: "忙碌",
    0: "已停止",
    1: "停止中",
    2: "启动中",
    3: "运行中",
}


def status_name(value: Any) -> str:
    try:
        return INSTANCE_STATUS[int(value)]
    except (TypeError, ValueError, KeyError):
        return "未知"


def print_json(data: Any) -> None:
    print(json.dumps(data, ensure_ascii=False, default=str, indent=2))


def table(title: str, columns: list[str], rows: list[dict[str, Any]]) -> None:
    print(f"{title}: {len(rows)} 条")
    if not rows:
        return
    for index, row in enumerate(rows, 1):
        values = []
        for col in columns:
            value = row.get(col, "")
            if value not in ("", None):
                values.append(f"{col}={value}")
        print(f"{index}. " + "，".join(values))


def ok(message: str) -> None:
    print(message)


def summarize_instance(raw: dict[str, Any]) -> dict[str, Any]:
    return {
        "名称": raw.get("nickname") or raw.get("name") or raw.get("instanceName") or raw.get("uuid", ""),
        "UUID": raw.get("uuid", ""),
        "状态": status_name(raw.get("status")),
        "在线": raw.get("playerCount") or raw.get("players") or "",
        "版本": raw.get("version") or raw.get("config", {}).get("version") or "",
        "CPU": raw.get("cpu") or raw.get("cpuUsage") or "",
        "内存": raw.get("memory") or raw.get("memoryUsage") or "",
    }


def summarize_node(raw: dict[str, Any]) -> dict[str, Any]:
    instances = raw.get("instances") or raw.get("instance") or []
    running = 0
    if isinstance(instances, list):
        running = sum(1 for item in instances if isinstance(item, dict) and item.get("status") == 3)
    return {
        "名称": raw.get("remarks") or raw.get("name") or raw.get("ip") or raw.get("uuid", ""),
        "UUID": raw.get("uuid", ""),
        "在线": "是" if raw.get("available") or raw.get("status") is True else "否",
        "版本": raw.get("version") or "",
        "实例": len(instances) if isinstance(instances, list) else raw.get("instanceCount", ""),
        "运行": running or raw.get("running", ""),
        "CPU": raw.get("cpuUsage") or raw.get("system", {}).get("cpu") or "",
        "内存": raw.get("memUsage") or raw.get("system", {}).get("memory") or "",
    }
