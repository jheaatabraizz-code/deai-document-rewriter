#!/usr/bin/env python3
"""提取文本、Markdown 与 DOCX 的结构基线。"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET


WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": WORD_NS}
DATE_PATTERN = re.compile(r"(?:\d{4}[年./-]\d{1,2}[月./-]\d{1,2}日?|\d{4}年\d{1,2}月)")
NUMBER_PATTERN = re.compile(r"(?:[¥￥]\s*)?\d+(?:,\d{3})*(?:\.\d+)?(?:%|万元|亿元|元|ms|秒|天|项|次|条|个|页|章|款|号)?", re.I)
CITATION_PATTERN = re.compile(r"\[\d+(?:\s*[-,，]\s*\d+)*\]|（[^）]{0,40}\d{4}[^）]{0,40}）")
LIST_PATTERN = re.compile(r"^\s*(?:[-*+]|\d+[.)、]|[一二三四五六七八九十]+[、.])\s+")
HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
TABLE_SEPARATOR = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$")


def _distribution(values: list[int]) -> dict[str, float | int]:
    if not values:
        return {"count": 0, "min": 0, "max": 0, "mean": 0.0, "stdev": 0.0}
    return {
        "count": len(values),
        "min": min(values),
        "max": max(values),
        "mean": round(statistics.fmean(values), 2),
        "stdev": round(statistics.pstdev(values), 2),
    }


def _sentences(text: str) -> list[str]:
    return [item.strip() for item in re.findall(r"[^。！？!?；;\n]+[。！？!?；;]?", text) if item.strip()]


def _read_docx(path: Path) -> dict[str, Any]:
    try:
        with zipfile.ZipFile(path) as archive:
            root = ET.fromstring(archive.read("word/document.xml"))
    except (KeyError, OSError, zipfile.BadZipFile) as error:
        raise ValueError(f"无法读取 DOCX 文件：{path}") from error

    paragraphs: list[dict[str, Any]] = []
    headings: list[dict[str, Any]] = []
    numbered: list[str] = []
    for index, paragraph in enumerate(root.findall(".//w:p", NS), start=1):
        content = "".join(node.text or "" for node in paragraph.findall(".//w:t", NS)).strip()
        if not content:
            continue
        style_node = paragraph.find("./w:pPr/w:pStyle", NS)
        style = style_node.get(f"{{{WORD_NS}}}val", "") if style_node is not None else ""
        record = {"index": index, "text": content, "style": style}
        paragraphs.append(record)
        if style.lower().startswith("heading") or "标题" in style:
            headings.append(record)
        if paragraph.find("./w:pPr/w:numPr", NS) is not None:
            numbered.append(content)
    return {
        "text": "\n".join(item["text"] for item in paragraphs),
        "headings": headings,
        "numbered_lines": numbered,
        "table_count": len(root.findall(".//w:tbl", NS)),
        "paragraph_lengths": [len(item["text"]) for item in paragraphs],
    }


def read_text(path: Path) -> str:
    """读取受支持文件的可见文本。"""
    return _read_docx(path)["text"] if path.suffix.lower() == ".docx" else path.read_text(encoding="utf-8")


def inspect_file(path: Path) -> dict[str, Any]:
    """为单个文件创建结构清单。"""
    suffix = path.suffix.lower()
    if suffix == ".docx":
        data = _read_docx(path)
        text = data["text"]
        headings = [item["text"] for item in data["headings"]]
        numbered = data["numbered_lines"]
        table_count = data["table_count"]
        paragraph_lengths = data["paragraph_lengths"]
        source_type = "docx"
    else:
        text = read_text(path)
        lines = text.splitlines()
        headings = [match.group(2) for line in lines if (match := HEADING_PATTERN.match(line))]
        numbered = [line.strip() for line in lines if LIST_PATTERN.match(line)]
        table_count = sum(1 for index, line in enumerate(lines) if index and TABLE_SEPARATOR.match(line))
        paragraph_lengths = [len(item.strip()) for item in re.split(r"\n\s*\n", text) if item.strip()]
        source_type = "markdown" if suffix in {".md", ".markdown"} else "text"

    return {
        "source": str(path),
        "source_type": source_type,
        "character_count": len(text),
        "heading_texts": headings,
        "heading_count": len(headings),
        "table_count": table_count,
        "numbered_lines": numbered,
        "numbered_line_count": len(numbered),
        "numeric_tokens": dict(sorted(Counter(match.group(0) for match in NUMBER_PATTERN.finditer(text)).items())),
        "date_tokens": dict(sorted(Counter(match.group(0) for match in DATE_PATTERN.finditer(text)).items())),
        "citation_tokens": dict(sorted(Counter(match.group(0) for match in CITATION_PATTERN.finditer(text)).items())),
        "paragraph_length_distribution": _distribution(paragraph_lengths),
        "sentence_length_distribution": _distribution([len(item) for item in _sentences(text)]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="提取文档结构基线")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()
    payload = json.dumps(inspect_file(Path(args.input)), ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
