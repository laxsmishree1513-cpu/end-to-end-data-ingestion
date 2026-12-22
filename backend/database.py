from sqlalchemy.orm import sessionmaker
from database import metadata_engine
from .models import Base

SessionLocal = sessionmaker(bind=metadata_engine, expire_on_commit=False)

def init_db() -> None:
    Base.metadata.create_all(metadata_engine)
