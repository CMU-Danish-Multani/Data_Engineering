"""HTTP validation and database failure handling without a live database."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from sqlalchemy.exc import OperationalError
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from main import create_app
from stock_db.backend.database import get_connection


class BackendTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.dependency_overrides[get_connection] = lambda: object()
        self.client = TestClient(self.app)

    def test_invalid_period_and_range(self):
        self.assertEqual(self.client.get('/api/companies/MSFT/financials?period=weekly').status_code, 422)
        self.assertEqual(self.client.get('/api/companies/MSFT/financials?start_year=2025&end_year=2019').status_code, 422)

    def test_fund_pagination_is_bounded(self):
        self.assertEqual(self.client.get('/api/funds/changes?security=NVDA&limit=101').status_code, 422)
        self.assertEqual(self.client.get('/api/funds/changes?security=NVDA&offset=-1').status_code, 422)
        self.assertEqual(self.client.get('/api/funds/changes?security=NVDA&sort=drop').status_code, 422)

    def test_unknown_company(self):
        with patch('stock_db.backend.routes.companies.rows', return_value=[]):
            self.assertEqual(self.client.get('/api/companies/UNKNOWN/products').status_code, 404)

    def test_database_error_does_not_leak_secrets(self):
        with patch('stock_db.backend.routes.overview.rows', side_effect=OperationalError('secret SQL', {}, Exception('secret password'))):
            response = self.client.get('/api/overview')
        self.assertEqual(response.status_code, 503)
        self.assertNotIn('secret', response.text)

    def test_cors_for_local_frontend(self):
        response = self.client.options('/api/overview', headers={
            'Origin': 'http://localhost:5173', 'Access-Control-Request-Method': 'GET'})
        self.assertEqual(response.headers['access-control-allow-origin'], 'http://localhost:5173')

    def test_openapi_has_four_dashboard_areas_but_no_rag(self):
        paths = self.client.get('/openapi.json').json()['paths']
        for path in ('/api/overview', '/api/companies/{ticker}/financials',
                     '/api/companies/{ticker}/products', '/api/funds/changes'):
            self.assertIn(path, paths)
        self.assertFalse(any('ask' in path for path in paths))


if __name__ == '__main__':
    unittest.main()
