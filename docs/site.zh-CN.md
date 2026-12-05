# 静态展示站配置与发布

[English](site.md) · [项目概览](../README.zh-CN.md)

`site/` 中的 Astro 站点展示已有实验结果，并导入现有文档。[英文站](https://runchengxie.github.io/financial-report-rag/)和[中文站](https://runchengxie.github.io/financial-report-rag/zh-CN/)首次发布对应 PR #6 合并后的 `f22d50a`。当前部署状态见 [Actions](https://github.com/runchengxie/financial-report-rag/actions)。源码仓库已公开。发布已审阅的更新需使用下文的手动工作流。

## 安装与验证

使用 Node.js 24 和 npm。从仓库根目录开始，将 `DATA_ROOT` 设为仓库外的绝对路径，并在构建、验证和预览时保留同一终端中的环境变量。

```bash
export DATA_ROOT=/absolute/path/to/data
export SITE_BASE_PATH=/financial-report-rag
export SITE_OUTPUT_DIR="/tmp/financial-report-rag-site-review/dist"
export SITE_CACHE_DIR="/tmp/financial-report-rag-site-review/cache"
export SITE_TEST_ARTIFACTS="/tmp/financial-report-rag-site-review/browser"
export npm_config_cache="$DATA_ROOT/financial-report-rag/site/tool-cache/npm"
export PLAYWRIGHT_BROWSERS_PATH="$DATA_ROOT/financial-report-rag/site/tool-cache/playwright"
mkdir -p "$SITE_OUTPUT_DIR" "$SITE_CACHE_DIR" "$SITE_TEST_ARTIFACTS"
cd site
npm ci
npm run check
npm test
npm run build
npm run validate
npx playwright install --with-deps --only-shell chromium
npm run test:browser
```

并行任务应分别使用不同的 `/tmp/financial-report-rag-site-review` 目录。各命令之间保持路径不变。`SITE_OUTPUT_DIR` 默认使用稳定路径 `/tmp/financial-report-rag-site/dist`，无需覆盖即可先构建再预览。仍建议为每个任务显式设置独立路径，避免并行任务覆盖同一份产物。构建输出、Astro 缓存、浏览器产物及工具缓存均放在仓库外。npm 将依赖安装到已忽略的 `site/node_modules/` 目录。浏览器安装会下载 Chromium，安装操作系统依赖时可能需要相应权限。

Astro 7 会先将预渲染文件写入 `site/.astro`，再重命名到输出目录。构建输出应与源码位于同一文件系统。跨文件系统或沙箱挂载边界重命名时可能报 `EXDEV`。此前本地构建曾遇到沙箱挂载边界问题，随后在沙箱外构建成功。使用示例中的 `/tmp` 路径前，需核实当前环境的文件系统位置和工具权限。构建成功后，可将完整产物复制到外部留存目录。预览与验证仍保留原来的 `SITE_OUTPUT_DIR`。

```bash
mkdir -p "$DATA_ROOT/financial-report-rag/site/retained-review"
cp -R "$SITE_OUTPUT_DIR" "$DATA_ROOT/financial-report-rag/site/retained-review/"
```

每次审阅使用新的留存目录，避免混合多次构建产物。

`check` 检查 Astro/TypeScript，`test` 运行 Node 单元测试。`validate` 要求输出与 24 条路由的精确白名单一致，并检查项目路径前缀下的链接。它拒绝符号链接及未知资源扩展名，只允许 HTML、CSS、JS 和 SVG 文件。它也检查部分私人路径和未发布内容。Playwright 会自行在 18748 端口启动预览，测试桌面和移动布局及行为。请保持该端口空闲，先停止单独启动的预览，再运行浏览器测试。这些检查覆盖部分发布边界，完整的安全或许可审计仍在其范围之外。

## 预览构建产物

在同一终端的 `site/` 目录运行预览。

```bash
npm run preview -- --host 127.0.0.1 --port 18748
```

打开 <http://127.0.0.1:18748/financial-report-rag/> 进行本地预览。线上地址见本页开头的链接。预览须使用构建时相同的路径前缀和输出目录。修改源码时可用 `npm run dev -- --host 127.0.0.1 --port 18749`，与预览分开占用端口。发布前须单独验证构建产物。

## 发布内容边界

`/financial-report-rag/` 下仅有 24 条白名单路由，英文首页和文档索引、`zh-CN/` 下的对应中文页面，以及每种语言各十篇文档。文档 ID 为 `guide`、`poc`、`human-run`、`a-share-models`、`validation-2026-12-02`、`validation-a-share-2026-12-02`、`memory`、`agent-collaboration`、`autogen` 和 `agent-experiments-2026-12-03`，来源为对应的 `docs/<id>.md` 与 `docs/<id>.zh-CN.md`。较长的证据正文直接从原文导入。本配置指南供仓库读者使用，站点路由遵循上述固定白名单。

回放功能完全在浏览器中选择预先整理的记录，包括证据答案与拒答、两轮会话记忆，以及按记录事件重建的工作者与核验者轨迹。会话用例展示重置、隔离、歧义和截止日期的处理。对比区分别展示六题开发可见的智能体样本与此前 60 题意图规划实验。24 组对话检查衡量工程契约，独立准确率需要专门评测。轨迹仅展示选定的事件元数据及不完整用量，不公开原始模型对话。实时财务问答、检索和模型调用在本地应用运行。答案和拒答保留各自记录的适用范围。实验标签处于 Agent 审阅阶段，独立人工评测与生产客户验证需要另行开展。

内部 `docs/superpowers/` 计划、原始报告、数据库、模型文件、完整标签、调用轨迹和运行时数据均不在发布白名单中。公开前应同时审阅生成产物和源码。源码审计处于初查阶段，完整凭据与历史审计需单独开展。许可条款待所有者决定后写入 `LICENSE`。第三方报告和素材继续受各自使用条件约束。正常授权的源码集成遵循既定流程。

## 发布已审阅的更新

CI 验证静态站点，并按公开仓库的 GitHub 访问规则保留审阅产物，应按可公开访问处理。发布使用 `.github/workflows/pages-manual.yml` 中的 `Publish reviewed Astro site (manual)` 工作流。具体产物完成审阅且该次发布已获授权后，在 `main` 上手动触发工作流，启用 `publish_public_site`。发布还需满足 GitHub Pages 配置、账户资格和强制执行的环境审批要求。

2026-12-03 展示站更新已获针对该次发布的授权，可在审阅和集成完成后使用此手动工作流。部署状态以工作流结果和线上路由核实结果为准。本地配置在验证和预览后结束。发布更新需取得针对该次发布的授权，源码集成遵循既定授权范围。现有站点已公开发布。今后如需改变仓库可见性，仍须另行明确确认。

首页年度简报新增三种已记录状态，分别为茅台来源支持的比较、披露前截止日阻断、宁德时代上年金额差异。披露与计算分别标记，展开证据可查看原始精度、来源日期、哈希、公式和待核查问题。可用状态仅指已支持的数值检查，见[年度简报用法与边界](annual-brief.zh-CN.md)。浏览器测试可通过 `SITE_PREVIEW_PORT` 使用任务专用端口，默认仍为 18748。

## 研究工作台版式

2026-12-05 的改版继续使用 Astro，保留现有 24 条路由。首页先介绍项目，再展示年度对比表。桌面侧栏可跳转到问答记录和 Agent 运行，也能查看评测。小屏幕把目录移到正文上方，表格在独立区域内横向滚动，键盘也可操作。每项指标可展开公式和原始金额。宽屏把问答结果与报告证据并排展示，小屏幕依次排列。历史检索实验按需展开。

这版借鉴 Carbon 的表格与详情展开方式，采用系统字体和蓝色强调色。前端依赖保持原样，页面资源由站点提供。财务计算、回放记录和来源核验沿用现有规则。配套审校同步改顺了中英文措辞，直接说明支持范围与所需证据。这次通过了 573 项 Python 测试、Ruff、包类型检查和离线演示，67 道暂定查询用例均符合预期。网站通过 Astro 检查、40 项 Node 测试、24 路由产物校验和 16 项桌面及手机浏览器检查。这些检查验证限定范围内的工程行为，独立财务准确率需另行评测。

导航栏提供跟随系统、浅色和深色三种外观。默认跟随系统，浏览器会保存手动选择，进入其他页面或切换语言时继续使用。跟随系统模式会响应系统外观变化。浏览器存储受限时，仍可切换当前页面的主题。关闭 JavaScript 后，页面通过 CSS 跟随系统并隐藏切换入口。两套配色覆盖财务表格、原文摘录、状态提示和文档代码块。
