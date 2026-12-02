# 仓库收尾检查，2026-12-02

[English](maintenance-2026-12-02.md) · [项目概览](../README.zh-CN.md)

本轮检查覆盖网页文案、仓库状态和公开接口。修复均有复现依据，已有实验和 fixture 保留。审阅范围为本仓库的读者文案与已复现边界，逐函数审计属于独立任务。

## 归属与交付证据

检查开始时，主检出目录位于 `main`，版本为 `f22d50a`，工作区干净。本任务使用 `docs/plain-language` 分支和独立 worktree。项目独立维护，`.gitmodules` 条目与已跟踪 gitlink 数量均为零，submodule 操作属于本次范围之外。

[PR #4](https://github.com/runchengxie/financial-report-rag/pull/4)、[PR #5](https://github.com/runchengxie/financial-report-rag/pull/5) 和 [PR #6](https://github.com/runchengxie/financial-report-rag/pull/6) 均已核实合并，对应任务分支和 worktree 此前已清理。本轮补齐了计划文件中的完成记录，保留原设计与计划。

首次 Pages 部署在[运行 46863011867](https://github.com/runchengxie/financial-report-rag/actions/runs/46863011867) 中采用 `f22d50a`。新源码需经过成功的手动 Pages 部署，网站才会采用它。下文记录本次修改的本地验证。最终合并版本和发布版本以对应 PR 及部署工作流为准。

## 修改与复现依据

| 范围 | 问题与修改 |
| --- | --- |
| 面向读者的文字 | 首页、Streamlit 文案和文档直接说明支持行为。英文与中文保留相同数值和限制，历史实验仍按原日期记录。 |
| 发布检查 | 原检查接受同样数量的替换页面、未知日志文件和其他用户的私人路径。现已核对完整路由集合，拒绝符号链接与未审阅文件类型，并检查通用私人路径。页内链接指向不存在的锚点时也会失败。七个回归测试覆盖这些情况。 |
| RAGFlow 响应 | 旧代码会接受填充到 2,000,001 字节的合法 JSON。适配器现会在解析前拒绝超过 2,000,000 字节的响应，测试同时保留上限内的成功情况。 |
| 财务评测 | 畸形返回值曾导致整次运行中断。评测现将该用例记为失败，继续处理后续题目。命令成功要求题集非空、动作正确，适用的数值和引用检查全部通过。仅含正确拒答的题集也可成功。 |
| 规则与 CI | `AGENTS.md` 分别说明 Apple 工作流和 A 股直接执行流程，并链接站点验证步骤。CI 已换用核实过的 Node 24 Action 版本，权限范围和手动发布方式保持不变。 |

测试断言随文案更新，来源、拒答和隐私检查仍保留。locale 键和插值字段保持原样，结构化财务结果继续遵守原有契约。

## 契约与保留内容

项目继续使用 Python `>=3.12,<3.13`，包版本为 `0.1.0`。安装后的 CLI 提供 `demo`、`revenue` 和 `growth`，模块命令保留原参数。派生索引和财务回执继续使用 schema 版本 `1`，意图 fixture 继续使用 `intent-provisional-v1`。

Astro 通过固定文档 ID 读取四组中英文 Markdown。构建产物含十二条路由，以及 HTML、CSS、JavaScript 和 SVG 文件。手动 Pages 工作流消费经过检查的静态产物。已声明的集成范围为本仓库，外部 Python 消费者采用情况需另行检查，已有 API 和 schema 保留。

静态引用和命令仍会使用可选 RAGFlow 适配器、原有 Apple 评测和合成检索器，这些模块均保留。已跟踪文件清单包含源码、文档、配置和合成测试材料。ignore 规则覆盖开发环境和生成产物，ignore 和测试范围保持原配置。

Ruff 使用现有默认规则集。UI 与评测边界保留广泛异常捕获，用于隐藏原始错误。在该检查阶段，Pytest 的显式跳过及预期失败标记均为零，coverage 排除项为零，覆盖率按实测报告。Python 类型检查当时为建议项，后续必需门禁见[评测准备](evaluation-readiness.zh-CN.md)。站点采用 Astro 严格 TypeScript 配置，仅排除已安装依赖。

## 本地验证

| 命令或检查 | 实际结果 |
| --- | --- |
| 使用项目 Python 3.12 依赖运行 `pytest -q --tb=short` | 332 项通过，含本地 HTTP 测试 |
| `ruff check .` | 通过 |
| 在独立临时数据目录运行 `financial-report-rag demo` | 虚构营收同比为 25.00% |
| `python -m financial_report_rag.query_evaluate --partition all` | 67 道暂定意图用例的状态与字段全部符合预期 |
| `npm run check --prefix site` | 错误、警告和提示均为零 |
| `npm test --prefix site` | 17 项通过 |
| 仓库外构建及 `npm run validate --prefix site` | 十二条路由通过路径、文件与发布检查 |
| Chromium Playwright 站点测试 | 四项通过，覆盖桌面和手机端案例、语言切换及文档跳转 |
| Coverage.py 运行 Python 测试 | 1,841 条语句覆盖 1,601 条，覆盖率 86.96%，排除语句为零，测量范围为语句覆盖。 |
| `npm audit` | 检查当日已知漏洞计数为零 |
| 对 107 个固定版本的已安装包运行 `pip-audit` | 已知漏洞计数为零，检查环境采用基础依赖。 |
| 临时运行 `ty check --python <environment> financial_report_rag` | 修改前后均为 18 项诊断，诊断类别相同。该检查在记录版本中属于建议项。 |

临时工具环境和留存结果放在 Git 外。合并时另行记录远端 CI 和线上检查。外部参考链接保留，外链可用性需另行完整联网检查。

## 剩余事项

类型诊断涉及混合字典推断、检索分数可能为空、第三方图类型和缺失的可选模型包。后续可单独补齐兼容的类型标注，本轮保留原有诊断报告方式。

在这次历史检查阶段，E5 缓存身份覆盖模型哈希、标签和采样，适配器与运行时身份版本化列为后续事项。修改适配器后可能需要使缓存失效，后续可在说明迁移方式后给身份加版本。已有缓存保留原样。

真实 RAGFlow 服务和 SEC 在线导入仍待验证。本轮复用既有真实报告和模型实验记录，历史验证文档保留原样本结果及限制。独立人工标注与生产客户验证需另行开展，许可条款待所有者决定。
