import pandas as pd
import numpy as np
from datetime import datetime
import io
import json
from database import db, UploadedFile
import streamlit as st

class FileProcessor:
    def __init__(self):
        self.supported_formats = ['.csv', '.xlsx', '.xls', '.json']
    
    def validate_file(self, file):
        """Valida se o arquivo é suportado"""
        filename = file.name.lower()
        return any(filename.endswith(ext) for ext in self.supported_formats)
    
    def read_file(self, file):
        """Lê o arquivo baseado na extensão"""
        filename = file.name.lower()
        
        try:
            if filename.endswith('.csv'):
                df = pd.read_csv(file)
            elif filename.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(file)
            elif filename.endswith('.json'):
                df = pd.read_json(file)
            else:
                raise ValueError("Formato de arquivo não suportado")
            
            return df
        except Exception as e:
            st.error(f"Erro ao ler arquivo: {str(e)}")
            return None
    
    def save_to_database(self, df, filename, user_id, description=None):
        """Salva informações do arquivo no banco de dados"""
        session = db.get_session()
        try:
            uploaded_file = UploadedFile(
                filename=filename,
                original_filename=filename,
                file_size=len(df.to_csv().encode()),
                file_type=filename.split('.')[-1],
                user_id=user_id,
                columns=json.dumps(list(df.columns)),
                row_count=len(df),
                description=description,
                is_processed=True
            )
            session.add(uploaded_file)
            session.commit()
            session.refresh(uploaded_file)
            return uploaded_file
        except Exception as e:
            session.rollback()
            st.error(f"Erro ao salvar arquivo: {str(e)}")
            return None
        finally:
            session.close()
    
    def get_basic_statistics(self, df):
        """Calcula estatísticas básicas do dataframe"""
        stats = {}
        
        # Estatísticas por coluna
        for col in df.columns:
            col_stats = {}
            col_data = df[col]
            
            # Tipo de dados
            col_stats['dtype'] = str(col_data.dtype)
            
            # Contagem de valores não nulos
            col_stats['non_null_count'] = int(col_data.count())
            col_stats['null_count'] = int(col_data.isnull().sum())
            
            # Para colunas numéricas
            if np.issubdtype(col_data.dtype, np.number):
                col_stats['mean'] = float(col_data.mean())
                col_stats['std'] = float(col_data.std())
                col_stats['min'] = float(col_data.min())
                col_stats['max'] = float(col_data.max())
                col_stats['median'] = float(col_data.median())
                col_stats['q25'] = float(col_data.quantile(0.25))
                col_stats['q75'] = float(col_data.quantile(0.75))
            
            # Para colunas categóricas
            elif col_data.dtype == 'object':
                col_stats['unique_count'] = int(col_data.nunique())
                col_stats['most_frequent'] = str(col_data.mode().iloc[0]) if not col_data.mode().empty else None
                col_stats['most_frequent_count'] = int(col_data.value_counts().iloc[0]) if not col_data.value_counts().empty else 0
            
            stats[col] = col_stats
        
        return stats
    
    def detect_anomalies(self, df, column, method='iqr', threshold=1.5):
        """Detecta anomalias em uma coluna numérica"""
        if column not in df.columns:
            return []
        
        data = df[column].dropna()
        
        if method == 'iqr':
            Q1 = data.quantile(0.25)
            Q3 = data.quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - threshold * IQR
            upper_bound = Q3 + threshold * IQR
            anomalies = df[(df[column] < lower_bound) | (df[column] > upper_bound)]
        elif method == 'zscore':
            mean = data.mean()
            std = data.std()
            z_scores = np.abs((data - mean) / std)
            anomalies = df[z_scores > threshold]
        
        return anomalies
    
    def prepare_for_analysis(self, df):
        """Prepara o dataframe para análise"""
        # Remove duplicatas
        df_clean = df.drop_duplicates()
        
        # Converte colunas de data
        for col in df_clean.columns:
            if df_clean[col].dtype == 'object':
                try:
                    df_clean[col] = pd.to_datetime(df_clean[col])
                except:
                    pass
        
        return df_clean

# Instância global do processador
processor = FileProcessor()