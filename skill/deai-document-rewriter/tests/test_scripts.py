#!/usr/bin/env python3
"""验证确定性护栏脚本。"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
FIXTURES = ROOT / "tests" / "fixtures"
sys.path.insert(0, str(SCRIPTS))

from document_manifest import inspect_file
from surface_scan import analyze_text
from verify_constraints import verify_constraints


class ScriptTests(unittest.TestCase):
    def test_markdown_manifest(self) -> None:
        manifest = inspect_file(FIXTURES / "product.md")
        self.assertEqual(manifest["source_type"], "markdown")
        self.assertEqual(manifest["heading_count"], 2)
        self.assertEqual(manifest["table_count"], 1)
        self.assertEqual(manifest["numbered_line_count"], 2)

    def test_surface_scan(self) -> None:
        report = analyze_text((FIXTURES / "generic-ai.txt").read_text(encoding="utf-8"))
        self.assertIn("显性连接", report["marker_hits"])
        self.assertIn("机械枚举", report["marker_hits"])
        self.assertIn("不构成 AI 作者身份", report["notice"])

    def test_constraint_verification(self) -> None:
        constraints = json.loads((FIXTURES / "locks.json").read_text(encoding="utf-8"))
        passed = verify_constraints(
            FIXTURES / "locked-original.md",
            FIXTURES / "locked-candidate.md",
            constraints["locks"],
            constraints["p0_literals"],
        )
        self.assertEqual(passed["hard_failures"], [])

        with tempfile.TemporaryDirectory() as temp_dir:
            candidate = Path(temp_dir) / "candidate.md"
            candidate.write_text("# 验收要求\n\n系统性能需满足要求。\n", encoding="utf-8")
            failed = verify_constraints(
                FIXTURES / "locked-original.md",
                candidate,
                constraints["locks"],
                constraints["p0_literals"],
            )
        failure_types = {item["type"] for item in failed["hard_failures"]}
        self.assertIn("missing_locked_spans", failure_types)
        self.assertIn("missing_p0_literals", failure_types)

    def test_docx_manifest(self) -> None:
        document_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>第一章</w:t></w:r></w:p>
    <w:p><w:pPr><w:numPr><w:numId w:val="1"/></w:numPr></w:pPr><w:r><w:t>第一项</w:t></w:r></w:p>
    <w:tbl><w:tr><w:tc><w:p><w:r><w:t>表格内容</w:t></w:r></w:p></w:tc></w:tr></w:tbl>
  </w:body>
</w:document>"""
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "sample.docx"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("word/document.xml", document_xml)
            manifest = inspect_file(path)
        self.assertEqual(manifest["source_type"], "docx")
        self.assertEqual(manifest["heading_texts"], ["第一章"])
        self.assertEqual(manifest["table_count"], 1)
        self.assertEqual(manifest["numbered_line_count"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
