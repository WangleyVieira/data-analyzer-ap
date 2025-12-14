import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Banco de dados
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "data_analyzer")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "admin")
    
    # Configurações da aplicação
    SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
    SESSION_DURATION = int(os.getenv("SESSION_DURATION", 3600))
    
    @property
    def DATABASE_URL(self):
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

config = Config()