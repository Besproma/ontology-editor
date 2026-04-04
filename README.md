# Ontology Editor (知识图谱本体编辑器)

一个面向大模型 GraphRAG 和 Text2Cypher 场景的、可承载万级节点的知识图谱本体可视化构建平台。

![Ontology Editor Overview](https://via.placeholder.com/1200x600.png?text=Ontology+Editor+Preview)

## 🌟 核心特性

- **万级图谱性能引擎**：基于 `vis-network` 与 `vis-data` 深度优化，使用 `DataSet` 批量更新与渲染降级策略，保障超大规模节点下的流畅拖拽体验。
- **动态可视化本体建模**：
  - 🎯 **实体模板库**：左侧面板支持分类管理、模糊搜索和直接拖拽生成实体节点。
  - 🔗 **关系定义**：极简交互，在画布上拖拽节点的蓝色连线点即可建立关联，支持双向/单向关系定义。
  - 📋 **属性编辑器**：支持实体的多字段属性编辑，包括数据类型、属性分类（如标识属性、业务属性、审计属性）以及业务标签打标。
  - 🎨 **属性环绕展开**：点击实体节点可一键以星状环绕形式展开查看/收起所有属性配置。
- **历史快照管理**：无需复杂的版本树，按时间戳保存图谱状态，自动保留最近 10 次有效保存记录，随时回滚查阅。
- **元数据与图谱分离架构**：基于真实业务场景（如采购流程）剥离底层词典，独立维护业务域、实体分类、属性分类及合规/风险等业务标签。
- **GraphRAG / Text2Cypher 就绪** (规划中)：最终模型产出可一键转化为大模型直接理解的 Cypher DDL，打通构建与应用的最后一公里。

---

## 🏗️ 架构分层

本项目采用清晰的前后端分离架构，并在数据设计上严格遵循**五层本体架构设计**。

### 前端架构 (Frontend)
- **核心框架**: Next.js 16.2 (App Router) + React 18
- **状态管理**: Zustand (轻量、高性能的原子化状态管理)
- **图谱渲染**: `vis-network` (通过 `vis-data` DataSet 进行性能优化隔离)
- **UI 与样式**: Tailwind CSS + shadcn/ui + Lucide Icons

### 后端架构 (Backend)
- **核心框架**: Python 3.10+ & FastAPI (全异步支持)
- **数据库与 ORM**: SQLite (开发默认) / SQLAlchemy 2.0
- **数据验证**: Pydantic v2
- **Agent 底座**: LangGraph / LangChain (预留 AI 助手入口)

### 数据模型设计
- **元数据层**: 实体分类、属性分类、业务标签等字典表。
- **模板层**: 可复用的实体模板、属性模板、关系类型模板。
- **配置层 (快照层)**: 某次保存动作下画布上实例化的所有节点(`NodeConfig`)和边(`EdgeConfig`)。

---

## 🚀 快速开始

### 前提条件
- Node.js 18+ & npm
- Python 3.10+
- SQLite3

### 1. 克隆项目
```bash
git clone https://github.com/Besproma/ontology-editor.git
cd ontology-editor
```

### 2. 启动后端服务
```bash
cd backend
# 创建并激活虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# (可选) 从内置 Excel 字典文件初始化基础元数据
# 这将生成默认的实体分类、属性分类、业务标签和一份基础模型快照
python import_property_data.py
python init_model_from_excel.py

# 启动 FastAPI 服务 (运行在 http://127.0.0.1:8000)
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
> **提示**: API 文档可访问 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 3. 启动前端服务
```bash
# 新开一个终端窗口
cd frontend

# 安装依赖
npm install

# 启动 Next.js 开发服务器 (运行在 http://localhost:3000)
npm run dev
```

打开浏览器访问 [http://localhost:3000](http://localhost:3000) 即可开始使用！

---

## 🧠 开发与 AI 协作规范

本项目内置了完整的 AI Agent（如 Claude Code）协同开发指导体系。如果您或者您的 AI Agent 需要对此项目进行二次开发，请**务必**阅读以下文件：

1. [`DEVELOPMENT_GUIDE.md`](./DEVELOPMENT_GUIDE.md) - **(项目速览)** 包含了核心产品架构、业务概念定义、表结构设计和完整的开发规范。
2. [`AGENT_DEVELOPMENT_DOC.md`](./AGENT_DEVELOPMENT_DOC.md) - **(历史决策与踩坑档案)** 仅记录会影响后续判断的历史决策、关键问题和遗留风险。
3. [`AGENTS.md`](./AGENTS.md) - 包含了针对 AI Agent 的开发规范和提示词预设。
4. [`CLAUDE.md`](./CLAUDE.md) / [`frontend/CLAUDE.md`](./frontend/CLAUDE.md) / [`backend/CLAUDE.md`](./backend/CLAUDE.md) - 记录了严格的代码规范（如禁止魔法数字、Zustand 的纯函数要求、图谱更新的 Batch O(1) 底线限制等）。

---

## 📌 Roadmap / 待办事项

- [x] 图谱基础拖拽连线与自动吸附
- [x] 基于 Zustand + `vis-network` DataSet 的图谱性能优化
- [x] 实体分类、属性分类与业务标签字典持久化维护
- [x] 模型快照历史记录机制 (Timeline-based saving)
- [ ] **LangGraph 对接**：实装右侧悬浮的 Agent Chat Panel，允许用自然语言修改画布/检索节点。
- [ ] **Cypher DDL 导出**：完善“发布”按钮语义，基于模型快照生成 Neo4j 完整建库脚本。
- [ ] 图谱多层级自动布局算法优化。

---

## 📄 许可证

本项目采用 [MIT License](LICENSE) 许可证。