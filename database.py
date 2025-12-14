from sqlalchemy import create_engine, Column, Integer, String, DateTime, Float, Text, JSON, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from config import config

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    email = Column(String(100), unique=True)
    full_name = Column(String(100))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)

class UploadedFile(Base):
    __tablename__ = 'uploaded_files'
    
    id = Column(Integer, primary_key=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255))
    file_size = Column(Integer)
    file_type = Column(String(50))
    user_id = Column(Integer, nullable=False)
    upload_date = Column(DateTime, default=datetime.utcnow)
    columns = Column(JSON)  # Armazena as colunas do arquivo
    row_count = Column(Integer)
    description = Column(Text)
    is_processed = Column(Boolean, default=False)

class DataAnalysis(Base):
    __tablename__ = 'data_analysis'
    
    id = Column(Integer, primary_key=True)
    file_id = Column(Integer, nullable=False)
    analysis_type = Column(String(50))
    parameters = Column(JSON)
    results = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    created_by = Column(Integer)

class Database:
    def __init__(self):
        self.engine = create_engine(config.DATABASE_URL)
        self.SessionLocal = sessionmaker(bind=self.engine)
        
    def init_db(self):
        """Cria todas as tabelas no banco de dados"""
        Base.metadata.create_all(bind=self.engine)
        
    def get_session(self):
        """Retorna uma nova sessão do banco de dados"""
        return self.SessionLocal()
    
    def create_user(self, username, password_hash, email=None, full_name=None):
        """Cria um novo usuário"""
        session = self.get_session()
        try:
            user = User(
                username=username,
                password_hash=password_hash,
                email=email,
                full_name=full_name
            )
            session.add(user)
            session.commit()
            session.refresh(user)
            return user
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

# Instância global do banco de dados
db = Database()