"""Finding document chunks in Pinecone.

Retrieval in three steps:
  1. Vector search, filtered by machine model (and by alarm code if there is one).
  2. Merge the results.
  3. Rerank: a second model reads the question with each chunk and keeps the best.
"""
import logging
from functools import lru_cache

from pinecone import Pinecone

from app import config, llm

log = logging.getLogger("search")
RERANK_MODEL = "bge-reranker-v2-m3"


@lru_cache
def pinecone_client() -> Pinecone:
    if not config.PINECONE_API_KEY:
        raise RuntimeError("Add PINECONE_API_KEY to backend/.env")
    return Pinecone(api_key=config.PINECONE_API_KEY)


@lru_cache
def index():
    return pinecone_client().Index(config.PINECONE_INDEX)


def rerank(question: str, chunks: list[dict], top_n: int) -> list[dict]:
    if len(chunks) <= top_n:
        return chunks
    try:
        result = pinecone_client().inference.rerank(
            model=RERANK_MODEL, query=question, documents=[c["text"][:3000] for c in chunks],
            top_n=top_n, return_documents=False,
        )
        return [chunks[item.index] for item in result.data]
    except Exception as error:   # reranking is a bonus; vector order still works
        log.warning("Rerank skipped: %s", error)
        return sorted(chunks, key=lambda c: c["score"], reverse=True)[:top_n]


def search(question: str, model: str | None = None, error_code: str | None = None,
           document_types: list[str] | None = None, top_n: int = 4) -> list[dict]:
    vector = llm.embed([llm.query_text(question)])[0]

    base = {}
    if model:
        base["model"] = {"$in": [model, ""]}     # "" = general documents such as SOPs
    if document_types:
        base["document_type"] = {"$in": document_types}
    filters = [base]
    if error_code:
        filters.append({**base, "error_codes": {"$in": [error_code]}})

    found = {}
    for one_filter in filters:
        response = index().query(vector=vector, top_k=10, include_metadata=True,
                                 namespace=config.PINECONE_NAMESPACE, filter=one_filter or None)
        for match in response.matches:
            found[match.id] = {**match.metadata, "score": match.score}
    return rerank(question, list(found.values()), top_n)
