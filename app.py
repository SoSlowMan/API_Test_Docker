import os
import psycopg2
from dotenv import load_dotenv
from flask import Flask, jsonify, request
import logging
from routes import register_routes
from exceptions import WalletAPIError

logger = logging.getLogger(__name__)

load_dotenv()

app = Flask(__name__)


def get_db_connection():
    try:
        conn = psycopg2.connect(
            database=os.environ.get("DB"),
            user=os.environ.get("USER"),
            password=os.environ.get("PASSWORD"),
            host=os.environ.get("HOST"),
            port=os.environ.get("PORT")
        )
        logger.debug("Database connection established")
        return conn
    except Exception as e:
        logger.error(f"Database connection error: {e}")
        raise


@app.errorhandler(WalletAPIError)
def handle_wallet_api_error(error):
    logger.warning(f"WalletAPIError: {error.message}")
    return jsonify({"error": error.message}), error.status_code


@app.errorhandler(404)
def handle_not_found(error):
    logger.warning(f"Not found: {request.path}")
    return jsonify({"error": "Resource not found"}), 404


@app.errorhandler(500)
def handle_internal_error(error):
    logger.error(f"Internal server error: {error}")
    return jsonify({"error": "Internal server error"}), 500


@app.errorhandler(Exception)
def handle_generic_error(error):
    logger.error(f"Unhandled exception: {error}")
    return jsonify({"error": "Internal server error"}), 500


register_routes(app, get_db_connection)


@app.route("/", methods=["GET"])
def index():
    return {
        "api": "Wallet Management API",
        "version": "1.0",
        "endpoints": {
            "GET /api/v1/wallets/<id>": "Get wallet balance",
            "POST /api/v1/wallets/<id>/operation": "Perform deposit/withdraw operation"
        }
    }, 200


if __name__ == "__main__":
    required_env_vars = ["DB", "USER", "PASSWORD", "HOST", "PORT"]
    missing_vars = [var for var in required_env_vars if not os.environ.get(var)]

    if missing_vars:
        logger.error(f"Missing environment variables: {missing_vars}")
        raise ValueError(f"Required environment variables not set: {missing_vars}")

    logger.info("Starting Flask application...")
    app.run(host="0.0.0.0", port=5000, debug=True)