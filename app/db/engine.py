from sqlalchemy import create_engine
from sqlmodel import Session, SQLModel
from app.core.config import settings

# Create an Engine
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},  # Required for SQLite multi-thread usage
)

# Yield Dependency
def get_session():
    with Session(engine) as session:
        yield session  # Session is closed automatically after the request, even on errors

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)