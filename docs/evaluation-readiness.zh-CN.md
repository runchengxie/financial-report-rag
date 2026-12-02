# 评测准备与本地演示

[English](evaluation-readiness.md) · [项目概览](../README.zh-CN.md)

项目已加入 Python 类型门禁、带版本的向量缓存和人工独立评测交接流程。人工评测仍需独立人员完成标注与复核。已有 Agent 评测保留原样本范围。

## 类型检查

开发依赖固定使用 `ty==1.0.0`。完整类型检查需安装可选模型库，模型获取与推理是独立操作。

```bash
uv sync --locked --group models
uv run --locked --group models ty check src/financial_report_rag
uv run --locked ruff check .
uv run --locked pytest
```

CI 分别运行基础测试和含模型库的类型检查。基础环境通过可选运行时的延迟加载支持直接导入 `financial_report_rag.embeddings`。LangGraph 1.2.24 的 schema 构造在 ty 1.0.0 下需要一处有说明的构造器类型适配。实际 TypedDict schema 和运行调用保持不变，回归测试核对字段及输出映射。

## 缓存身份与迁移

新评测缓存使用 `financial-report-rag.e5-vectors.v2`。身份包含 `e5-onnx-v1`、Python 与依赖版本、实际 CPU 向量配置、模型文件哈希，以及按原顺序计算的文本和问题指纹。采样参数与标签指纹继续保留。

适配器版本、运行环境、配置或输入变化后，缓存键会变化。首次兼容运行创建新文件，旧版无版本缓存作为历史记录保留，复用以 v2 身份匹配为前提。请为任务指定独立输出目录并保留旧身份，共享 latest 指针的发布需另行协调授权。匹配的缓存内容损坏时，程序报错并保留原文件。

修改分词、池化等向量语义时，维护者需增加 `ADAPTER_REVISION`。程序会在检索前校验向量数量、维度、有限数值和非零向量。这些检查验证格式兼容性，写入者身份认证需要独立可信的访问与来源机制。

## 人工独立评测交接

按[人工评测指南](human-evaluation.zh-CN.md)操作，可先生成 24 个空白标注位。独立人员仍需编写问题、核对预期答案，再运行并评分。人工编写标记以独立人员实际编写为前提，Agent 生成的问题保留 Agent 来源记录。金标准的访问权限限定给标签保管人，冻结摘要需通过独立可信记录留存。

## 录制实际应用

`c2f4d9f` 对应的审阅录像已保存在 [demo-20261202 发布页](https://github.com/runchengxie/financial-report-rag/releases/tag/demo-20261202)。`scripts/record_demo.py` 用 Playwright 录制真实的本地 Streamlit 界面。脚本核验茅台 FY2024 营收答案，展开原文，再验证披露日前截止日期触发拒答。点击由浏览器自动化执行，报告来自已有且经过核验的本地文件，过程使用确定性规则流程。

先设置独立数据目录和已有报告目录，在一个终端启动应用。发布录像前应先提交录制脚本，保持源码干净。

```bash
export DATA_ROOT=/absolute/path/to/task-data
export CNINFO_CORPUS_ROOT=/absolute/path/to/acquired/corpus
uv sync --locked --group browser
uv run --group browser playwright install --with-deps --only-shell chromium ffmpeg
uv run streamlit run src/financial_report_rag/ui.py --server.headless true \
  --server.address 127.0.0.1 --server.port 18754 --browser.gatherUsageStats false
```

另开终端，沿用同一环境，将录像写入 Git 外的新目录。

```bash
uv run --group browser python scripts/record_demo.py \
  --url http://127.0.0.1:18754 --corpus-root "$CNINFO_CORPUS_ROOT" \
  --output-dir "$DATA_ROOT/financial-report-rag/experiments/demo-recording" \
  --locale zh-CN --seconds 90
```

产物包含 `recording.webm`、三张截图和 `manifest.json`。清单记录源码版本、未提交状态、报告与视频哈希，以及经过断言的事件。录像只采集浏览器画面。发布时可附压缩 MP4，并按实际事件提供中英文说明。生成媒体和原始报告保留在 Git 外，上传前需查看画面，确认画面符合公开路径和信息白名单。

## 本轮验证

本地组合检查通过 432 项 Python 测试、Ruff、完整包 ty 和 67 道暂定意图用例。站点通过 17 项 Node 测试、Astro 与 TypeScript 检查、十二条路由产物校验，以及四项桌面和手机浏览器测试。人工标注和独立评分仍待完成。

本轮用已有 E5 模型对 218 个文本块和 18 个问题冷运行，创建了 v2 缓存。第二次运行复用同一身份，检索指标完全一致。本次向量生成及缓存阶段冷运行为 36.960 秒，缓存读取为 0.042 秒。热运行测量缓存读取耗时。实验沿用 Agent 复核样本，独立人工基准处于空白题包交接阶段，旧缓存文件继续保留。
