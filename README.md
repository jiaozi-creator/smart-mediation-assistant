# 智慧调解助手（第五版）

第五版重点补齐了两条真实能力链路：

- **真实检索链路**：支持使用 Chroma 持久化向量数据库，分别存储法规库与案例库。
- **动态智能生成链路**：支持配置 OpenAI API Key 后，基于检索结果调用大模型进行 RAG 动态生成；若不可用则自动回退到规则拼装结果。

## 本版新增的关键能力

- `ingestion/build_chroma_kb.py`：离线建库脚本，可把法规/案例 JSON 或 JSONL 导入 Chroma。
- `services/llm_generation_service.py`：OpenAI Responses API 动态生成服务。
- `data/vector_db.py`：新增 `ChromaVectorStore`，并保留本地 fallback 检索器。
- `api/routes.py`：新增 `POST /system/build-real-kb`，可在运行时重建真实检索库。
- 前端新增真实运行态说明，支持在界面中重建检索库并观察运行模式。

## 目录说明

- `api/`：接口层与配置
- `core/`：纠纷识别、法律检索、决策支持、情绪引导
- `repositories/`：知识库访问层
- `services/`：编排层与 OpenAI 生成层
- `ingestion/`：离线建库脚本
- `data/`：本地 seed 数据
- `storage/`：Chroma 持久化目录与可选的原始导入数据目录
- `frontend/`：React + Vite 前端

## 后端启动

### Windows PowerShell

```powershell
cd D:\wisdom-mediator-v5
py -3 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python tests/mock_test.py
python -m uvicorn api.main:app --reload --port 8000
```

### macOS / Linux

```bash
cd wisdom-mediator-v5
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
python tests/mock_test.py
python -m uvicorn api.main:app --reload --port 8000
```

启动成功后访问：

- `http://localhost:8000/docs`
- `http://localhost:8000/redoc`

## 前端启动

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

默认前端地址：`http://localhost:5173`

## 如何接入真实检索

### 1. 准备法规与案例导出文件

把真实法规和案例整理成 JSON 或 JSONL。字段建议包含：

#### 法规
- `id`
- `title`
- `article`
- `content`
- `region`
- `dispute_type`
- `keywords`
- `source_url`
- `effective_status`

#### 案例
- `id`
- `title`
- `summary`
- `content`
- `region`
- `dispute_type`
- `keywords`
- `handling_points`
- `source_url`

建议将文件放到：

- `storage/raw/laws.jsonl`
- `storage/raw/cases.jsonl`

### 2. 配置 `.env`

至少配置：

```env
KNOWLEDGE_BACKEND=auto
VECTOR_BACKEND=auto
CHROMA_MODE=persistent
CHROMA_PERSIST_DIR=./storage/chroma
LAW_SOURCE_EXPORT=./storage/raw/laws.jsonl
CASE_SOURCE_EXPORT=./storage/raw/cases.jsonl
OPENAI_API_KEY=你的密钥
EMBEDDING_PROVIDER=openai
EMBEDDING_MODEL=text-embedding-3-small
GENERATION_PROVIDER=openai
GENERATION_MODEL=gpt-5.2
LLM_ENABLED=true
RAG_ENABLED=true
```

### 3. 建库

命令行方式：

```bash
python ingestion/build_chroma_kb.py --rebuild
```

或通过接口方式：

```http
POST /system/build-real-kb
```

建库完成后，系统会优先使用 `chromadb` 检索。

## 运行逻辑

1. 用户提交案件描述到 `/mediate`
2. 后端完成纠纷识别和情绪识别
3. 系统优先从 Chroma 法规库与案例库检索
4. 若配置了 OpenAI Key 且检索可用，则基于检索证据进行 RAG 动态生成
5. 若 Chroma 或 LLM 不可用，则自动回退到本地规则拼装结果

## 当前说明

本代码包**已经接入了真实向量数据库与大模型的运行代码**，但要真正运行“真实法律数据库 + 动态智能生成”，仍需你：

- 提供合法取得的法规/案例导出数据
- 配置 OpenAI API Key
- 完成 Chroma 建库

如果没有这些条件，系统会自动回退到本地 seed 数据与规则生成，以保证演示稳定。

## 真实数据导入辅助（V6补充）

本包新增：

- `storage/raw/laws.template.jsonl`
- `storage/raw/cases.template.jsonl`
- `scripts/validate_real_exports.py`
- `scripts/merge_exports.py`
- `scripts/setup_env_from_template.py`
- `docs/REAL_DATA_IMPORT_GUIDE.md`

注意：本包**没有内置 1000 条真实法规/案例全文**，也**不会替你生成有效的 OpenAI API Key**。
这些内容需要你基于合法导出的官方公开数据自行准备，然后再通过脚本导入。
