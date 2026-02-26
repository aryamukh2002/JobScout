from sqlalchemy import create_engine, Column, String, Float, DateTime, Boolean, Text
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
import os

Base = declarative_base()


class Job(Base):
    __tablename__ = "jobs"

    id            = Column(String, primary_key=True)   # hash of company+title+url
    company       = Column(String, nullable=False)
    title         = Column(String, nullable=False)
    url           = Column(String, nullable=False)
    description   = Column(Text)
    brief         = Column(Text)                        # LLM-generated summary
    relevance     = Column(Float, default=0.0)          # cosine similarity to resume
    first_seen    = Column(DateTime, default=datetime.utcnow)
    last_seen     = Column(DateTime, default=datetime.utcnow)
    sent_in_digest= Column(Boolean, default=False)
    is_active     = Column(Boolean, default=True)


def get_session(db_path: str = "data/jobs.db"):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    engine = create_engine(f"sqlite:///{db_path}", echo=False)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    return Session()
