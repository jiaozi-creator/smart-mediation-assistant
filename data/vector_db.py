import hashlib
import math
import re
from dataclasses import dataclass
from typing import Any, Iterable, Protocol

from api import settings


def tokenize(text: str) -> list[str]:
    text = re.sub(r"[，。、“”‘’；：,.!?()（）\n\r\t]", " ", text or "")
    raw_tokens = [token.strip().lower() for token in text.split() if token.strip()]
    tokens = list(raw_tokens)
    if not raw_tokens:
        return []
    compact = "".join(raw_tokens)
    for size in (2, 3, 4):
        if len(compact) >= size:
            tokens.extend(compact[i : i + size] for i in range(len(compact) - size + 1))
    return tokens


@dataclass
class SearchHit:
    payload: dict[str, Any]
    score: float
    matched_tokens: list[str]


class Embedder(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    def embed_query(self, text: str) -> list[float]: ...


class SimpleHashEmbedder:
    """Fallback embedder for offline runs and tests."""

    def __init__(self, dimensions: int = 64) -> None:
        self.dimensions = dimensions

    def _embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dimensions
        for token in tokenize(text):
            digest = hashlib.md5(token.encode("utf-8")).digest()
            bucket = digest[0] % self.dimensions
            vec[bucket] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [round(v / norm, 6) for v in vec]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


class OpenAIEmbedder:
    def __init__(self, model: str | None = None) -> None:
        from openai import OpenAI

        kwargs: dict[str, Any] = {"api_key": settings.OPENAI_API_KEY}
        if settings.OPENAI_BASE_URL:
            kwargs["base_url"] = settings.OPENAI_BASE_URL
        self.client = OpenAI(**kwargs)
        self.model = model or settings.EMBEDDING_MODEL

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        response = self.client.embeddings.create(model=self.model, input=texts)
        return [item.embedding for item in response.data]

    def embed_query(self, text: str) -> list[float]:
        response = self.client.embeddings.create(model=self.model, input=[text])
        return response.data[0].embedding


class BaseVectorStore(Protocol):
    def search(
        self,
        *,
        query: str,
        dispute_type: str | None = None,
        region: str | None = None,
        limit: int = 5,
    ) -> list[SearchHit]: ...


class LocalVectorStore:
    def __init__(self, items: list[dict[str, Any]], text_fields: list[str], keyword_field: str = "keywords") -> None:
        self.items = items
        self.text_fields = text_fields
        self.keyword_field = keyword_field

    def search(
        self,
        *,
        query: str,
        dispute_type: str | None = None,
        region: str | None = None,
        limit: int = 5,
    ) -> list[SearchHit]:
        query_tokens = tokenize(query)
        hits: list[SearchHit] = []

        for item in self.items:
            if dispute_type and item.get("dispute_type") and item.get("dispute_type") != dispute_type:
                continue

            score = 0.0
            matched: list[str] = []
            if dispute_type and item.get("dispute_type") == dispute_type:
                score += 2.0
            if region and item.get("region") and region in str(item.get("region")):
                score += 1.0

            searchable_parts = [str(item.get(field, "")) for field in self.text_fields]
            searchable_text = " ".join(searchable_parts).lower()
            keywords = [str(x).lower() for x in item.get(self.keyword_field, [])]

            for token in query_tokens:
                hit = False
                if token and token in searchable_text:
                    score += 1.8
                    hit = True
                if any(token in kw for kw in keywords):
                    score += 2.2
                    hit = True
                if hit and token not in matched:
                    matched.append(token)

            if score > 0:
                hits.append(SearchHit(payload=item, score=round(score, 2), matched_tokens=matched[:12]))

        hits.sort(key=lambda item: (-item.score, item.payload.get("title", ""), item.payload.get("id", "")))
        return hits[:limit]


class ChromaVectorStore:
    def __init__(self, collection_name: str, embedder: Embedder | None = None) -> None:
        import chromadb

        self.collection_name = collection_name
        self.embedder = embedder or build_embedder()
        if settings.CHROMA_MODE == "http":
            self.client = chromadb.HttpClient(
                host=settings.CHROMA_HOST,
                port=settings.CHROMA_PORT,
                ssl=settings.CHROMA_SSL,
            )
        else:
            self.client = chromadb.PersistentClient(path=str(settings.CHROMA_DIR))
        self.collection = self.client.get_or_create_collection(name=collection_name)

    def is_available(self) -> bool:
        try:
            self.collection.count()
            return True
        except Exception:
            return False

    def count(self) -> int:
        try:
            return int(self.collection.count())
        except Exception:
            return 0

    def clear(self) -> None:
        try:
            self.client.delete_collection(name=self.collection_name)
        except Exception:
            pass
        self.collection = self.client.get_or_create_collection(name=self.collection_name)

    def add_documents(self, documents: list[dict[str, Any]]) -> int:
        if not documents:
            return 0
        ids = [str(doc["id"]) for doc in documents]
        texts = [str(doc["document"]) for doc in documents]
        metas = [dict(doc["metadata"]) for doc in documents]
        embeddings = self.embedder.embed_documents(texts)
        self.collection.upsert(ids=ids, documents=texts, metadatas=metas, embeddings=embeddings)
        return len(ids)

    def search(
        self,
        *,
        query: str,
        dispute_type: str | None = None,
        region: str | None = None,
        limit: int = 5,
    ) -> list[SearchHit]:
        if not query.strip():
            return []
        where = self._build_where(dispute_type=dispute_type, region=region)
        query_embedding = self.embedder.embed_query(query)
        kwargs: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": limit,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            kwargs["where"] = where
        result = self.collection.query(**kwargs)
        docs = result.get("documents", [[]])[0]
        metas = result.get("metadatas", [[]])[0]
        dists = result.get("distances", [[]])[0]
        query_tokens = tokenize(query)
        hits: list[SearchHit] = []
        for doc, meta, dist in zip(docs, metas, dists):
            matched = [token for token in query_tokens if token and token in (doc or "").lower()][:12]
            payload = dict(meta or {})
            if "excerpt" not in payload and doc:
                payload["excerpt"] = str(doc)[:220]
            score = round(max(0.0, 1.0 - float(dist)), 4)
            hits.append(SearchHit(payload=payload, score=score, matched_tokens=matched))
        return hits

    @staticmethod
    def _build_where(*, dispute_type: str | None, region: str | None) -> dict[str, Any] | None:
        filters: list[dict[str, Any]] = []
        if dispute_type:
            filters.append({"dispute_type": dispute_type})
        if region:
            filters.append({"region": region})
        if not filters:
            return None
        if len(filters) == 1:
            return filters[0]
        return {"$and": filters}


def build_embedder() -> Embedder:
    if settings.EMBEDDING_PROVIDER == "openai" and settings.has_openai_credentials():
        try:
            return OpenAIEmbedder()
        except Exception:
            return SimpleHashEmbedder()
    return SimpleHashEmbedder()
