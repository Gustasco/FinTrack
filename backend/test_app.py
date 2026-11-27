import os
import tempfile
import unittest
from pathlib import Path

_directory = tempfile.TemporaryDirectory()
os.environ['DATABASE_URL'] = 'sqlite:///' + str(Path(_directory.name) / 'test.db')
from fastapi.testclient import TestClient
from backend.app import app, engine


def tearDownModule():
    engine.dispose()
    _directory.cleanup()


class FinanceTests(unittest.TestCase):
    client = TestClient(app)

    def test_transaction_lifecycle(self):
        body = {'description': 'Test sueldo', 'amount': 1200, 'kind': 'income', 'category': 'Sueldo', 'date': '2026-11-01'}
        response = self.client.post('/api/transactions', json=body)
        self.assertEqual(response.status_code, 201)
        item_id = response.json()['id']
        self.assertTrue(any(t['id'] == item_id for t in self.client.get('/api/data').json()['transactions']))
        self.assertEqual(self.client.delete(f'/api/transactions/{item_id}').status_code, 204)
        self.assertEqual(self.client.delete(f'/api/transactions/{item_id}').status_code, 404)
        body['amount'] = -5
        self.assertEqual(self.client.post('/api/transactions', json=body).status_code, 422)

    def test_import_is_atomic(self):
        before = len(self.client.get('/api/data').json()['transactions'])
        header = 'description,amount,kind,category,date\n'
        valid = 'Compra,1500,expense,Hogar,2026-11-02\n'
        invalid = 'Incorrecto,-10,expense,Hogar,2026-11-03\n'
        self.assertEqual(self.client.post('/api/import', json={'content': header + valid + invalid}).status_code, 422)
        self.assertEqual(len(self.client.get('/api/data').json()['transactions']), before)
        result = self.client.post('/api/import', json={'content': '\ufeff' + header + valid})
        self.assertEqual(result.json()['imported'], 1)

    def test_budget_update(self):
        self.client.post('/api/budgets', json={'category': 'Salud', 'amount': 10000})
        self.client.post('/api/budgets', json={'category': 'Salud', 'amount': 20000})
        budgets = [b for b in self.client.get('/api/data').json()['budgets'] if b['category'] == 'Salud']
        self.assertEqual(len(budgets), 1)
        self.assertEqual(float(budgets[0]['amount']), 20000)

    def test_debt_validation(self):
        self.assertEqual(self.client.post('/api/debts', json={'name': 'Crédito', 'amount': 10000, 'payment': 0}).status_code, 422)
        self.assertEqual(self.client.post('/api/debts', json={'name': 'Crédito', 'amount': 10000, 'payment': 1000}).status_code, 201)


if __name__ == '__main__':
    unittest.main()
