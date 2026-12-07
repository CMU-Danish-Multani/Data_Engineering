"""RAG contracts and grounding checks; no credentials or model downloads required."""
import importlib.util
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from fastapi.testclient import TestClient
from main import create_app
from stock_db.backend.rag.indexing import chunks, corpus_digest, paragraphs
from stock_db.backend.rag.schemas import Question
from stock_db.backend.rag.service import RagService, RagUnavailable, validate_answer, where_filter


def tokenizer(text, **kwargs):
    return {'offset_mapping': [(m.start(), m.end()) for m in re.finditer(r'\S+', text)]}


class ChunkTests(unittest.TestCase):
    def test_exact_substrings_overlap_and_limit(self):
        original = ' '.join(f'word{i}' for i in range(530))
        result = list(chunks([original], tokenizer))
        self.assertEqual(len(result), 3)
        self.assertTrue(all(len(text.split()) <= 220 and text in original for text in result))
        self.assertEqual(result[0].split()[-32:], result[1].split()[:32])
        self.assertEqual(result[-1].split()[-1], 'word529')

    @unittest.skipUnless(importlib.util.find_spec('bs4'), 'Install the rag extra for HTML tests')
    def test_tables_scripts_and_boilerplate_excluded(self):
        html = '<p>We are seeing strong demand for our cloud infrastructure and artificial intelligence services.</p><table><tr><td>Revenue 99999</td></tr></table><script>bad()</script><h2>Forward-looking statements</h2><p>This disclaimer should not be embedded in our corpus.</p>'
        result = paragraphs(html)
        self.assertEqual(len(result), 1)
        self.assertIn('strong demand', result[0])
        self.assertNotIn('99999', ''.join(result))

    def test_digest_includes_source_content_and_period(self):
        doc = {'_id':'accession','html':'text','ticker':'MSFT','fiscal_year':2025,
               'fiscal_quarter':4,'period_end':'2025-06-30','source_url':'url','filed':'2025-07-30'}
        self.assertEqual(corpus_digest([doc]), corpus_digest([dict(doc)]))
        self.assertNotEqual(corpus_digest([doc]), corpus_digest([dict(doc, html='new text')]))


class GroundingTests(unittest.TestCase):
    def test_rejects_fabricated_and_missing_citations(self):
        for answer, citations in [('Revenue rose [S99].', ['S99']), ('Revenue rose.', []), ('Revenue rose [S1].', [])]:
            with self.assertRaises(ValueError):
                validate_answer(json.dumps({'answer':answer,'citations':citations,'insufficient_evidence':False}), {'S1'})

    def test_accepts_grounded_answer_or_abstention(self):
        result = validate_answer(json.dumps({'answer':'Management reports demand [S1].','citations':['S1'],'insufficient_evidence':False}), {'S1'})
        self.assertFalse(result.insufficient_evidence)
        validate_answer(json.dumps({'answer':'The evidence does not answer this question.','citations':[],'insufficient_evidence':True}), set())

    def test_adds_valid_declared_citations_missing_inline(self):
        result = validate_answer(json.dumps({'answer':'Management reports demand.','citations':['S1'],'insufficient_evidence':False}), {'S1'})
        self.assertEqual(result.answer, 'Management reports demand. [S1]')

    def test_explicit_year_overrides_latest(self):
        where = where_filter(Question(question='What changed?',ticker='MSFT',fiscal_year=2024), {'MSFT':'2025-06-30'})
        self.assertNotIn('period_end', str(where))
        self.assertIn('2024', str(where))

    def test_latest_is_per_company_and_null_filter_means_all(self):
        where = where_filter(Question(question='AI demand?'), {'MSFT':'2025-06-30','NVDA':'2025-01-26'})
        self.assertIn('2025-06-30', str(where))
        self.assertIn('2025-01-26', str(where))
        self.assertIsNone(where_filter(Question(question='AI demand?',latest=False), {}))

    def test_missing_key_blocks_generation(self):
        with patch.dict('os.environ', {'GROQ_API_KEY':''}):
            with self.assertRaisesRegex(RagUnavailable,'GROQ_API_KEY'):
                RagService().ask(Question(question='AI demand?'), None)


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.state.rag = RagService()
        self.app.state.engine = object()
        self.client = TestClient(self.app)

    def test_no_index_status_and_no_key_error(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict('os.environ', {'CHROMA_PERSIST_DIRECTORY':directory,'GROQ_API_KEY':''}):
            response=self.client.get('/api/rag/status')
            self.assertEqual(response.status_code,200)
            self.assertFalse(response.json()['indexed'])
            self.assertEqual(self.client.post('/api/rag/ask',json={'question':'AI demand?'}).status_code,503)

    def test_invalid_inputs(self):
        for body in ({'question':'  '},{'question':'AI demand?','ticker':'FAKE'},{'question':'AI demand?','fiscal_quarter':5}):
            self.assertEqual(self.client.post('/api/rag/ask',json=body).status_code,422)

    def test_post_cors(self):
        response=self.client.options('/api/rag/ask',headers={'Origin':'http://localhost:5173','Access-Control-Request-Method':'POST'})
        self.assertEqual(response.status_code,200)
