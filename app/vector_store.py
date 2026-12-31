import os
import uuid
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from app.embedding import build_embedding

COLLECTION_NAME = "personal_knowledge"
QDRANT_URL = os.getenv("QDRANT_URL", "http://127.0.0.1:6333")
client = QdrantClient(url=QDRANT_URL)


def init_collection(vector_size):
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE)
        )


def save_chunks(chunks, file_name):
    points = []
    for index, chunk in enumerate(chunks):
        vector = build_embedding(chunk)
        point_id = str(uuid.uuid4())
        points.append(
            PointStruct(
                id=point_id,
                vector=vector,
                payload={
                    "file_name": file_name,
                    "chunk_index": index,
                    "text": chunk
                }
            )
        )
    if points:
        init_collection(len(points[0].vector))
        client.upsert(
            collection_name=COLLECTION_NAME,
            points=points
        )
    print(f"知识片段写入完成: {len(points)}条")


def delete_file_index(file_name):
    if not client.collection_exists(COLLECTION_NAME):
        return
    client.delete(
        collection_name=COLLECTION_NAME,
        points_selector=Filter(
            must=[
                FieldCondition(
                    key="file_name",
                    match=MatchValue(value=file_name)
                )
            ]
        )
    )
    print("旧文档索引已删除")


def list_documents():
    if not client.collection_exists(COLLECTION_NAME):
        return []
    documents = {}
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=COLLECTION_NAME,
            limit=256,
            offset=offset,
            with_payload=True,
            with_vectors=False
        )
        for point in points:
            payload = point.payload or {}
            file_name = payload.get("file_name", "unknown")
            documents[file_name] = documents.get(file_name, 0) + 1
        if offset is None:
            break
    return [
        {"file_name": name, "chunk_count": count}
        for name, count in sorted(documents.items())
    ]


def search_vectors(query_vector, limit=3):
    if not client.collection_exists(COLLECTION_NAME):
        return []
    response = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=limit
    )
    return response.points
