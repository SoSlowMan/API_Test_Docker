import os
import psycopg2
from dotenv import load_dotenv
import logging
import time
import sys

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def get_db_connection():
    try:
        conn = psycopg2.connect(
            database=os.environ.get("DB", "ITK"),
            user=os.environ.get("USER", "postgres"),
            password=os.environ.get("PASSWORD", "1"),
            host=os.environ.get("HOST", "database"),
            port=os.environ.get("PORT", "5432"),
            connect_timeout=5
        )
        return conn
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        raise


def wait_for_database():
    max_retries = 30
    retry_delay = 2

    for attempt in range(max_retries):
        try:
            logger.info(f"Attempting to connect to database (attempt {attempt + 1}/{max_retries})...")
            conn = get_db_connection()
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1")
            conn.close()
            logger.info("Database is ready!")
            return True
        except Exception as e:
            logger.warning(f"Database not ready yet: {e}")
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
                return None
            else:
                logger.error("All connection attempts failed")
                return False
    return None


def check_tables():
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
            """)
            tables = [row[0] for row in cursor.fetchall()]
            logger.info(f"Available tables: {tables}")

            # Проверяем основную таблицу wallets
            if 'wallets' in tables:
                cursor.execute("SELECT COUNT(*) FROM wallets")
                count = cursor.fetchone()[0]
                logger.info(f"Wallets table has {count} records")
            else:
                logger.warning("Wallets table not found")

        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error checking tables: {e}")
        return False


if __name__ == "__main__":
    logger.info("Database initialization...")

    if wait_for_database():
        if check_tables():
            logger.info("Database initialization completed!")
            sys.exit(0)
        else:
            logger.error("Database tables check failed")
            sys.exit(1)
    else:
        logger.error("Could not connect to database")
        sys.exit(1)