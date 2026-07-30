# DeAI Document Rewriter

面向中文文本的去 AI 化文档重构 Skill。在保留事实、锁定内容和文种规范的前提下，降低模板化、翻译腔、结构均匀等可检测 AI 痕迹。

## 项目目标

- 降低既有中文文本的 AI 味与目标 AIGC 检测风险；
- 不通过零宽字符、Unicode 混淆、篡改文件或伪造检测结果等技术性手段规避检测；
- 不编造事实、数据、人物、过程、案例、技术效果或承诺；
- 不把“人味”简化为口语化、错别字、虚构经历或固定反模板；
- 对公文、投标、医疗、专利等高风险材料保留文种边界与人工签核要求。

本项目降低的是生成式表达风险，不承诺任何检测器的固定分数或必然通过结果。

## 仓库结构

    .
    ├── skill/deai-document-rewriter/    可安装的 Codex Skill
    ├── .github/                         CI、Issue 与 PR 模板
    ├── README.md
    ├── CONTRIBUTING.md
    └── LICENSE

Skill 内没有 README、变更日志或用户数据。运行规则、场景包、确定性脚本和回归夹具均位于 Skill 目录中。

## 安装

将下列目录整体复制到你的 Codex Skill 目录：

    skill/deai-document-rewriter

例如：

    cp -R skill/deai-document-rewriter ~/.codex/skills/

安装后可使用下列类型的请求：

- “请对这段说明去 AI 化，保留全部事实与术语。”
- “请降低这份技术方案的 AI 痕迹，按严格要求先给出重构计划。”
- “请根据检测报告标记的段落定向去 AI 化，不要改动已通过部分。”

## 工作方式

Skill 支持两种用户确认状态：

- 通用任务：处理短文本或简单说明，只做最小必要的改写，默认直接返回正文；
- 严格要求：处理长文、Word、多资料、复杂格式、高风险文种或检测报告。先生成临时 DQC，确认后再进行块级改写和有限 Loop。

Skill 无状态。它不保存文稿、DQC、检测报告、事实账本或用户资料。后续复测应由用户重新提供当前版本与新报告。

## 本地验证

Skill 的 Python 脚本仅依赖标准库。进入仓库根目录后运行：

    python3 skill/deai-document-rewriter/tests/validate_skill.py
    python3 skill/deai-document-rewriter/tests/test_scripts.py
    python3 skill/deai-document-rewriter/tests/run_regression.py

## 贡献

欢迎提交新场景规则、匿名回归样本、脚本改进和文档修订。提交前请阅读 [贡献指南](CONTRIBUTING.md)，尤其注意脱敏、事实边界与回归测试要求。

## 许可证

本项目采用 [MIT License](LICENSE)。
