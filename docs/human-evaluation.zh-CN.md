# 独立人工评估交接

[English](human-evaluation.md)

目前仍需真人编写并复核。生成模板不会产生评估结果。软件无法验证人的身份或独立性。审核标记仅记录标签保管人的声明。

独立编写者应直接依据源报告编写 20 至 30 个问题，期间不查看项目已有标签、生成答案或模型输出。另一位独立复核者逐项对照报告检查问题、预期操作、数值和引用。编写者和复核者使用本地参与者编号即可，无需提供联系方式。两人均应独立于系统开发，标注期间不得参考系统输出。

默认模板含 24 行空白记录，建议数值、增长、期间或币种或单位、发布日期截止限制、澄清、拒答各四行。分类配额仅供参考。模板不提供财务问题或标准答案。

## 准备与登记

在 `DATA_ROOT/financial-report-rag` 下使用新的任务目录。输入、源报告和生成文件均须保存在 Git 仓库之外。现有输出文件及冻结目录不会被覆盖。命令使用当前项目的 Python 环境。

```bash
python -m financial_report_rag.human_evaluation prepare --count 24 --output "$DATA_ROOT/financial-report-rag/human-evaluation/template.json"
```

保管人另存为 `completed.json` 后填写，保留模板的 `pending` 状态。在 `provenance.author` 和 `provenance.reviewer` 填入不同编号。只有相关工作实际完成后，才将 `human_authored`、`human_review_confirmed` 和 `independent_of_system` 设为 true。

每行须包含唯一的 `id`、人工编写的 `question`、ISO 日期 `cutoff`，以及 `answer`、`clarify` 或 `refuse` 之一的 `expected_action`。回答行的 `expected_value` 须为有限十进制数字字符串，并明确填写 `period`、`currency` 和 `unit`。其他行的预期数值留空。每行可选填 `absolute_tolerance`，须为有限且非负的十进制数字字符串，默认值为 `0`。人工须在冻结前确定容差，单位与预期数值一致。百分数使用百分点作为容差单位。十进制输入最多包含 2048 个字符、1000 位系数数字，指数绝对值不得超过 1000。这些限制适用于标准数值、容差和提交的答案。差值计算使用足够的局部精度，确保对范围内的数值进行精确比较。软件不会自动推断容差，问题导出也不会包含该字段。每行至少有一条证据引用，包含仓库外源文件的绝对路径 `source_path`、整份报告的 SHA-256 值 `report_sha256`、从一开始计数的 PDF 页码 `page`，以及 ISO 发布日期 `published`。引用的 `role` 默认为 `eligible`，此时发布日期不得晚于截止日期。将 `role` 设为 `excluded` 可记录当时不可用的报告，作为拒答依据的来源记录。只有 `expected_action` 为 `refuse` 时才能使用此角色，包括截止日期之后发布的报告。这类引用不能支持数值回答或澄清标签。被排除报告的哈希值和页码仍须通过校验。保留报告真实的期间、币种和数量级。澄清和拒答行应引用相关报告背景。证据无法支持数值时，不得编造答案。

```bash
python -m financial_report_rag.human_evaluation freeze --labels "$DATA_ROOT/financial-report-rag/human-evaluation/completed.json" --directory "$DATA_ROOT/financial-report-rag/human-evaluation/frozen-v1"
python -m financial_report_rag.human_evaluation export --directory "$DATA_ROOT/financial-report-rag/human-evaluation/frozen-v1" --output "$DATA_ROOT/financial-report-rag/human-evaluation/input-v1.json"
```

冻结操作先校验声明、唯一编号、有限数值、日期、页码和报告内容，再登记标签快照及清单。清单记录快照和提交文件的哈希值。文件采用排他创建并设为只读。导出时再次验证快照和源文件哈希。开始运行前，应独立保存输入计划中的清单摘要。

## 盲测与后续评分

仅向运行人员提供 `input-v1.json` 和检索语料。每行导出字段仅限编号、问题和截止日期，顶层另含版本与冻结摘要。来源声明、标准数值、预期操作和标签引用均不导出。保管人仍须检查问题文字是否意外泄露答案。通过独立账户或目录权限，避免运行人员访问完成的标签和冻结目录。此命令不会配置访问控制，也不会运行应用。

运行人员单独保存应用答案，使用 `human-evaluation-answers-v1` 版本、原输入中的 `freeze_sha256` 和 `answers` 数组。每条包含 `id` 和 `action`。回答条目还需包含有限十进制字符串 `value`、`period`、`currency`、`unit`，以及由 `report_sha256` 和正整数 `page` 组成的 `citations`。拒答和澄清提交必须省略 `value`、`period`、`currency`、`unit` 和 `citations`，即使数值为空或数组为空也不能保留这些字段。矛盾的提交会被拒绝，不生成评分文件。每个问题恰好记录一次。使用有文档说明的转换程序处理应用输出，保留原始输出以便审计。不得参考标准答案修正输出。

```bash
python -m financial_report_rag.human_evaluation score --directory "$DATA_ROOT/financial-report-rag/human-evaluation/frozen-v1" --answers "$DATA_ROOT/financial-report-rag/human-evaluation/answers-v1.json" --output "$DATA_ROOT/financial-report-rag/human-evaluation/score-v1.json"
```

保管人仅在输出保存后评分。评分记录绑定答案文件内容和冻结清单。每个文件只读取一次，解析和哈希计算使用同一份字节，即使评分期间文件路径对应的内容被替换也不受影响。操作必须完全一致。数值回答的 Decimal 绝对差须不大于声明的 `absolute_tolerance`，默认要求精确相等。期间、币种、单位及全部报告哈希与页码对的集合仍须完全一致。仅使用冻结前声明的容差，不自动判断文字表达质量。无效或不完整的提交会报错，不生成评分文件。

## 局限

评估前冻结有助于按时间顺序实施盲测，但无法保证人的身份真实或人员独立。登记记录的是来源声明和完整性校验，无法证明身份真实、人员独立、冻结时间可信或样本具有统计代表性。拥有写权限的人可以替换文件并重算哈希。应通过独立可信记录保存导出摘要，以识别协同替换。只读权限和排他创建可防止意外覆盖，无法防范恶意所有者。源文件变化会使后续导出和评分失败。实际页码和发布日期仍须人工核实。

这个小型题包支持限定范围的人工评估。真人完成题包并对真实应用保存的输出评分之前，不应据此声称总体准确率、投资保障或真实模型质量。合成回归测试仅验证软件行为。发布结果时应保留已有科学局限说明。
