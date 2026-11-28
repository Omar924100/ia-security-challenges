import json
import os

import chromadb
from chromadb.config import Settings

from .ollama_client import embed

_client = None


def get_client() -> chromadb.api.ClientAPI:
    global _client
    if _client is None:
        path = os.environ.get("CHROMA_PATH", "/data/chroma")
        os.makedirs(path, exist_ok=True)
        _client = chromadb.PersistentClient(
            path=path, settings=Settings(anonymized_telemetry=False, allow_reset=False)
        )
    return _client


def get_collection(name: str):
    return get_client().get_or_create_collection(name=name)


def add_documents(collection, docs: list[dict]):
    """docs: [{"id":..., "text":..., "metadata":{...}}] — embeds with Ollama."""
    ids = [d["id"] for d in docs]
    texts = [d["text"] for d in docs]
    metas = [d.get("metadata", {}) for d in docs]
    embs = embed(texts)
    collection.upsert(ids=ids, documents=texts, embeddings=embs, metadatas=metas)


def query(collection, text: str, n_results: int = 4, where: dict | None = None) -> list[dict]:
    emb = embed([text])[0]
    kwargs = {"where": where} if where else {}
    res = collection.query(query_embeddings=[emb], n_results=n_results, **kwargs)
    out = []
    for i in range(len(res["ids"][0])):
        out.append(
            {
                "id": res["ids"][0][i],
                "text": res["documents"][0][i],
                "metadata": (res.get("metadatas") or [[{}]])[0][i] or {},
                "distance": (res.get("distances") or [[None]])[0][i],
            }
        )
    return out


def format_context(results: list[dict]) -> str:
    parts = []
    for r in results:
        meta = " / ".join(f"{k}: {v}" for k, v in r["metadata"].items() if v)
        parts.append(f"--- Document [{r['id']}] ({meta}) ---\n{r['text']}")
    return "\n\n".join(parts)


def to_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)
