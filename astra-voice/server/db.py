"""SQLite storage: customers, calls and call turns. Seeds demo customers on first start."""

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, relationship, sessionmaker

DB_PATH = os.getenv("DATABASE_PATH", str(Path(__file__).resolve().parent.parent / "data" / "astra.db"))
Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _id() -> str:
    return uuid.uuid4().hex[:12]


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"
    id = Column(String, primary_key=True, default=_id)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    language = Column(String, nullable=False, default="en")
    date_of_birth = Column(String, nullable=False)  # YYYY-MM-DD
    pan_last4 = Column(String, nullable=False)
    address = Column(String, nullable=False)
    purpose = Column(String, nullable=False, default="KYC confirmation")
    status = Column(String, nullable=False, default="Pending")
    created_at = Column(DateTime(timezone=True), default=_now)
    calls = relationship("Call", back_populates="customer", order_by="Call.started_at.desc()",
                         cascade="all, delete-orphan")

    def as_engine_dict(self) -> dict:
        return {"name": self.name, "language": self.language, "date_of_birth": self.date_of_birth,
                "pan_last4": self.pan_last4, "address": self.address}


class Call(Base):
    __tablename__ = "calls"
    id = Column(String, primary_key=True, default=_id)
    customer_id = Column(String, ForeignKey("customers.id"), nullable=False)
    started_at = Column(DateTime(timezone=True), default=_now)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String, nullable=False, default="In progress")
    provider = Column(String, nullable=False, default="demo")
    state_json = Column(Text, nullable=False, default="{}")
    customer = relationship("Customer", back_populates="calls")
    turns = relationship("Turn", back_populates="call", order_by="Turn.seq", cascade="all, delete-orphan")

    @property
    def state(self) -> dict:
        return json.loads(self.state_json or "{}")

    @state.setter
    def state(self, value: dict) -> None:
        self.state_json = json.dumps(value, ensure_ascii=False)


class Turn(Base):
    __tablename__ = "turns"
    id = Column(Integer, primary_key=True, autoincrement=True)
    call_id = Column(String, ForeignKey("calls.id"), nullable=False)
    seq = Column(Integer, nullable=False)
    speaker = Column(String, nullable=False)  # agent | customer
    text = Column(Text, nullable=False)       # original language
    text_en = Column(Text, nullable=True)     # English (agent lines) / interpretation (customer)
    lang = Column(String, nullable=False)
    step = Column(String, nullable=True)
    confidence = Column(String, nullable=True)
    at = Column(DateTime(timezone=True), default=_now)
    call = relationship("Call", back_populates="turns")


SEED = [
    ("Ramesh Kumar", "+91 98450 11223", "kn", "1978-06-12", "4821", "14 Station Road, Hubli, Karnataka"),
    ("Lakshmi Devi", "+91 94480 33445", "kn", "1985-01-23", "7310", "2nd Cross, Gandhi Nagar, Dharwad, Karnataka"),
    ("Manjunath Gowda", "+91 99860 55667", "kn", "1969-11-05", "2264", "Near Bus Stand, Mandya, Karnataka"),
    ("Sunita Yadav", "+91 98390 77889", "hi", "1982-08-15", "5502", "House 45, Aliganj, Lucknow, Uttar Pradesh"),
    ("Rajesh Verma", "+91 97110 99001", "hi", "1975-03-30", "6198", "Ward 7, Kankarbagh, Patna, Bihar"),
    ("Priya Nair", "+91 98860 12121", "en", "1992-12-02", "3047", "Flat 3B, Indiranagar, Bengaluru, Karnataka"),
    ("Arjun Mehta", "+91 98200 34343", "en", "1988-04-18", "9155", "12 Linking Road, Bandra, Mumbai, Maharashtra"),
]


def init_db() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.query(Customer).count() == 0:
            seed(db)


def seed(db: Session) -> None:
    for name, phone, lang, dob, pan, addr in SEED:
        db.add(Customer(name=name, phone=phone, language=lang, date_of_birth=dob, pan_last4=pan, address=addr))
    db.commit()


def reset(db: Session) -> None:
    db.query(Turn).delete()
    db.query(Call).delete()
    db.query(Customer).delete()
    db.commit()
    seed(db)
