# 仓库收尾检查，2026-12-02

[English](maintenance-2026-12-02.md) · [项目概览](../README.zh-CN.md)

本轮检查覆盖网页文案、仓库状态和公开接口。修复均有复现依据，已有实验和 fixture 保留。检查没有重新逐函数审计，也没有进入无关仓库。

## 归属与交付证据

检查开始时，主检出目录位于 `main`，版本为 `f22d50a`，没有已有修改。本任务使用 `docs/plain-language` 分支和独立 worktree。项目没有 `.gitmodules` 条目，也没有已跟踪的 gitlink，无需初始化 submodule 或更新固定版本。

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

Astro 通过固定文档 ID 读取四组中英文 Markdown。构建产物含十二条路由，以及 HTML、CSS、JavaScript 和 SVG 文件。手动 Pages 工作流消费经过检查的静态产物。仓库没有声明跨仓消费者或 submodule 接口。本轮未检查外部 Python 消费者是否采用新版本，也没有删除 API 或 schema。

静态引用和命令仍会使用可选 RAGFlow 适配器、原有 Apple 评测和合成检索器，这些模块均保留。未发现入库的报告、数据库、模型权重、日志或缓存。ignore 规则覆盖开发环境和生成产物，本轮没有扩大 ignore 或测试排除范围。

Ruff 使用现有默认规则集。UI 与评测边界保留广泛异常捕获，用于隐藏原始错误。Pytest 没有显式跳过或预期失败标记。项目没有 coverage 排除项或阈值，也没有必需的 Python 类型检查门禁。站点采用 Astro 严格 TypeScript 配置，仅排除已安装依赖。

## 本地验证

| 命令或检查 | 实际结果 |
| --- | --- |
| 使用项目 Python 3.12 依赖运行 `pytest -q --tb=short` | 332 项通过，含本地 HTTP 测试 |
| `ruff check .` | 通过 |
| 在独立临时数据目录运行 `financial-report-rag demo` | 虚构营收同比为 25.00% |
| `python -m financial_report_rag.query_evaluate --partition all` | 67 道暂定意图用例的状态与字段全部符合预期 |
| `npm run check --prefix site` | 没有错误、警告或提示 |
| `npm test --prefix site` | 17 项通过 |
| 仓库外构建及 `npm run validate --prefix site` | 十二条路由通过路径、文件与发布检查 |
| Chromium Playwright 站点测试 | 四项通过，覆盖桌面和手机端案例、语言切换及文档跳转 |
| Coverage.py 运行 Python 测试 | 1,841 条语句覆盖 1,601 条，覆盖率 86.96%，没有排除语句。未启用分支覆盖。 |
| `npm audit` | 检查当日未报告已知漏洞 |
| 对 107 个固定版本的已安装包运行 `pip-audit` | 未报告已知漏洞。该环境未安装可选模型依赖。 |
| 临时运行 `ty check --python <environment> financial_report_rag` | 修改前后均为 18 项诊断，诊断类别相同。该检查尚未纳入必需门禁。 |

临时工具环境和留存结果放在 Git 外。合并时另行记录远端 CI 和线上检查。外部参考链接保留，本轮未逐一重测其可访问性。

## 剩余事项

类型诊断涉及混合字典推断、检索分数可能为空、第三方图类型和缺失的可选模型包。后续可单独补齐兼容的类型标注，本轮没有添加抑制规则。

E5 评测缓存记录模型哈希、标签和采样身份，尚未显式记录适配器与运行时版本。修改适配器后可能需要使缓存失效，后续可在说明迁移方式后给身份加版本。本轮未改动已有缓存。

真实 RAGFlow 服务和 SEC 在线导入仍待验证。本轮没有重跑依赖真实报告的 A 股实验或模型实验，历史验证文档保留原样本结果及限制。人工金标准和生产客户验证仍缺失。仓库尚未选定许可证。
