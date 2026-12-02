# 静态展示站：配置与审阅

[English](site.md) · [项目概览](../README.zh-CN.md)

`site/` 中的 Astro 站点展示已记录的证据与现有文档。源码仓库已经公开。通过已认证的 GitHub API 核实，Pages 尚未启用（`has_pages: false`），没有已上线的站点地址。此次未改变仓库可见性，也没有改变可见性的计划。构建或合并源码不会发布 Pages 网站。

## 安装与验证

使用 Node.js 24 和 npm。从仓库根目录开始，将 `DATA_ROOT` 设为仓库外的绝对路径，并在构建、验证和预览时保留同一终端中的环境变量：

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

Astro 7 会先将预渲染文件写入 `site/.astro`，再重命名到输出目录。因此，构建输出必须与源码位于同一物理文件系统；跨文件系统或沙箱挂载边界时可能报 `EXDEV`。上述 `/tmp` 路径在当前开发机器上与源码共用文件系统，其他机器需核实这一条件。本地智能体沙箱受挂载边界影响，构建需通过沙箱外工具调用执行；用户在普通终端运行不受此限制。无需软链接或文件系统绕行方案。构建成功后，可将完整产物复制到外部留存目录；预览与验证仍保留原来的 `SITE_OUTPUT_DIR`：

```bash
mkdir -p "$DATA_ROOT/financial-report-rag/site/retained-review"
cp -R "$SITE_OUTPUT_DIR" "$DATA_ROOT/financial-report-rag/site/retained-review/"
```

每次审阅使用新的留存目录，避免混合多次构建产物。

`check` 检查 Astro/TypeScript，`test` 运行 Node 单元测试。`validate` 检查 12 个输出页面、项目路径前缀下的链接及部分发布边界。Playwright 会自行在 18748 端口启动预览，测试桌面和移动布局及行为。请保持该端口空闲，先停止单独启动的预览，再运行浏览器测试。这些检查不等于完整的安全或许可审计。

## 预览构建产物

在同一终端的 `site/` 目录运行：

```bash
npm run preview -- --host 127.0.0.1 --port 18748
```

打开 <http://127.0.0.1:18748/financial-report-rag/>。这是本地预览地址，不是已部署的网站。预览须使用构建时相同的路径前缀和输出目录。修改源码时可用 `npm run dev -- --host 127.0.0.1 --port 18749`，与预览分开占用端口；开发服务不能替代构建产物验证。

## 发布内容边界

`/financial-report-rag/` 下仅有 12 条白名单路由：英文首页和文档索引、`zh-CN/` 下的对应中文页面，以及每种语言各四篇文档。文档 ID 为 `guide`、`a-share-models`、`validation-2026-12-02` 和 `validation-a-share-2026-12-02`，来源为对应的 `docs/<id>.md` 与 `docs/<id>.zh-CN.md`。较长的证据正文直接从原文导入。本配置指南属于仓库文档，不新增站点路由。

回放功能在浏览器中选择预先整理的记录，不提交实时财务问题，不执行检索，也不调用模型或后端 API；无需 API 密钥或运行时服务。受支持答案和拒答均保留各自记录的适用范围。经智能体复核的实验不等于人工金标准，也不代表生产客户成果。

内部 `docs/superpowers/` 计划、原始报告、数据库、模型文件、完整标签、调用轨迹和运行时数据均不在发布白名单中。公开前应同时审阅生成产物和源码。初步源码审计未发现明显凭据，但尚不构成完整的凭据及历史审计。已经公开的仓库目前没有 `LICENSE`，许可仍由所有者决定。这不表示仓库不能保持公开，也不要求停止正常授权的源码集成。本指南不代选许可证，也不授予第三方报告或素材的使用权。

## 公开发布须另行决定

CI 验证静态站点并保留审阅产物。产物访问遵循现有公开仓库的 GitHub 访问规则，不应视为私有 CI 产物。CI 不会自动发布 Pages。所有者审阅具体产物并明确确认公开发布后，才可在 `main` 上手动触发 `Publish reviewed Astro site (manual)` 工作流，并显式启用 `publish_public_site`。同时还需满足 GitHub Pages 配置、账户资格及环境审批要求。

向现有公开仓库进行正常授权的源码集成，继续遵循既定流程；这不等于授权发布 Pages。目前没有改变仓库可见性的计划。今后如需改变可见性，该操作与公开 Pages 产物仍是独立事项，需要另行明确确认。不要在本地配置过程中启用托管或运行发布工作流。配置中的站点域名只是构建设置，不代表已有线上部署。
