import streamlit as st
import hashlib
import jwt
from datetime import datetime, timedelta
from database import db, User
from config import config

class AuthSystem:
    def __init__(self):
        self.secret_key = config.SECRET_KEY
        self.session_duration = config.SESSION_DURATION
    
    def hash_password(self, password):
        """Cria hash da senha"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def verify_password(self, password, hashed):
        """Verifica se a senha corresponde ao hash"""
        return self.hash_password(password) == hashed
    
    def create_token(self, username, user_id):
        """Cria token JWT"""
        payload = {
            'username': username,
            'user_id': user_id,
            'exp': datetime.utcnow() + timedelta(seconds=self.session_duration)
        }
        return jwt.encode(payload, self.secret_key, algorithm='HS256')
    
    def verify_token(self, token):
        """Verifica e decodifica token JWT"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    def login(self, username, password):
        """Realiza login do usuário"""
        session = db.get_session()
        try:
            user = session.query(User).filter_by(username=username).first()
            if user and self.verify_password(password, user.password_hash):
                # Atualiza último login
                user.last_login = datetime.utcnow()
                session.commit()
                
                # Cria token
                token = self.create_token(username, user.id)
                return token, user
            return None, None
        finally:
            session.close()
    
    def register(self, username, password, email=None, full_name=None):
        """Registra novo usuário"""
        session = db.get_session()
        try:
            # Verifica se usuário já existe
            existing_user = session.query(User).filter_by(username=username).first()
            if existing_user:
                return None, "Usuário já existe"
            
            # Cria novo usuário
            password_hash = self.hash_password(password)
            user = db.create_user(username, password_hash, email, full_name)
            
            # Cria token
            token = self.create_token(username, user.id)
            return token, user
        except Exception as e:
            return None, str(e)
    
    def logout(self):
        """Realiza logout"""
        st.session_state.clear()

# Instância global do sistema de autenticação
auth = AuthSystem()

def require_login():
    """Decorador para proteger páginas que requerem login"""
    if 'token' not in st.session_state or not auth.verify_token(st.session_state.token):
        st.error("Por favor, faça login para acessar esta página.")
        st.stop()