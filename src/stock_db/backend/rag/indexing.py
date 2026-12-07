"""Extract narrative text; keep exact source substrings under MiniLM's token limit."""
import hashlib
import json
import re

from .config import CHUNK_OVERLAP, CHUNK_TOKENS, INDEX_VERSION, MODEL


BOILERPLATE = re.compile(r'^(forward.looking statements|safe harbor|about (amazon|alphabet|meta|microsoft|nvidia)|investor (relations|contact)|media contact)', re.I)


def paragraphs(html):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, 'html.parser')
    for element in soup(['script', 'style', 'table', 'noscript']):
        element.decompose()
    # Keep paragraph boundaries, including SEC releases that use divs instead of p tags.
    for element in soup.find_all(['p', 'div', 'li', 'h1', 'h2', 'h3', 'h4', 'br']):
        element.insert_before('\n')
        element.insert_after('\n')
    lines = []
    for line in soup.get_text().splitlines():
        line = re.sub(r'\s+', ' ', line).strip()
        if BOILERPLATE.match(line):
            break
        if len(line) >= 45 and len(re.findall(r'[A-Za-z]', line)) > len(line) * .45:
            lines.append(line)
    return lines


def chunks(texts, tokenizer, size=CHUNK_TOKENS, overlap=CHUNK_OVERLAP):
    if not 0 <= overlap < size:
        raise ValueError('Overlap must be less than chunk size')
    for paragraph in texts:
        encoded = tokenizer(paragraph, add_special_tokens=False, return_offsets_mapping=True)
        offsets = encoded['offset_mapping']
        for start in range(0, len(offsets), size - overlap):
            end = min(start + size, len(offsets))
            if end <= start:
                break
            passage = paragraph[offsets[start][0]:offsets[end - 1][1]].strip()
            if passage:
                yield passage
            if end == len(offsets):
                break


def corpus_digest(documents):
    manifest = [(d['_id'], hashlib.sha256(d['html'].encode()).hexdigest(),
                 d['ticker'], d['fiscal_year'], d['fiscal_quarter'], d['period_end'],
                 d['source_url'], d['filed']) for d in documents]
    return hashlib.sha256(json.dumps([MODEL, INDEX_VERSION, CHUNK_TOKENS, CHUNK_OVERLAP,
                                     sorted(manifest)], sort_keys=True).encode()).hexdigest()


def records(document, tokenizer):
    from urllib.parse import urlparse
    source_url = urlparse(document['source_url'])
    if source_url.scheme != 'https' or source_url.hostname not in ('www.sec.gov', 'sec.gov'):
        raise ValueError('Expected an SEC source URL')
    source_id = str(document['_id'])
    source_hash = hashlib.sha256(document['html'].encode()).hexdigest()
    for index, passage in enumerate(chunks(paragraphs(document['html']), tokenizer)):
        yield {
            'id': f'{source_id}:{index}', 'text': passage,
            'metadata': {'source_id': source_id, 'ticker': document['ticker'],
                         'fiscal_year': int(document['fiscal_year']), 'fiscal_quarter': int(document['fiscal_quarter']),
                         'period_end': document['period_end'], 'filed': document['filed'],
                         'source_url': document['source_url'], 'source_type': 'earnings_release',
                         'source_hash': source_hash, 'chunk_index': index, 'embedding_model': MODEL},
        }
