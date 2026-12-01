from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase 

DATABASE_URL = "sqlite:///./vehicles.db"

engine = create_engine (
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally: 
        db.close()

class Base(DeclarativeBase):
    pass

def create_tables(): 
    Base.metadata.create_all(bind=engine)
