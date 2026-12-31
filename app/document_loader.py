import os
from docx import Document
from pypdf import PdfReader

SUPPORTED_TYPES = (".txt", ".md", ".pdf", ".docx")


def parse_pdf(file_path):
    reader = PdfReader(file_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text


def parse_docx(file_path):
    doc = Document(file_path)
    return "\n".join(paragraph.text for paragraph in doc.paragraphs)


def parse_document(file_path):
    file_ext = os.path.splitext(file_path)[1].lower()
    if file_ext in (".txt", ".md"):
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    if file_ext == ".pdf":
        return parse_pdf(file_path)
    if file_ext == ".docx":
        return parse_docx(file_path)
    raise ValueError("文件类型不支持")


def load_documents(path):
    all_docs = []
    for file_name in os.listdir(path):
        file_path = os.path.join(path, file_name)
        if not os.path.isfile(file_path):
            continue
        file_ext = os.path.splitext(file_name)[1].lower()
        if file_ext not in SUPPORTED_TYPES:
            continue
        all_docs.append(parse_document(file_path))
    return all_docs


def split_text(text, chunk_size=200, overlap=50):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        if end >= len(text):
            break
        start += (chunk_size - overlap)
    return chunks
