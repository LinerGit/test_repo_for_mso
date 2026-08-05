import os

from dotenv import load_dotenv
from minio import Minio
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

# Database settings.
# Inside docker-compose the host is "postgres" because that is the service name.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@postgres:5432/backspace_mso_mgu",
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# MinIO settings.
# MINIO_ENDPOINT is used by FastAPI inside Docker.
# PUBLIC_MINIO_URL is returned to browser/API clients.
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "minio:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "admin1")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "1234512345")
PUBLIC_MINIO_URL = os.getenv("PUBLIC_MINIO_URL", "http://localhost:9000")
BUCKET_NAME = os.getenv("BUCKET_NAME", "press-gallery")

minio_client = Minio(
    endpoint=MINIO_ENDPOINT,
    access_key=MINIO_ACCESS_KEY,
    secret_key=MINIO_SECRET_KEY,
    secure=False,
)
