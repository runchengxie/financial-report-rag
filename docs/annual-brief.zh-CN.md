# 年度财报对比简报

[English](annual-brief.md) · [项目概览](../README.zh-CN.md)

选择一家已覆盖的 A 股公司，对比 FY2024 与 FY2023。简报分别呈现披露金额、确定性计算、核验结果、缺失证据和后续问题。经营原因解释、市场预期比较、股票估值及投资建议需要另行研究。

## 本地使用

启动 Streamlit，进入年度对比简报，选择公司和证据截止日。加载两份年报按钮显式获取或校验 FY2024、FY2023 报告。生成对比简报按钮只读取已有的已核验报告。切换公司、截止日或语言会清除旧结果。可下载同一次结果的独立 HTML 和支持性 JSON。

界面默认英文，可明确切换中文。公开网站的 `#annual-brief` 区域回放茅台结果、截止日拒答和宁德时代比较失败案例。报告查询与模型调用通过本地应用执行。

```bash
export UV_PROJECT_ENVIRONMENT="$DATA_ROOT/financial-report-rag/envs/development"
uv sync --locked
uv run streamlit run src/financial_report_rag/ui.py
```

若已有报告，将 `CNINFO_CORPUS_ROOT` 指向对应语料目录，并传给应用进程。原始报告和导出结果均保存在 Git 外。命令行显式指定输出目录。

```bash
uv run python -m financial_report_rag.annual_brief \
  --stock-code 600519 --year 2024 --as-of 2025-06-01 \
  --corpus-root "$CNINFO_CORPUS_ROOT" \
  --output-dir "$DATA_ROOT/financial-report-rag/experiments/<run-id>/maotai" \
  --locale zh-CN
```

生成 `annual-brief.json` 和 `annual-brief.html`。退出码 0 表示可提供限定范围的比较，可能仍有注意事项。退出码 2 表示被阻断，或命令行输入错误。证据不足时，结果保留缺失值并说明原因。CLI 拒绝将生成文件写入源码目录。每次运行使用新的输出目录，避免覆盖历史记录。

## 比较前检查什么

范围为营业收入、归母净利润和扣非归母净利润。保留原表金额与单位，并由确定性流程用 Decimal 解析、归一为人民币元及计算。

同比使用同一份最新年报中的当期数和上年比较数，分母始终为该报告的上年比较数。另读取上一年度年报，用其原披露当期数核对后续年报的比较数。单位归一后须完全相同。每个事实保留来源标识、页码、期间、指标定义、币种、数量级和口径。来源记录另保留 PDF 哈希、披露日和读取时间。

检查包含来源完整性、公司与年份、截止日、年度期间、指标定义、币种、数量级换算、唯一性和上年金额核对。某项缺失或重复时，其他有效指标仍予保留。已有问答流程默认仍要求完整表格。缺上一年原报告时，可比性未确定。原披露数和比较数不同，受影响指标暂停比较。财务重述、舍入或会计错误等差异原因需另查披露。重述衔接表属于后续工作。金额完全一致验证了金额核对这一项，全面会计政策与可比性审查需另行开展。

上年数非正时，保留披露值及有依据的绝对增减额，百分比同比留空。缺失值为 null。只有通过指标与整份简报状态检查的当前结果才能显示为有效比较。

`ready` 表示三个限定数值比较均通过。`ready_with_caveats` 表示部分比较可用，或百分比计算仍有限制。`blocked` 表示没有可用比较，或来源、截止日未通过。这些状态仅描述数值比较的可用范围，投资决策还需专门研究。简报将管理层说法、市场一致预期和原因解释列为缺失材料及待核查问题。

## 真实报告记录

使用此前获取、哈希固定的六份巨潮年报，以 `2025-06-01` 为证据截止日。

| 公司 | 三个指标的比较 | 结果 |
| --- | --- | --- |
| 贵州茅台 | 三项上年金额均核对一致 | 限定数值比较可用 |
| 美的集团 | 单位归一后三项上年金额均核对一致 | 限定数值比较可用 |
| 宁德时代 | 三项原披露数与比较数均有差异 | 保留披露事实，暂停全部比较 |

宁德时代 FY2024 年报中的 FY2023 营收比较数为 400,917,045,000 元。FY2023 年报原披露金额归一后为 400,917,044,900 元。原表以万元、后续比较表以千元披露。简报保留这些事实，将差异原因列为待核查问题。归母和扣非归母利润也未通过金额完全一致的核验。下一步应核查公司详细报表及相关披露，解释差异后再决定处理方式。

茅台截止日拒答记录使用 `2024-06-01`，早于 FY2024 报告披露，结果为拒答，财务行留空。证据资格以截止日前可用为条件。这些来源检查由 Agent 复核。开发者编写的合成测试单独验证失败行为，独立人工财务准确率评测仍待开展。

## 借鉴来源

参考 OpenAI [Public Equity Investing 插件](https://github.com/openai/plugins/tree/main/plugins/public-equity-investing)中的证据分类、财务标准化、可比性与可用状态设计，主要包括 [financials-normalizer](https://github.com/openai/plugins/blob/main/plugins/public-equity-investing/skills/financials-normalizer/SKILL.md)、[标准化结构](https://github.com/openai/plugins/blob/main/plugins/public-equity-investing/skills/financials-normalizer/references/normalization-schema.md)和 [model-audit-tieout](https://github.com/openai/plugins/blob/main/plugins/public-equity-investing/skills/model-audit-tieout/SKILL.md)。本功能自行实现演示范围内的流程，借鉴范围仅限上述设计概念。插件运行时、数据商权限、数值解析器和投资建议能力均未接入。

验证须运行 `AGENTS.md` 中的完整门禁。专项测试为 `tests/test_annual_brief.py`、`tests/test_brief_presentation.py` 和 `tests/test_brief_ui.py`。网站保留现有 24 条路由发布边界。

## 验证记录

最终实现通过 573 项 Python 测试（安装可选模型和 AutoGen 依赖组）、Ruff 及完整包类型检查。离线演示正常，67 道临时意图题保持预期结果。网站通过 Astro 检查、40 项 Node 测试、24 路由产物验证与 16 项桌面/移动浏览器测试。两种语言的导出 HTML 已在桌面和 320px 布局检查。检查表在容器内滚动，中文保持正常列宽。安装后的 wheel 也已在仓库外实际执行。独立代码审阅指出的旧计算残留和单项失败隔离问题已修复并复核。

这些检查验证限定范围的实现行为。独立财务准确率、通用 PDF 提取能力、客户验收和投资效果各自需要专门验证。权威报告、生成简报和审阅产物保留在项目数据根目录，网站只包含明确审阅过的公开回放记录。
