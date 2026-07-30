#!/usr/bin/env python3
"""运行样本级回归检查。"""

from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
FIXTURES = ROOT / "tests" / "fixtures"
sys.path.insert(0, str(SCRIPTS))

from document_manifest import inspect_file, read_text
from surface_scan import analyze_text
from verify_constraints import verify_constraints


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    expected = {
        "generic-ai.txt",
        "product.md",
        "procurement.txt",
        "government.txt",
        "patent.txt",
        "locked-original.md",
        "locked-candidate.md",
        "locks.json",
    }
    actual = {path.name for path in FIXTURES.iterdir() if path.is_file()}
    require(expected <= actual, "回归夹具不完整。")

    generic = analyze_text(read_text(FIXTURES / "generic-ai.txt"))
    require("显性连接" in generic["marker_hits"], "通用样本未识别显性连接。")
    require("机械枚举" in generic["marker_hits"], "通用样本未识别机械枚举。")
    product = inspect_file(FIXTURES / "product.md")
    require(product["heading_count"] == 2 and product["table_count"] == 1, "产品样本结构识别异常。")
    for name in ("procurement.txt", "government.txt", "patent.txt"):
        require(inspect_file(FIXTURES / name)["character_count"] > 0, f"场景样本为空：{name}")

    constraints = json.loads((FIXTURES / "locks.json").read_text(encoding="utf-8"))
    report = verify_constraints(
        FIXTURES / "locked-original.md",
        FIXTURES / "locked-candidate.md",
        constraints["locks"],
        constraints["p0_literals"],
    )
    require(not report["hard_failures"], "锁定对象样本不应出现硬失败。")
    print("回归检查通过：场景夹具、表层扫描和显式约束校验均符合预期。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
