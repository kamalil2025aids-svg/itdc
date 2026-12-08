import os
import shutil
import pymysql
from dotenv import load_dotenv

BASEDIR = os.path.abspath(os.path.dirname(__file__))

# Load environment variables from .env.local (written by `neon deploy` / `neon env pull`) and .env
load_dotenv(os.path.join(BASEDIR, '.env.local'))
load_dotenv(os.path.join(BASEDIR, '.env'))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'itdc-secret-key-quotation-gen-2026')
    BASEDIR = BASEDIR

    # MySQL configurations
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_PORT = int(os.environ.get('MYSQL_PORT', 3306))
    MYSQL_DB = os.environ.get('MYSQL_DB', 'itdc_quotations')

    _db_type = 'sqlite'
    _mysql_connected = False
    SQLALCHEMY_ENGINE_OPTIONS = {}

    # 1. Explicit DATABASE_URL (Neon Lakebase Postgres via .env.local or Render/cloud env vars)
    _database_url = os.environ.get('DATABASE_URL', '').strip()
    if _database_url:
        if _database_url.startswith('postgres://'):
            _database_url = _database_url.replace('postgres://', 'postgresql://', 1)
        SQLALCHEMY_DATABASE_URI = _database_url
        _db_type = 'mysql' if 'mysql' in _database_url else 'postgres'
        # Handle Neon scale-to-zero / idle connection drops cleanly in SQLAlchemy pool
        SQLALCHEMY_ENGINE_OPTIONS = {
            'pool_pre_ping': True,
            'pool_recycle': 300,
        }
    else:
        # 2. Try MySQL when not on Vercel serverless; otherwise fall back cleanly to SQLite
        _mysql_uri = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
        try:
            if os.environ.get('VERCEL'):
                raise RuntimeError("Serverless environment uses DATABASE_URL or /tmp SQLite fallback.")
            conn = pymysql.connect(
                host=MYSQL_HOST,
                user=MYSQL_USER,
                password=MYSQL_PASSWORD,
                port=MYSQL_PORT,
                connect_timeout=2
            )
            with conn.cursor() as cursor:
                cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DB}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
            conn.close()
            _mysql_connected = True
            _db_type = 'mysql'
            SQLALCHEMY_DATABASE_URI = _mysql_uri
            print(f"[DB] Successfully connected to MySQL server and verified database '{MYSQL_DB}'.")
        except Exception as e:
            print(f"[DB Notice] MySQL connection could not be established ({e}). Falling back to SQLite database.")
            local_db = os.path.join(BASEDIR, 'itdc_quotations.db')
            if os.environ.get('VERCEL'):
                tmp_db = '/tmp/itdc_quotations.db'
                if os.path.exists(local_db) and not os.path.exists(tmp_db):
                    shutil.copy2(local_db, tmp_db)
                db_path = tmp_db
            else:
                db_path = local_db
            SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_path}"
            _db_type = 'sqlite'
            _mysql_connected = False

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    DB_TYPE = _db_type
    MYSQL_CONNECTED = _mysql_connected
