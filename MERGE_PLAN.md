# 合并状态记录

## 当前状态
- 本体建模编辑器已经并入当前双工程结构：后端位于 `eragent/`，前端位于 `eragent-front/`。
- 仓库内不再保留旧 `backend/`、`frontend/` 工作区，也不再保留迁移备份目录。
- 当前代码仓只保留正式开发入口、主文档和必要设计资料。

## 当前约束
- 后端开发规范以 [eragent/AGENTS.md](/Users/iui/Desktop/dev/pro_agent_claude/eragent/AGENTS.md) 为准。
- 编辑器仅保留建模、`bundle` 导入导出和 Neo4j 发布。
- 前端仍由同一个 `eragent-front` 服务承载 `/` 与 `/editor`。
- 后续任何重构或功能新增，都不应再依赖已移出仓库的旧源码路径。

## 后续开发最低要求
- 后端改动前先确认 `eragent/api/routes/editor.py`、`eragent/core/editor/`、`eragent/tests/` 的影响范围。
- 前端改动前先确认 `eragent-front/src/components/editor/`、`eragent-front/src/store/editorStore.ts`、`eragent-front/src/lib/api.ts` 的影响范围。
- 提交前至少完成一次前后端联调，并验证 `/`、`/editor` 与 editor 关键链路。
