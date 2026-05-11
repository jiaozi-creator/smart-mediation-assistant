# 智慧调解助手 V6

智慧调解助手是一个面向基层人民调解、社区纠纷处理、法律服务演示场景的智能辅助系统。项目采用 **FastAPI 后端 + React/Vite 前端 + 双知识库检索 + 可选 RAG 大模型生成** 的架构，支持案件录入、纠纷类型识别、法规与案例检索、调解方案生成、运行状态查看和真实知识库重建。

> 重要提示：本系统输出仅用于调解辅助和技术演示，不构成正式法律意见。实际使用时应由调解员、律师或相关专业人员进行人工复核。

## 项目功能

- 案件描述录入与调解建议生成
- 纠纷类型识别、风险等级判断和关键词匹配
- 情绪/冲突信号识别与调解员话术提示
- 法规库与案例库双知识库检索
- 支持本地 JSON 回退检索，保证离线演示可用
- 支持 Chroma 持久化向量数据库
- 支持 OpenAI 或 OpenAI 兼容接口进行证据约束型 RAG 生成
- 前端提供调解工作台、法律知识检索、运行架构说明页面
- 支持通过接口或脚本重建真实知识库

## 技术栈

### 后端

- Python 3.10+
- FastAPI
- Uvicorn
- Pydantic v2
- ChromaDB
- OpenAI Python SDK
- python-dotenv

### 前端

- Node.js 18+
- React 18
- TypeScript
- Vite
- React Router

## 目录结构

```text
.
├── api/                         # FastAPI 应用、路由、请求/响应模型、运行配置
├── core/                        # 纠纷识别、法律知识检索、决策支持、情绪引导等核心逻辑
├── data/                        # 本地 seed 知识库与向量检索封装
├── docs/                        # 真实数据导入说明文档
├── frontend/                    # React + Vite 前端项目
├── ingestion/                   # Chroma 知识库构建脚本
├── repositories/                # 知识库访问层
├── scripts/                     # 数据校验、合并、环境初始化、真实链路运行脚本
├── services/                    # 调解编排、知识库服务、LLM 生成、建库服务
├── storage/
│   ├── chroma/                  # Chroma 持久化目录
│   └── raw/                     # 法规/案例 JSONL 原始导入数据
├── tests/                       # 简单 mock 测试
├── .env.example                 # 后端环境变量示例
├── requirements.txt             # Python 依赖
└── README.md
```

## 快速开始

### 1. 克隆或解压项目

```bash
cd wm_v6
```

建议不要把 `.venv/`、`node_modules/`、`.env` 提交到版本库。项目根目录的 `.gitignore` 已包含这些目录。

### 2. 启动后端

#### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
python tests/mock_test.py
python -m uvicorn api.main:app --reload --port 8000
```

#### Windows PowerShell

```powershell
py -3 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python tests/mock_test.py
python -m uvicorn api.main:app --reload --port 8000
```

启动成功后访问：

- API 文档：http://localhost:8000/docs
- ReDoc 文档：http://localhost:8000/redoc
- 健康检查：http://localhost:8000/health

### 3. 启动前端

```bash
cd frontend
cp .env.example .env      # Windows 可使用 Copy-Item .env.example .env
npm install
npm run dev
```

默认前端地址：

```text
http://localhost:5173
```

前端默认请求后端：

```text
http://localhost:8000
```

如需修改后端地址，请编辑 `frontend/.env`：

```env
VITE_API_BASE=http://localhost:8000
```

## 后端环境变量

复制 `.env.example` 为 `.env` 后，可根据需要调整以下配置。

```env
# ---- Backend runtime ----
KNOWLEDGE_BACKEND=auto
VECTOR_BACKEND=auto
KNOWLEDGE_RETRIEVAL_MODE=dual_kb_retrieval

# ---- Chroma ----
CHROMA_MODE=persistent
CHROMA_PERSIST_DIR=./storage/chroma
LAW_COLLECTION_NAME=laws_collection
CASE_COLLECTION_NAME=cases_collection

# ---- OpenAI / OpenAI-compatible ----
OPENAI_API_KEY=
OPENAI_BASE_URL=
EMBEDDING_PROVIDER=openai
EMBEDDING_MODEL=text-embedding-3-small
GENERATION_PROVIDER=openai
GENERATION_MODEL=gpt-5.2
LLM_ENABLED=true
RAG_ENABLED=true

# ---- Optional corpus exports ----
LAW_SOURCE_EXPORT=./storage/raw/laws.jsonl
CASE_SOURCE_EXPORT=./storage/raw/cases.jsonl
```

### 常用运行模式

#### 离线演示模式

不配置 `OPENAI_API_KEY` 时，系统会自动回退到本地 JSON 知识库和规则生成逻辑，适合课堂演示、答辩展示或无网络环境。

```env
KNOWLEDGE_BACKEND=auto
VECTOR_BACKEND=auto
OPENAI_API_KEY=
LLM_ENABLED=false
RAG_ENABLED=false
```

#### Chroma + RAG 模式

配置 OpenAI 或兼容接口后，系统会优先使用 Chroma 向量库检索，并在检索到法规或案例证据时调用大模型生成结构化调解建议。

```env
KNOWLEDGE_BACKEND=auto
VECTOR_BACKEND=auto
CHROMA_MODE=persistent
CHROMA_PERSIST_DIR=./storage/chroma
OPENAI_API_KEY=你的密钥
EMBEDDING_PROVIDER=openai
EMBEDDING_MODEL=text-embedding-3-small
GENERATION_PROVIDER=openai
GENERATION_MODEL=gpt-5.2
LLM_ENABLED=true
RAG_ENABLED=true
```

如果使用 OpenAI 兼容服务，可配置：

```env
OPENAI_BASE_URL=https://your-compatible-endpoint.example/v1
```

## 真实知识库导入

项目支持将法规和案例整理为 JSON 或 JSONL 后导入 Chroma。

### 法规数据建议字段

```json
{
  "id": "law-001",
  "title": "中华人民共和国民法典",
  "article": "第二百八十八条",
  "content": "不动产的相邻权利人应当按照有利生产、方便生活、团结互助、公平合理的原则，正确处理相邻关系。",
  "region": "全国",
  "dispute_type": "邻里纠纷",
  "keywords": ["相邻关系", "邻里", "民法典"],
  "source_url": "",
  "effective_status": "现行有效"
}
```

### 案例数据建议字段

```json
{
  "id": "case-001",
  "title": "装修噪音邻里纠纷调解案例",
  "summary": "居民因夜间装修噪音发生争议，经调解约定施工时段和告知机制。",
  "content": "案例全文或详细说明……",
  "region": "北京",
  "dispute_type": "邻里纠纷",
  "keywords": ["装修", "噪音", "邻里"],
  "handling_points": ["明确施工时间", "建立提前告知机制", "保留物业沟通记录"],
  "source_url": ""
}
```

建议保存为：

```text
storage/raw/laws.jsonl
storage/raw/cases.jsonl
```

项目也提供模板文件：

```text
storage/raw/laws.template.jsonl
storage/raw/cases.template.jsonl
```

### 校验数据

```bash
python scripts/validate_real_exports.py \
  --laws storage/raw/laws.jsonl \
  --cases storage/raw/cases.jsonl
```

### 合并多份导出文件

```bash
python scripts/merge_exports.py
```

具体规则可参考：

```text
docs/REAL_DATA_IMPORT_GUIDE.md
```

### 构建 Chroma 知识库

```bash
python ingestion/build_chroma_kb.py --rebuild
```

也可以通过后端接口触发：

```http
POST /system/build-real-kb
Content-Type: application/json

{
  "laws_path": "./storage/raw/laws.jsonl",
  "cases_path": "./storage/raw/cases.jsonl",
  "rebuild": true
}
```

建库完成后，系统会将法规和案例分别写入：

- `laws_collection`
- `cases_collection`

## 主要 API

### 健康检查

```http
GET /health
```

返回服务状态、知识库加载状态、检索模式和数据库连接状态。

### 运行状态

```http
GET /system/runtime-profile
```

返回当前知识后端、向量后端、生成模式、模型配置、知识库条目数等信息。

### 重建真实知识库

```http
POST /system/build-real-kb
```

请求示例：

```json
{
  "laws_path": "./storage/raw/laws.jsonl",
  "cases_path": "./storage/raw/cases.jsonl",
  "rebuild": true
}
```

### 知识检索

```http
GET /knowledge/search?q=装修噪音&dispute_type=邻里纠纷&region=北京
```

可选参数：

- `q`：关键词或案件描述
- `dispute_type`：纠纷类型
- `region`：地区
- `legal_limit`：法规返回数量，默认 5
- `case_limit`：案例返回数量，默认 3

### 生成调解建议

```http
POST /mediate
Content-Type: application/json

{
  "description": "邻居装修噪音太大，晚上十点后仍在施工，影响休息。",
  "party_a": "张三",
  "party_b": "李四",
  "preferred_region": "北京"
}
```

返回内容包括：

- 案件编号
- 纠纷类型
- 法律依据
- 参考案例
- 调解步骤
- 风险等级
- 置信度
- 情绪引导建议
- 是否需要人工复核
- 当前运行模式

### Mock 案例

```http
GET /mock/cases
GET /mock/mediation/{case_id}
```

用于演示和前端快速填充表单。

## 前端页面说明

前端包含三个主要页面：

1. **调解工作台**
   - 输入案件描述
   - 调用 `/mediate` 生成调解建议
   - 加载 mock 案例
   - 查看历史生成记录

2. **法律知识检索**
   - 调用 `/knowledge/search`
   - 查看法规依据和案例参考
   - 显示匹配关键词、分数、地区和来源信息

3. **运行架构说明**
   - 调用 `/system/runtime-profile`
   - 查看当前知识库后端、向量库状态和生成模式
   - 支持点击按钮重建真实检索库

## 运行流程

```text
用户输入案件描述
        │
        ▼
纠纷类型识别 / 风险判断 / 情绪识别
        │
        ▼
双知识库检索：法规库 + 案例库
        │
        ├── Chroma 可用：使用向量检索
        │
        └── Chroma 不可用：回退本地 JSON 检索
        │
        ▼
生成调解建议
        │
        ├── 已配置 LLM + 有检索证据：RAG 动态生成
        │
        └── LLM 不可用：规则拼装结果
        │
        ▼
返回结构化调解方案
```

## 测试

运行基础 mock 测试：

```bash
python tests/mock_test.py
```

测试内容主要用于验证核心调解链路可以正常运行。

## 常见问题

### 1. 前端提示无法连接后端

请确认后端已启动：

```bash
python -m uvicorn api.main:app --reload --port 8000
```

并检查 `frontend/.env`：

```env
VITE_API_BASE=http://localhost:8000
```

### 2. 没有 OpenAI API Key 能运行吗？

可以。系统会自动回退到本地知识库和规则生成模式，适合演示和测试。

### 3. 为什么没有进入 RAG 生成模式？

请检查：

- `.env` 中是否配置了 `OPENAI_API_KEY`
- `LLM_ENABLED` 和 `RAG_ENABLED` 是否为 `true`
- Chroma 知识库是否已构建
- `/system/runtime-profile` 中 `supports_rag_generation` 是否为 `true`

### 4. 为什么 Chroma 没有连接？

如果使用本地持久化模式，请确认：

```env
CHROMA_MODE=persistent
CHROMA_PERSIST_DIR=./storage/chroma
```

然后执行：

```bash
python ingestion/build_chroma_kb.py --rebuild
```

### 5. 是否内置真实法律数据库？

项目提供 seed 数据和模板文件，但不保证包含完整、最新、权威的真实法律数据库。真实法规、案例数据需要基于合法来源自行整理并导入。

## 开发建议

- 不要提交 `.env`、`.venv/`、`node_modules/`、`storage/chroma/` 等运行产物
- 真实 API Key 只写入本地 `.env`，不要写入 README、代码或前端文件
- 上线前应增加鉴权、日志脱敏、调用限流和安全审计
- 法律文本与案例数据应定期更新，并保留来源链接与生效状态
- 所有模型输出都应保留“人工复核”流程

## 免责声明

本项目是法律调解辅助系统示例，不替代律师、法官、仲裁员、人民调解员或其他专业人员的判断。系统生成的调解建议、法律依据摘要和案例参考可能存在遗漏、滞后或不适用于具体地区的情况。正式使用前，请结合现行法律法规、当地政策和具体案情进行人工核验。
