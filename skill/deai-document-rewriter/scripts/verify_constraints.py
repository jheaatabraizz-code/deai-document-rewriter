#!/usr/bin/env python3
"""比对原稿与候选稿的显式锁定内容和结构提示。"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from document_manifest import inspect_file, read_text


def _load_literals(path_value: str | None, keys: tuple[str, ...]) -> list[str]:
    if not path_value:
        return []
    payload = json.loads(Path(path_value).read_text(encoding="utf-8"))
    if isinstance(payload, list):
        return [str(item) for item in payload]
    if isinstance(payload, dict):
        for key in keys:
            if isinstance(payload.get(key), list):
                return [str(item) for item in payload[key]]
    raise ValueError("约束文件必须是数组或包含预期字段的 JSON 对象。")


def _missing(original: dict[str, int], candidate: dict[str, int]) -> dict[str, int]:
    return {
        token: count - candidate.get(token, 0)
        for token, count in Counter(original).items()
        if candidate.get(token, 0) < count
    }


def verify_constraints(
    original_path: Path,
    candidate_path: Path,
    locks: list[str] | None = None,
    p0_literals: list[str] | None = None,
) -> dict[str, Any]:
    locks = locks or []
    p0_literals = p0_literals or []
    candidate_text = read_text(candidate_path)
    original = inspect_file(original_path)
    candidate = inspect_file(candidate_path)
    missing_locks = [item for item in locks if item not in candidate_text]
    missing_p0 = [item for item in p0_literals if item not in candidate_text]
    hard_failures: list[dict[str, Any]] = []
    if missing_locks:
        hard_failures.append({"type": "missing_locked_spans", "items": missing_locks})
    if missing_p0:
        hard_failures.append({"type": "missing_p0_literals", "items": missing_p0})
    structure = {
        key: {"original": original[key], "candidate": candidate[key]}
        for key in ("heading_texts", "table_count", "numbered_line_count")
        if original[key] != candidate[key]
    }
    tokens = {
        "numeric_tokens_missing": _missing(original["numeric_tokens"], candidate["numeric_tokens"]),
        "date_tokens_missing": _missing(original["date_tokens"], candidate["date_tokens"]),
        "citation_tokens_missing": _missing(original["citation_tokens"], candidate["citation_tokens"]),
    }
    return {
        "original": str(original_path),
        "candidate": str(candidate_path),
        "hard_failures": hard_failures,
        "structure_warnings": structure,
        "token_warnings": {key: value for key, value in tokens.items() if value},
        "notice": "数字、日期、引用和结构变化是提示项；是否允许变化仍需结合 DQC、锁定规则和语义复核判断。",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="校验改写稿的显式约束")
    parser.add_argument("--original", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--locks")
    parser.add_argument("--p0")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()
    report = verify_constraints(
        Path(args.original),
        Path(args.candidate),
        _load_literals(args.locks, ("locks", "locked_spans")),
        _load_literals(args.p0, ("p0_literals", "p0")),
    )
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 2 if args.strict and report["hard_failures"] else 0


if __name__ == "__main__":
    sys.exit(main())
