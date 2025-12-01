import sys
import os
import pytest
import json
from unittest.mock import Mock, patch

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app as flask_app


@pytest.fixture
def app():
    flask_app.config['TESTING'] = True
    return flask_app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def mock_db():
    with patch('app.get_db_connection') as mock_conn:
        mock_connection = Mock()
        mock_cursor = Mock()

        mock_connection.__enter__ = Mock(return_value=mock_connection)
        mock_connection.__exit__ = Mock(return_value=None)
        mock_connection.cursor.return_value.__enter__ = Mock(return_value=mock_cursor)
        mock_connection.cursor.return_value.__exit__ = Mock(return_value=None)

        mock_conn.return_value = mock_connection
        yield mock_connection, mock_cursor


class TestWalletAPI:

    def test_get_wallet_balance(self, client, mock_db):
        mock_connection, mock_cursor = mock_db
        mock_cursor.fetchone.return_value = (1000.50,)

        response = client.get('/api/v1/wallets/1')

        assert response.status_code == 200
        assert response.json == {"id": "1", "money": 1000.50}

    def test_deposit_money(self, client, mock_db):
        mock_connection, mock_cursor = mock_db
        mock_cursor.fetchone.return_value = (1100.00,)

        data = {
            "operation_type": "DEPOSIT",
            "amount": 100
        }

        response = client.post(
            '/api/v1/wallets/1/operation',
            data=json.dumps(data),
            content_type='application/json'
        )

        assert response.status_code == 201
        assert response.json == {"id": "1", "new sum": 1100.00}

    def test_withdraw_money_success(self, client, mock_db):
        mock_connection, mock_cursor = mock_db

        mock_cursor.fetchone.side_effect = [
            (1000.00,),  # Текущий баланс
            (700.00,)  # Новый баланс
        ]

        data = {
            "operation_type": "WITHDRAW",
            "amount": 300
        }

        response = client.post(
            '/api/v1/wallets/1/operation',
            data=json.dumps(data),
            content_type='application/json'
        )

        assert response.status_code == 201
        assert response.json == {"id": "1", "new sum": 700.00}

    def test_withdraw_insufficient_funds(self, client, mock_db):
        mock_connection, mock_cursor = mock_db
        mock_cursor.fetchone.return_value = (50.00,)  # Текущий баланс

        data = {
            "operation_type": "WITHDRAW",
            "amount": 100  # Больше, чем есть
        }

        response = client.post(
            '/api/v1/wallets/1/operation',
            data=json.dumps(data),
            content_type='application/json'
        )

        assert response.status_code == 400
        assert "Insufficient funds" in response.json["error"]

    def test_invalid_operation_type(self, client):
        data = {
            "operation_type": "INVALID_TYPE",
            "amount": 100
        }

        response = client.post(
            '/api/v1/wallets/1/operation',
            data=json.dumps(data),
            content_type='application/json'
        )

        assert response.status_code == 400
        assert "Invalid operation type" in response.json["error"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])