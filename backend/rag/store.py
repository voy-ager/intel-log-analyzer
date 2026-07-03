import chromadb
import re
import os
from chromadb.config import Settings as ChromaSettings
from typing import List, Optional
from api.config import get_settings
from rag.embedder import embed_text

settings = get_settings()
_client = None
_collection = None
COLLECTION_NAME = "firmware_failures"


def get_client():
    global _client
    if _client is None:
        persist_dir = os.path.abspath(settings.chroma_persist_dir)
        os.makedirs(persist_dir, exist_ok=True)
        _client = chromadb.PersistentClient(
            path=persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
    return _client


def get_collection():
    global _collection
    if _collection is None:
        client = get_client()
        _collection = client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
    return _collection


def add_failure(
    log_id: str,
    log_content: str,
    failure_type: str,
    component: str,
    platform: str,
    root_cause: str,
    resolution: str,
    severity: str,
    build_id: str = "",
):
    safe_log_id = re.sub(r'[^a-zA-Z0-9_\-]', '_', str(log_id))[:100]
    collection = get_collection()
    embedding = embed_text(log_content)

    collection.upsert(
        ids=[safe_log_id],
        embeddings=[embedding],
        documents=[log_content],
        metadatas=[{
            "failure_type": failure_type,
            "component": component,
            "platform": platform,
            "root_cause": root_cause,
            "resolution": resolution,
            "severity": severity,
            "build_id": build_id,
        }]
    )


def search_similar(
    query_log: str,
    n_results: int = 5,
    failure_type_filter: Optional[str] = None,
) -> List[dict]:
    collection = get_collection()

    if collection.count() == 0:
        return []

    embedding = embed_text(query_log)
    where = {"failure_type": failure_type_filter} if failure_type_filter else None

    results = collection.query(
        query_embeddings=[embedding],
        n_results=min(n_results, collection.count()),
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    similar = []
    for i, doc_id in enumerate(results["ids"][0]):
        meta = results["metadatas"][0][i]
        distance = results["distances"][0][i]
        similarity = round(1 - distance, 3)

        similar.append({
            "log_id": doc_id,
            "similarity_score": similarity,
            "snippet": results["documents"][0][i][:300],
            "failure_type": meta.get("failure_type", ""),
            "component": meta.get("component", ""),
            "platform": meta.get("platform", ""),
            "root_cause": meta.get("root_cause", ""),
            "resolution": meta.get("resolution", ""),
            "severity": meta.get("severity", ""),
        })

    return sorted(similar, key=lambda x: x["similarity_score"], reverse=True)


def get_collection_stats() -> dict:
    collection = get_collection()
    return {
        "total_entries": collection.count(),
        "collection_name": COLLECTION_NAME,
    }