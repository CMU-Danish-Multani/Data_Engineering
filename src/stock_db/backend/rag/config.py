import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MODEL = 'sentence-transformers/all-MiniLM-L6-v2'
CHUNK_TOKENS = 220
CHUNK_OVERLAP = 32
INDEX_VERSION = 'release-paragraphs-v1'


def store_path():
    path = Path(os.getenv('CHROMA_PERSIST_DIRECTORY', 'data/chroma')).expanduser()
    return path if path.is_absolute() else ROOT / path


def model_cache():
    return ROOT / 'data/model_cache'
