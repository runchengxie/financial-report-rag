# 离线运行盲测问题

[English](human-run.md) · [项目说明](../README.zh-CN.md)

本工具把盲测问题导出文件交给本地 A 股规则应用执行，再由独立保管者评分。目前处于工具交接与开发冒烟测试阶段，独立人工问题和标签仍待准备。

## 准备与执行

保管者按照[人工评测交接说明](https://github.com/runchengxie/financial-report-rag/blob/main/docs/human-evaluation.zh-CN.md)登记独立编写的标签，只导出问题。执行者只接收盲测导出文件和已经取得的固定版本巨潮资讯语料。标签和登记目录应放在执行者无法读取的位置。

```bash
uv run --locked python -m financial_report_rag.human_run \
  --input /absolute/path/blind-input.json \
  --output-dir /absolute/path/task-run \
  --corpus-root /absolute/path/acquired-cninfo
```

三个路径都必须位于 Git 仓库之外。输出目录必须尚不存在，且与原始语料目录树分开。工具读取原始语料，把核验后的 PDF 和原始采集清单字节复制到任务目录，并在副本旁生成检索缓存。执行始终使用 `load_report(..., acquire=False)`，读取本地报告，保持进程环境变量原值。规则执行使用已安装的应用依赖，全程使用本地报告和规则，无需模型权重或网络下载。程序接口为 `financial_report_rag.human_run` 中的 `run(input_path, output_dir, corpus_root)`。

命令行显示完成提示或通用错误类型。本地产物含问题及来源路径，请妥善保管任务目录，只交付约定的文件。

## 输入边界

顶层只接受 `schema`、`freeze_sha256`、`questions`，版本必须为 `human-evaluation-input-v1`。每道题只接受 `id`、`question`、`cutoff`。字符串须非空，ID 须唯一，截止日期须为有效的 `YYYY-MM-DD` 日期。重复 JSON 键、多余字段（包括金标准字段）和无效摘要会在规划执行前被拒绝。

`freeze_sha256` 必须是 64 位小写十六进制字符串。该字段供保管者绑定可信的已登记清单，执行器只检查格式。冻结标签和清单由保管者持有并核验。开发者编写的冒烟输入可以使用明确标为合成的绑定值，验证执行流程。人工评测使用独立人员填写、复核后登记的题包。

## 产物与映射

- `input.json` 保存原始输入的完整字节，由 `input_sha256` 绑定。
- `raw/000001.json` 等保存每题完成后独占写入的原始记录，含 ID、解析计划及完整应用输出。后续失败会保留前面已完成的记录。
- `raw.json` 保存全部问题完成后的汇总原始结果。
- `answers.json` 保存 `human-evaluation-answers-v1` 格式，保留冻结绑定值和题目 ID，可直接交给独立评分命令。
- `run.json` 保存完成或失败状态、规划器、输入输出摘要、Python 模块内容版本及各模块摘要、存在时的 `pyproject.toml` 和 `uv.lock` 摘要、Python 和已安装依赖版本、选中的固定报告配置以及核验过的来源和清单摘要。模块内容版本标识源码字节，包含本地修改。对应 Git 提交号另行记录。
- `corpus/` 保存核验后的任务报告副本及衍生检索缓存。

`answered` 映射为 `answer`。适配器保留应用输出的精确 Decimal 字符串、`FY` 期间、来源币种、输出单位（`CNY` 或 `percent`），以及每条引用的报告 SHA-256 和页码。同比计算保留两条比较引用，即使报告和页码相同也不去重。原始结果还保留引文、原始单位、比较期间、发布日期和来源标识。

`clarify` 保持为 `clarify`。应用的 `unsupported` 和 `refused` 均映射为 `refuse`，具体原因保留在原始状态和代码中。按照评分协议，非回答记录不含数值、期间、币种、单位和引用。截止日期早于发布日期时返回 `evidence_unavailable`。即使没有加载数值证据，清单也会记录被排除的固定报告配置。

应可用的语料缺失或损坏、清单变化、提取或检索失败、缺少依赖及后端异常都会中止执行，保留基础设施或执行失败的分类。预检失败不创建运行目录。目录预留后失败则保留部分产物和失败清单，不发布完整答案提交。只有状态为 `complete` 且产物摘要匹配的清单才可用于后续评分。捕获到失败时工具会删除本次生成的答案文件。进程崩溃仍可能留下不完整产物。失败或未完成的目录均不可评分。目录不可复用或覆盖。重试须使用新的任务目录。

保管者另行将 `answers.json` 与已登记标签评分。标签与人工身份由保管者负责核实。另见[评测就绪情况](https://github.com/runchengxie/financial-report-rag/blob/main/docs/evaluation-readiness.zh-CN.md)、[A 股范围](a-share-models.zh-CN.md)和 [PoC 交接](poc.zh-CN.md)。
