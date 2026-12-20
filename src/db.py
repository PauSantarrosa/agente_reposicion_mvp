from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from src.config import settings
import datetime

engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Equivalencia(Base):
    __tablename__ = "equivalencias_proveedores"
    id = Column(Integer, primary_key=True, index=True)
    producto_bd = Column(String, index=True)
    proveedor = Column(String)
    codigo_proveedor = Column(String)

class Draft(Base):
    __tablename__ = "drafts"
    id = Column(Integer, primary_key=True, index=True)
    estado = Column(String)
    datos_json = Column(Text)

class Traza(Base):
    __tablename__ = "trazas"
    id = Column(Integer, primary_key=True, index=True)
    thread_id = Column(String, index=True)
    evento = Column(String)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    metadata = Column(Text)

Base.metadata.create_all(bind=engine)
