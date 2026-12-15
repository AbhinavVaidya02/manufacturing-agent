"""Cut the documents into chunks, embed them and store them in Pinecone.

    python -m scripts.ingest_documents --preview    only show the chunks (no API keys needed)
    python -m scripts.ingest_documents              upload to Pinecone

Run it again after documents change: old chunks are removed first.
"""
import sys

from pinecone import ServerlessSpec

from app import config, llm, search
from app.chunking import all_chunks

BATCH = 20


def main():
    chunks = all_chunks()
    print(f"{len(chunks)} chunks from {len({c['document_id'] for c in chunks})} documents")
    if "--preview" in sys.argv:
        for chunk in chunks:
            print(f"\n----- {chunk['id']} ({len(chunk['text'])} characters)\n{chunk['text']}")
        return

    client = search.pinecone_client()
    if not client.has_index(config.PINECONE_INDEX):
        print("Creating the Pinecone index...")
        client.create_index(name=config.PINECONE_INDEX, dimension=config.EMBEDDING_SIZE, metric="cosine",
                            spec=ServerlessSpec(cloud="aws", region="us-east-1"))

    # Embed everything first, so a failure here leaves the old data in place.
    vectors = []
    for start in range(0, len(chunks), BATCH):
        batch = chunks[start:start + BATCH]
        values = llm.embed([llm.document_text(c["title"], c["text"]) for c in batch])
        for chunk, vector in zip(batch, values):
            metadata = {key: value for key, value in chunk.items() if key != "id"}
            vectors.append({"id": chunk["id"], "values": vector, "metadata": metadata})
        print(f"Embedded {len(vectors)} of {len(chunks)}")

    index = search.index()
    try:
        index.delete(delete_all=True, namespace=config.PINECONE_NAMESPACE)
    except Exception:
        pass    # the namespace does not exist on the first run
    index.upsert(vectors=vectors, namespace=config.PINECONE_NAMESPACE, batch_size=50)
    print("Uploaded. Pinecone may take a few seconds before the chunks can be searched.")


if __name__ == "__main__":
    main()
