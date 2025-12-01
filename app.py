import os
import psycopg2
from dotenv import load_dotenv
from flask import Flask, request
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

app = Flask(__name__)


def get_db_connection():
    try:
        conn = psycopg2.connect(
            database=os.environ.get("DB", "ITK"),
            user=os.environ.get("USER", "postgres"),
            password=os.environ.get("PASSWORD", "1"),
            host=os.environ.get("HOST", "database"),
            port=os.environ.get("PORT", "5432")
        )
        return conn
    except Exception as e:
        logger.error(f"Database connection error: {e}")
        raise


SHOW_MONEY = ("SELECT money "
              "FROM wallets "
              "WHERE wallets_id = %s "
              "FOR UPDATE;")
ADD_AMOUNT = ("UPDATE wallets "
              "SET money = money + %s "
              "WHERE wallets_id = %s "
              "RETURNING money;")
SUBTRACT_AMOUNT = ("UPDATE wallets "
                   "SET money = money - %s "
                   "WHERE wallets_id = %s "
                   "RETURNING money;")


@app.route("/api/v1/wallets/<wallet_id>", methods=["GET"])
def show_money(wallet_id):
    try:
        if not wallet_id.isdigit():
            return {"error": "Invalid wallet ID"}, 400

        connection = get_db_connection()
        with connection:
            with connection.cursor() as cursor:
                cursor.execute(SHOW_MONEY, (int(wallet_id),))
                result = cursor.fetchone()

                if result is None:
                    return {"error": "Wallet not found"}, 404

                money = result[0]
        return {"id": wallet_id, "money": money}, 200

    except Exception as e:
        logger.error(f"Error in show_money: {e}")
        return {"error": "Internal server error"}, 500


@app.route("/api/v1/wallets/<wallet_id>/operation", methods=["POST"])
def money_operations(wallet_id):
    try:
        if not wallet_id.isdigit():
            return {"error": "Invalid wallet ID"}, 400

        data = request.get_json()
        if not data:
            return {"error": "No JSON data provided"}, 400

        operation_type = data.get("operation_type")
        amount = data.get("amount")

        if not operation_type or not amount:
            return {"error": "Missing operation_type or amount"}, 400

        if not isinstance(amount, (int, float)) or amount <= 0:
            return {"error": "Amount must be a positive number"}, 400

        connection = get_db_connection()
        with connection:
            with connection.cursor() as cursor:
                if operation_type == "DEPOSIT":
                    cursor.execute(ADD_AMOUNT, (amount, int(wallet_id)))
                    money = cursor.fetchone()[0]
                elif operation_type == "WITHDRAW":
                    money = cursor.fetchone()[0]
                    if money < amount:
                        return {"error": "Insufficient funds"}, 400
                    cursor.execute(SUBTRACT_AMOUNT, (amount, int(wallet_id)))
                    money = cursor.fetchone()[0]
                else:
                    return {"error": "Invalid operation type"}, 400

        return {"id": wallet_id, "new sum": money}, 201

    except Exception as e:
        logger.error(f"Error in money_operations: {e}")
        return {"error": "Internal server error"}, 500
    except psycopg2.errors.DeadlockDetected:
        return {"error": "Transaction conflict, please try again"}, 409

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)