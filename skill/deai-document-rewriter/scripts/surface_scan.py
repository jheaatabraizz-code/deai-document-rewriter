#!/usr/bin/env python3
"""扫描中文文本的表层模式，为去 AI 化提供定位证据。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from document_manifest import read_text


MARKERS = {
    "显性连接": ["值得注意的是", "需要指出的是", "综上所述", "换句话说", "这意味着", "由此可见"],
    "机械枚举": ["首先", "其次", "最后", "其一", "其二", "其三"],
    "营销套语": ["赋能", "闭环", "打破孤岛", "全面贯通", "里程碑", "重塑"],
    "程度评价": ["显著", "极大", "高效", "先进", "创新", "前沿", "高质量", "领先"],
    "翻译腔": ["带来了", "具有", "扮演着", "作为连接", "不再是"],
}
FRAMES = {
    "并不是 A 而是 B": re.compile(r"并不(?:是|仅是).{0,36}?而是"),
    "不仅 A 更 B": re.compile(r"不仅.{0,36}?(?:更|还)"),
    "在 X 层面": re.compile(r"在.{1,12}层面"),
}


def _distribution(values: list[int]) -> dict[str, float | int]:
    if not values:
        return {"count": 0, "min": 0, "max": 0, "mean": 0.0}
    return {"count": len(values), "min": min(values), "max": max(values), "mean": round(sum(values) / len(values), 2)}


def analyze_text(text: str) -> dict[str, Any]:
    """返回风险信号和统计信息，而非作者身份结论。"""
    sentences = [item.strip() for item in re.findall(r"[^。！？!?；;\n]+[。！？!?；;]?", text) if item.strip()]
    paragraphs = [item.strip() for item in re.split(r"\n\s*\n", text) if item.strip()]
    starts = [re.sub(r"\s+", "", item)[:8] for item in sentences]
    repeated_starts = {item: count for item, count in Counter(starts).items() if item and count >= 2}
    marker_hits = {
        category: {item: text.count(item) for item in values if text.count(item)}
        for category, values in MARKERS.items()
    }
    marker_hits = {key: value for key, value in marker_hits.items() if value}
    frame_hits = {name: len(pattern.findall(text)) for name, pattern in FRAMES.items() if pattern.findall(text)}

    hints: list[dict[str, str]] = []
    if repeated_starts:
        hints.append({"dimension": "节奏与版式", "hint": "存在重复句首，检查是否为机械句框。"})
    if marker_hits.get("显性连接") or marker_hits.get("机械枚举"):
        hints.append({"dimension": "话语结构", "hint": "检查显性连接或枚举是否承担必要逻辑。"})
    if marker_hits.get("程度评价") or marker_hits.get("营销套语"):
        hints.append({"dimension": "信息特异性", "hint": "检查评价词是否有来源、对象、条件或专业含义。"})
    if marker_hits.get("翻译腔") or text.count("它") >= 3:
        hints.append({"dimension": "句法与词汇", "hint": "检查翻译腔和无生命对象代词是否影响自然中文表达。"})

    return {
        "character_count": len(text),
        "sentence_length_distribution": _distribution([len(item) for item in sentences]),
        "paragraph_length_distribution": _distribution([len(item) for item in paragraphs]),
        "repeated_sentence_starts": repeated_starts,
        "marker_hits": marker_hits,
        "frame_hits": frame_hits,
        "pronoun_it_count": text.count("它"),
        "risk_hints": hints,
        "notice": "本报告仅定位表层风险，不构成 AI 作者身份或检测器结论。",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="扫描中文文本的表层去 AI 化风险")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()
    payload = json.dumps(analyze_text(read_text(Path(args.input))), ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
