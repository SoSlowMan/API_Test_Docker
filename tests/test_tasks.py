import pytest
import json
from unittest.mock import Mock, patch
from app import app


class TestMoneyOperations:

    @pytest.fixture
    def client(self):
        app.config['TESTING'] = True
        with app.test_client() as client:
            yield client

    @pytest.fixture
    def mock_connection(self):
        with patch('app.connection') as mock_conn:
            yield mock_conn

    def test_deposit_success(self, client, mock_connection):
        wallet_id = "123"
        mock_cursor = Mock()
        mock_connection.cursor.return_value.__enter__ = Mock(return_value=mock_cursor)
        mock_connection.cursor.return_value.__exit__ = Mock(return_value=None)
        mock_cursor.fetchone.return_value = [1500]

        data = {
            "operation_type": "DEPOSIT",
            "amount": 500
        }

        response = client.post(f'/api/v1/wallets/{wallet_id}/operation',
                               data=json.dumps(data),
                               content_type='application/json')

        assert response.status_code == 201
        assert response.json == {"id": "123", "new sum": 1500}
        mock_cursor.execute.assert_called_once_with(
            "UPDATE wallets "
            "SET money = money + 500 "
            "WHERE wallets_id = 123 "
            "RETURNING money;")

    def test_withdraw_success(self, client, mock_connection):
        wallet_id = "456"
        mock_cursor = Mock()
        mock_connection.cursor.return_value.__enter__ = Mock(return_value=mock_cursor)
        mock_connection.cursor.return_value.__exit__ = Mock(return_value=None)
        mock_cursor.fetchone.return_value = [500]

        data = {
            "operation_type": "WITHDRAW",
            "amount": 300
        }

        response = client.post(f'/api/v1/wallets/{wallet_id}/operation',
                               data=json.dumps(data),
                               content_type='application/json')

        assert response.status_code == 201
        assert response.json == {"id": "456", "new sum": 500}
        mock_cursor.execute.assert_called_once_with(
            "UPDATE wallets "
            "SET money = money - 300 "
            "WHERE wallets_id = 456 "
            "RETURNING money;")

    def test_invalid_operation_type(self, client, mock_connection):
        wallet_id = "123"
        mock_cursor = Mock()
        mock_connection.cursor.return_value.__enter__ = Mock(return_value=mock_cursor)
        mock_connection.cursor.return_value.__exit__ = Mock(return_value=None)

        data = {
            "operation_type": "INVALID_OPERATION",
            "amount": 100
        }

        response = client.post(f'/api/v1/wallets/{wallet_id}/operation',
                               data=json.dumps(data),
                               content_type='application/json')

        assert response.status_code == 400

    def test_missing_operation_type(self, client):
        wallet_id = "123"
        data = {
            "amount": 100
        }

        response = client.post(f'/api/v1/wallets/{wallet_id}/operation',
                               data=json.dumps(data),
                               content_type='application/json')

        assert response.status_code == 400

    def test_missing_amount(self, client):
        wallet_id = "123"
        data = {
            "operation_type": "DEPOSIT"
        }

        response = client.post(f'/api/v1/wallets/{wallet_id}/operation',
                               data=json.dumps(data),
                               content_type='application/json')

        assert response.status_code == 400

    def test_invalid_amount_type(self, client):
        wallet_id = "123"
        data = {
            "operation_type": "DEPOSIT",
            "amount": "not_a_number"
        }

        response = client.post(f'/api/v1/wallets/{wallet_id}/operation',
                               data=json.dumps(data),
                               content_type='application/json')

        assert response.status_code in [400, 500]

    def test_negative_amount(self, client, mock_connection):
        wallet_id = "123"
        mock_cursor = Mock()
        mock_connection.cursor.return_value.__enter__ = Mock(return_value=mock_cursor)
        mock_connection.cursor.return_value.__exit__ = Mock(return_value=None)
        mock_cursor.fetchone.return_value = [1000]

        data = {
            "operation_type": "DEPOSIT",
            "amount": -100
        }

        response = client.post(f'/api/v1/wallets/{wallet_id}/operation',
                               data=json.dumps(data),
                               content_type='application/json')

        assert response.status_code == 400

    def test_wallet_id_with_special_characters(self, client):
        wallet_id = "123abc!"
        data = {
            "operation_type": "DEPOSIT",
            "amount": 100
        }

        response = client.post(f'/api/v1/wallets/{wallet_id}/operation',
                               data=json.dumps(data),
                               content_type='application/json')

        assert response.status_code == 400

    def test_database_error(self, client, mock_connection):
        wallet_id = "123"
        mock_cursor = Mock()
        mock_connection.cursor.return_value.__enter__ = Mock(return_value=mock_cursor)
        mock_connection.cursor.return_value.__exit__ = Mock(return_value=None)
        mock_cursor.execute.side_effect = Exception("Database error")

        data = {
            "operation_type": "DEPOSIT",
            "amount": 100
        }

        with pytest.raises(Exception):
            client.post(f'/api/v1/wallets/{wallet_id}/operation',
                        data=json.dumps(data),
                        content_type='application/json')