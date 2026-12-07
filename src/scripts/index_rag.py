"""Build a complete Chroma index from MongoDB releases; publish only after success."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import uuid

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from stock_db.backend.rag.config import MODEL, ROOT, model_cache, store_path
from stock_db.backend.rag.indexing import corpus_digest, records


@contextmanager
def index_lock(path):
    import fcntl
    with path.open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError('Another index build is running.') from exc
        try:
            yield
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def build(force=False):
    load_dotenv(ROOT / 'src/stock_db/alembic_migration/.env')
    if not os.getenv('MONGODB_URI'):
        raise RuntimeError('Set MONGODB_URI in src/stock_db/alembic_migration/.env first.')
    from pymongo import MongoClient
    import chromadb
    from sentence_transformers import SentenceTransformer
    path = store_path()
    path.mkdir(parents=True, exist_ok=True)
    with index_lock(path / 'index.lock'):
        with MongoClient(os.environ['MONGODB_URI'], serverSelectionTimeoutMS=10000) as mongo:
            collection = mongo.get_default_database('stock_intelligence').earnings_releases
            docs = list(collection.find(
                {'ticker': {'$in': ['MSFT', 'AMZN', 'GOOGL', 'META', 'NVDA']}},
                {'text': 0},
            ))
            docs.sort(key=lambda doc: (doc['ticker'], doc['period_end'], doc['filed'], doc['_id']))
        # A later release for the same period supersedes earlier ones in the searchable corpus.
        latest = {(doc['ticker'], doc['period_end']): doc for doc in docs}
        documents = list(latest.values())
        if not documents:
            raise RuntimeError('No earnings releases found. Run fetch_earnings_releases.py first.')
        digest = corpus_digest(documents)
        active = path / 'active.json'
        client = chromadb.PersistentClient(path=str(path))
        if active.exists() and not force:
            old = json.loads(active.read_text())
            if old.get('digest') == digest:
                existing = client.get_collection(old['collection'], embedding_function=None)
                if existing.count() == old['chunks']:
                    print(f"Index unchanged: {old['documents']} releases, {old['chunks']} chunks.")
                    return
        model = SentenceTransformer(MODEL, cache_folder=str(model_cache()), device='cpu')
        if model.max_seq_length < 222:
            raise RuntimeError('Embedding model token limit is smaller than configured chunks.')
        name = f'releases-{digest[:12]}-{uuid.uuid4().hex[:8]}'
        target = client.create_collection(name, embedding_function=None,
                                         configuration={'hnsw': {'space': 'cosine'}})
        count = 0
        try:
            for document in documents:
                batch = list(records(document, model.tokenizer))
                if not batch:
                    raise RuntimeError(f"No narrative chunks found for {document['_id']}; index not published.")
                for start in range(0, len(batch), 64):
                    part = batch[start:start+64]
                    vectors = model.encode([r['text'] for r in part], normalize_embeddings=True).tolist()
                    target.upsert(ids=[r['id'] for r in part], documents=[r['text'] for r in part],
                                  metadatas=[r['metadata'] for r in part], embeddings=vectors)
                count += len(batch)
                print(f"{document['ticker']} FY{document['fiscal_year']} Q{document['fiscal_quarter']}: {len(batch)} passages", flush=True)
            manifest = {'collection': name, 'digest': digest, 'model': MODEL, 'documents': len(documents),
                        'chunks': count, 'indexed_at': datetime.now(timezone.utc).isoformat(),
                        'years': sorted({d['fiscal_year'] for d in documents}),
                        'tickers': sorted({d['ticker'] for d in documents})}
            temporary = path / 'active.tmp'
            temporary.write_text(json.dumps(manifest, indent=2))
            os.replace(temporary, active)
        except BaseException:
            client.delete_collection(name)
            raise
        print(f'Published {count} passages from {len(documents)} releases. Restart the backend if it is running.')
        # Old collections remain available for any in-flight requests; never delete them automatically.


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--force', action='store_true', help='Build a new index even if the sources are unchanged')
    args = parser.parse_args()
    try:
        build(args.force)
    except Exception as exc:
        # Database/client errors can contain connection details; do not print them.
        if isinstance(exc, (RuntimeError, ImportError)):
            print(str(exc), file=sys.stderr)
        else:
            print(f'Indexing failed ({type(exc).__name__}); the previous active index is unchanged.', file=sys.stderr)
        sys.exit(1)
