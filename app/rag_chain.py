import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

from app.embedding import build_embedding
from app.vector_store import search_vectors

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com")
)
model_name = os.getenv("OPENAI_MODEL", "deepseek-flash")


def clean_question(question):
    question = question.strip()
    question = question.replace(
        "\n",
        ""
    )
    return question


def classify_task(question):
    if "总结" in question:
        return "summary"
    return "qa"


def build_query_embedding(question):
    # DeepSeek 不提供 Embedding 接口，这里使用本地 BGE 模型，维度为 512
    return build_embedding(question)


def search_docs(query_vector, top_k=3):
    return search_vectors(query_vector, limit=top_k)


def retrieve_docs(question, top_k=3):
    query_vector = build_query_embedding(question)
    results = search_docs(query_vector, top_k=top_k)
    retrieved_docs = []
    for item in results:
        payload = item.payload or {}
        retrieved_docs.append({
            "file_name": payload.get("file_name", "unknown"),
            "chunk_index": payload.get("chunk_index", -1),
            "text": payload.get("text", ""),
            "score": item.score
        })
    return retrieved_docs


def ask_agent(question):
    question = clean_question(question)
    task_type = classify_task(question)
    retrieved_docs = retrieve_docs(question, top_k=3)

    if len(retrieved_docs) == 0:
        return {
            "answer": "知识库中未找到相关内容",
            "references": [],
            "task_type": task_type,
            "retrieved_docs": []
        }

    context = ""
    for doc in retrieved_docs:
        context += (
            f"[来源文件:{doc['file_name']}]\n"
            f"{doc['text']}\n\n"
        )

    prompt = f"""请基于以下知识内容回答问题。
知识内容：
{context}
用户问题：
{question}
要求：
1. 回答必须基于知识内容；
2. 回答结束后列出引用来源；
3. 使用中文回答。
"""

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {
                "role": "system",
                "content": "你是知识库问答Agent。"
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2
    )
    answer = response.choices[0].message.content

    references = []
    for index, doc in enumerate(retrieved_docs):
        references.append(
            f"[{index + 1}] {doc['file_name']} Chunk-{doc['chunk_index']}"
        )
    final_answer = (
        answer
        + "\n\n引用信息：\n"
        + "\n".join(references)
    )
    return {
        "answer": final_answer,
        "references": references,
        "task_type": task_type,
        "retrieved_docs": retrieved_docs
    }
