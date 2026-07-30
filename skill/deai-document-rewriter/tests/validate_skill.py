#!/usr/bin/env python3
"""执行不依赖外部工具的 Skill 布局校验。"""

from __future__ import annotations

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    skill = ROOT / "SKILL.md"
    text = skill.read_text(encoding="utf-8")
    frontmatter = re.match(r"\A---\n(.*?)\n---", text, re.DOTALL)
    require(frontmatter is not None, "SKILL.md 缺少 YAML 前置元数据。")
    metadata = frontmatter.group(1)
    require(re.search(r"^name:\s*deai-document-rewriter\s*$", metadata, re.MULTILINE) is not None, "Skill 名称不正确。")
    require(re.search(r"^description:\s*.+$", metadata, re.MULTILINE) is not None, "Skill 缺少 description。")
    require((ROOT / "agents" / "openai.yaml").is_file(), "缺少 agents/openai.yaml。")
    require((ROOT / "scripts").is_dir(), "缺少 scripts 目录。")
    require((ROOT / "references").is_dir(), "缺少 references 目录。")

    for reference in re.findall(r"\]\((references/[^)]+)\)", text):
        require((ROOT / reference).is_file(), f"SKILL.md 引用了不存在的资源：{reference}")

    interface = (ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8")
    for field in ("display_name:", "short_description:", "default_prompt:"):
        require(field in interface, f"openai.yaml 缺少 {field}")

    print("Skill 布局校验通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
