import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]

# 先加载项目根目录 .env，再读取 os.getenv
load_dotenv(BASE_DIR / ".env", override=False)

APP_NAME = "智慧调解助手 API"
APP_DESCRIPTION = "面向基层调解场景的分层式智能辅助后端服务（V5：真实检索与大模型接入版）"
APP_VERSION = "0.6.0"

DATA_DIR = BASE_DIR / "data"
STORAGE_DIR = BASE_DIR / "storage"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

CHROMA_DIR = Path(os.getenv("CHROMA_PERSIST_DIR", str(STORAGE_DIR / "chroma")))
CHROMA_DIR.mkdir(parents=True, exist_ok=True)

LEGAL_KB_PATH = Path(os.getenv("LEGAL_KB_PATH", str(DATA_DIR / "legal_knowledge_base.json")))
CASE_KB_PATH = Path(os.getenv("CASE_KB_PATH", str(DATA_DIR / "case_knowledge_base.json")))

# Runtime mode
KNOWLEDGE_BACKEND = os.getenv("KNOWLEDGE_BACKEND", "auto")  # auto/local_json/chromadb
VECTOR_BACKEND = os.getenv("VECTOR_BACKEND", "auto")  # auto/in_memory_weighted/chromadb
KNOWLEDGE_RETRIEVAL_MODE = os.getenv("KNOWLEDGE_RETRIEVAL_MODE", "dual_kb_retrieval")

# Chroma
CHROMA_MODE = os.getenv("CHROMA_MODE", "persistent")  # persistent/http
CHROMA_HOST = os.getenv("CHROMA_HOST", "localhost")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8001"))
CHROMA_SSL = os.getenv("CHROMA_SSL", "false").lower() == "true"
LAW_COLLECTION_NAME = os.getenv("LAW_COLLECTION_NAME", "laws_collection")
CASE_COLLECTION_NAME = os.getenv("CASE_COLLECTION_NAME", "cases_collection")

# OpenAI-compatible / LLM
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "").strip()

EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "openai")  # openai/local
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

GENERATION_PROVIDER = os.getenv("GENERATION_PROVIDER", "openai")  # openai/rule
GENERATION_MODEL = os.getenv("GENERATION_MODEL", "gpt-5.2").strip()

LLM_ENABLED = os.getenv("LLM_ENABLED", "true").lower() == "true"
RAG_ENABLED = os.getenv("RAG_ENABLED", "true").lower() == "true"

RETRIEVAL_TOP_K_LAWS = int(os.getenv("RETRIEVAL_TOP_K_LAWS", "5"))
RETRIEVAL_TOP_K_CASES = int(os.getenv("RETRIEVAL_TOP_K_CASES", "3"))

# Ingestion
LAW_SOURCE_EXPORT = Path(os.getenv("LAW_SOURCE_EXPORT", str(STORAGE_DIR / "raw" / "laws.jsonl")))
CASE_SOURCE_EXPORT = Path(os.getenv("CASE_SOURCE_EXPORT", str(STORAGE_DIR / "raw" / "cases.jsonl")))
INGEST_CHUNK_SIZE = int(os.getenv("INGEST_CHUNK_SIZE", "400"))
INGEST_CHUNK_OVERLAP = int(os.getenv("INGEST_CHUNK_OVERLAP", "50"))

DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


def get_allowed_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "")
    origins = [item.strip() for item in raw.split(",") if item.strip()]
    return origins or DEFAULT_CORS_ORIGINS


def has_openai_credentials() -> bool:
    return bool(OPENAI_API_KEY)


def wants_chroma() -> bool:
    return KNOWLEDGE_BACKEND in {"auto", "chromadb"} or VECTOR_BACKEND in {"auto", "chromadb"}


def llm_generation_enabled() -> bool:
    return (
        LLM_ENABLED
        and RAG_ENABLED
        and has_openai_credentials()
        and GENERATION_PROVIDER == "openai"
        and bool(GENERATION_MODEL)
    )