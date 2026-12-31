import os
import uuid
from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from app.document_loader import SUPPORTED_TYPES, parse_document, split_text
from app.rag_chain import ask_agent, clean_question
from app.vector_store import (
    client as qdrant_client,
    delete_file_index,
    list_documents,
    save_chunks,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DOCUMENTS_DIR = BASE_DIR / "documents"
STATIC_DIR = BASE_DIR / "app" / "static"
DOCUMENTS_DIR.mkdir(exist_ok=True)
STATIC_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="知识库问答 Agent")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

MAX_QUESTION_LENGTH = 1000


class ChatRequest(BaseModel):
    question: str
    session_id: str


def index_document(file_path, display_name):
    text = parse_document(file_path)
    if not text.strip():
        raise ValueError("未解析到文本内容")
    chunks = split_text(text)
    delete_file_index(display_name)
    save_chunks(chunks, display_name)
    return len(chunks)


@app.get("/")
def index_page():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    qdrant_ok = True
    try:
        qdrant_client.get_collections()
    except Exception:
        qdrant_ok = False
    return {
        "status": "ok",
        "qdrant": qdrant_ok
    }


@app.get("/documents")
def get_documents():
    try:
        documents = list_documents()
    except Exception:
        return {
            "status": "error",
            "message": "向量数据库连接失败",
            "documents": []
        }
    return {
        "status": "success",
        "documents": documents
    }


@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    original_name = os.path.basename(file.filename or "")
    file_ext = os.path.splitext(original_name)[1].lower()
    if file_ext not in SUPPORTED_TYPES:
        return {
            "status": "error",
            "message": "文件类型不支持"
        }

    unique_name = str(uuid.uuid4()) + file_ext
    save_path = DOCUMENTS_DIR / unique_name
    content = await file.read()
    save_path.write_bytes(content)

    try:
        chunk_count = await run_in_threadpool(index_document, save_path, original_name)
    except Exception as exc:
        save_path.unlink(missing_ok=True)
        return {
            "status": "error",
            "message": f"文档解析失败: {exc}"
        }

    return {
        "status": "success",
        "file_name": unique_name,
        "original_name": original_name,
        "chunk_count": chunk_count
    }


@app.post("/chat")
def chat(request: ChatRequest):
    print("收到用户问题：")
    print(request.question)

    question = clean_question(request.question)

    if not question:
        return {
            "status": "error",
            "message": "问题不能为空"
        }

    if len(question) > MAX_QUESTION_LENGTH:
        return {
            "status": "error",
            "message": "问题长度超出限制"
        }

    result = ask_agent(question)
    return {
        "status": "success",
        "task_type": result["task_type"],
        "answer": result["answer"],
        "references": result["references"]
    }
