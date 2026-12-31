from pathlib import Path
from sentence_transformers import SentenceTransformer

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "bge-small-zh-v1.5"
MODEL_NAME = str(MODEL_PATH) if MODEL_PATH.exists() else "BAAI/bge-small-zh-v1.5"
model = SentenceTransformer(MODEL_NAME)


def build_embedding(text):
    return model.encode(text).tolist()
