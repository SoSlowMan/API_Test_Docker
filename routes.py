import logging
from flask import request
import psycopg2

from exceptions import (
    InvalidWalletIDError,
    WalletNotFoundError,
    InvalidOperationTypeError,
    InvalidAmountError,
    InsufficientFundsError,
    InvalidJSONError,
    TransactionConflictError
)

logger = logging.getLogger(__name__)

SHOW_MONEY = """
    SELECT money 
    FROM wallets 
    WHERE wallets_id = %s 
    FOR UPDATE;
"""
ADD_AMOUNT = """
    UPDATE wallets 
    SET money = money + %s 
    WHERE wallets_id = %s 
    RETURNING money;
"""
SUBTRACT_AMOUNT = """
    UPDATE wallets 
    SET money = money - %s 
    WHERE wallets_id = %s 
    RETURNING money;
"""


def validate_wallet_id(wallet_id):
    if not wallet_id or not str(wallet_id).isdigit():
        raise InvalidWalletIDError(wallet_id)
    return int(wallet_id)


def validate_operation_data(data):
    if not data:
        raise InvalidJSONError()

    operation_type = data.get("operation_type")
    amount = data.get("amount")

    if not operation_type or not amount:
        raise InvalidJSONError("Missing 'operation_type' or 'amount'")

    return operation_type, amount


def validate_amount(amount):
    try:
        amount = float(amount)
        if amount <= 0:
            raise InvalidAmountError(amount)
        return amount
    except (ValueError, TypeError):
        raise InvalidAmountError(amount)


def get_wallet_balance(cursor, wallet_id):
    cursor.execute(SHOW_MONEY, (wallet_id,))
    result = cursor.fetchone()

    if result is None:
        raise WalletNotFoundError(wallet_id)

    return float(result[0])


def register_routes(app, get_db_connection):

    @app.route("/api/v1/wallets/<wallet_id>", methods=["GET"])
    def show_money(wallet_id):
        try:
            wallet_id_int = validate_wallet_id(wallet_id)

            connection = get_db_connection()
            with connection:
                with connection.cursor() as cursor:
                    balance = get_wallet_balance(cursor, wallet_id_int)

            return {"id": wallet_id, "money": balance}, 200

        except (InvalidWalletIDError, WalletNotFoundError, InvalidJSONError) as e:
            logger.warning(f"Client error in show_money: {e}")
            return {"error": e.message}, e.status_code
        except Exception as e:
            logger.error(f"Server error in show_money: {e}")
            return {"error": "Internal server error"}, 500

    @app.route("/api/v1/wallets/<wallet_id>/operation", methods=["POST"])
    def money_operations(wallet_id):
        try:
            wallet_id_int = validate_wallet_id(wallet_id)
            operation_type, amount_raw = validate_operation_data(request.get_json())
            amount = validate_amount(amount_raw)

            if operation_type not in ["DEPOSIT", "WITHDRAW"]:
                raise InvalidOperationTypeError(operation_type)

            connection = get_db_connection()
            with connection:
                with connection.cursor() as cursor:
                    if operation_type == "DEPOSIT":
                        cursor.execute(ADD_AMOUNT, (amount, wallet_id_int))
                        new_balance = cursor.fetchone()[0]

                    elif operation_type == "WITHDRAW":
                        current_balance = get_wallet_balance(cursor, wallet_id_int)

                        if current_balance < amount:
                            raise InsufficientFundsError(
                                wallet_id_int,
                                current_balance,
                                amount
                            )

                        cursor.execute(SUBTRACT_AMOUNT, (amount, wallet_id_int))
                        new_balance = cursor.fetchone()[0]

            return {"id": wallet_id, "new sum": new_balance}, 201

        except (InvalidWalletIDError, WalletNotFoundError, InvalidOperationTypeError,
                InvalidAmountError, InsufficientFundsError, InvalidJSONError) as e:
            logger.warning(f"Client error in money_operations: {e}")
            return {"error": e.message}, e.status_code

        except psycopg2.errors.DeadlockDetected:
            logger.warning(f"Deadlock detected for wallet {wallet_id}")
            error = TransactionConflictError()
            return {"error": error.message}, error.status_code

        except Exception as e:
            logger.error(f"Server error in money_operations: {e}")
            return {"error": "Internal server error"}, 500

    @app.route("/health", methods=["GET"])
    def health_check():
        try:
            connection = get_db_connection()
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            connection.close()
            return {"status": "healthy", "database": "connected"}, 200
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {"status": "unhealthy", "database": "disconnected", "error": str(e)}, 500