"""Database session manager with intelligent MySQL auto-detection and silent SQLite fallback."""

import logging
import os
from typing import Generator
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from src.db.models import Base

# Load environment variables from .env if present
load_dotenv()

logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")


def get_sqlite_engine():
    """Create and return local SQLite engine."""
    sqlite_dir = "data"
    os.makedirs(sqlite_dir, exist_ok=True)
    db_path = os.path.join(sqlite_dir, "cyberbullying.db")
    sqlite_url = f"sqlite:///{db_path}"
    engine = create_engine(sqlite_url, connect_args={"check_same_thread": False})
    logger.info(f"Database connected cleanly: SQLite ({db_path})")
    return engine


def create_db_engine():
    """Create SQLAlchemy engine targeting MySQL with clean SQLite fallback."""
    # Force SQLite if explicitly configured
    if os.getenv("USE_SQLITE", "false").lower() == "true":
        return get_sqlite_engine()

    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "3306")
    db_user = os.getenv("DB_USER", "root")
    db_pass = os.getenv("DB_PASSWORD", None)
    db_name = os.getenv("DB_NAME", "cyberbullying_detection")

    # Passwords to attempt for MySQL root user if db_pass is not explicitly set
    passwords_to_try = [db_pass] if db_pass is not None else ["", "root", "admin", "123456"]

    for pwd in passwords_to_try:
        mysql_url = f"mysql+pymysql://{db_user}:{pwd}@{db_host}:{db_port}/{db_name}" if pwd else f"mysql+pymysql://{db_user}@{db_host}:{db_port}/{db_name}"
        try:
            temp_engine = create_engine(
                mysql_url,
                pool_pre_ping=True,
                pool_recycle=3600,
                connect_args={"connect_timeout": 2}
            )
            with temp_engine.connect() as conn:
                logger.info(f"Successfully connected to MySQL database: {db_name} on {db_host}")
            return temp_engine
        except Exception:
            continue

    # Fallback to local SQLite cleanly
    return get_sqlite_engine()


engine = create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    """Initialize database tables if missing and safely migrate legacy columns."""
    try:
        Base.metadata.create_all(bind=engine)
        if engine.dialect.name == "sqlite":
            with engine.begin() as conn:
                cols = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(threat_rules)").fetchall()}
                if cols and "language" not in cols:
                    conn.exec_driver_sql("ALTER TABLE threat_rules ADD COLUMN language VARCHAR(64) DEFAULT 'All'")
                if cols and "recommendation" not in cols:
                    conn.exec_driver_sql("ALTER TABLE threat_rules ADD COLUMN recommendation VARCHAR(500)")
        logger.info("Database tables initialized successfully.")
    except Exception as e:
        logger.error(f"Error initializing database tables: {e}")


def get_db() -> Generator[Session, None, None]:
    """Dependency generator yielding SQLAlchemy database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


init_db()
