import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import warnings
warnings.filterwarnings('ignore')

class Dashboard:
    def __init__(self, df):
        self.df = df
        self.numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        self.categorical_cols = df.select_dtypes(include=['object']).columns.tolist()
        self.date_cols = df.select_dtypes(include=['datetime64']).columns.tolist()
    
    def display_kpis(self):
        """Exibe KPIs principais"""
        st.subheader("📊 KPIs Principais")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                label="Total de Registros",
                value=f"{len(self.df):,}",
                help="Número total de linhas no dataset"
            )
        
        with col2:
            st.metric(
                label="Total de Colunas",
                value=len(self.df.columns),
                help="Número total de colunas no dataset"
            )
        
        with col3:
            missing_values = self.df.isnull().sum().sum()
            missing_percent = (missing_values / (len(self.df) * len(self.df.columns))) * 100
            st.metric(
                label="Valores Ausentes",
                value=f"{missing_values:,}",
                delta=f"{missing_percent:.1f}%",
                help="Total de valores ausentes no dataset"
            )
        
        with col4:
            duplicate_rows = self.df.duplicated().sum()
            st.metric(
                label="Linhas Duplicadas",
                value=f"{duplicate_rows:,}",
                help="Número de linhas duplicadas"
            )
    
    def display_data_preview(self):
        """Exibe pré-visualização dos dados"""
        st.subheader("👁️ Pré-visualização dos Dados")
        
        tab1, tab2, tab3 = st.tabs(["Primeiras Linhas", "Últimas Linhas", "Amostra Aleatória"])
        
        with tab1:
            st.dataframe(self.df.head(10), use_container_width=True)
        
        with tab2:
            st.dataframe(self.df.tail(10), use_container_width=True)
        
        with tab3:
            st.dataframe(self.df.sample(10), use_container_width=True)
    
    def display_data_types(self):
        """Exibe tipos de dados das colunas"""
        st.subheader("🔤 Tipos de Dados")
        
        dtype_info = pd.DataFrame({
            'Coluna': self.df.columns,
            'Tipo': self.df.dtypes.values,
            'Não Nulos': self.df.notnull().sum().values,
            'Nulos': self.df.isnull().sum().values,
            '% Nulos': (self.df.isnull().sum().values / len(self.df) * 100).round(2)
        })
        
        st.dataframe(dtype_info, use_container_width=True)
    
    def display_correlation_matrix(self):
        """Exibe matriz de correlação"""
        if len(self.numeric_cols) < 2:
            st.info("São necessárias pelo menos 2 colunas numéricas para calcular correlação.")
            return
        
        st.subheader("📈 Matriz de Correlação")
        
        # Calcula matriz de correlação
        corr_matrix = self.df[self.numeric_cols].corr()
        
        # Cria heatmap
        fig = px.imshow(
            corr_matrix,
            text_auto=True,
            aspect="auto",
            color_continuous_scale='RdBu',
            title="Matriz de Correlação"
        )
        
        fig.update_layout(height=600)
        st.plotly_chart(fig, use_container_width=True)
    
    
        """Exibe distribuições das variáveis"""
        st.subheader("📊 Distribuições")
        
        if self.numeric_cols:
            col = st.selectbox("Selecione uma coluna numérica:", self.numeric_cols)
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Histograma
                fig1 = px.histogram(
                    self.df, 
                    x=col,
                    nbins=50,
                    title=f"Distribuição de {col}",
                    marginal="box"
                )
                st.plotly_chart(fig1, use_container_width=True)
            
            with col2:
                # Box plot
                fig2 = px.box(self.df, y=col, title=f"Box Plot de {col}")
                st.plotly_chart(fig2, use_container_width=True)
            
            # Teste de normalidade
            data = self.df[col].dropna()
            if len(data) > 3:
                stat, p_value = stats.shapiro(data) if len(data) < 5000 else stats.normaltest(data)
                
                col3, col4 = st.columns(2)
                with col3:
                    st.metric("Estatística do Teste", f"{stat:.4f}")
                with col4:
                    st.metric("Valor-p", f"{p_value:.4f}")
                    st.caption(f"Distribuição é {'normal' if p_value > 0.05 else 'não normal'}")
        
        else:
            st.info("Nenhuma coluna numérica encontrada para análise de distribuição.")
    
    def display_time_series(self):
        """Exibe análise de série temporal se houver colunas de data"""
        if self.date_cols:
            st.subheader("⏰ Análise de Série Temporal")
            
            date_col = st.selectbox("Selecione a coluna de data:", self.date_cols)
            value_col = st.selectbox("Selecione a coluna de valores:", self.numeric_cols)
            
            # Agrupa por data
            df_time = self.df.copy()
            df_time[date_col] = pd.to_datetime(df_time[date_col])
            df_time = df_time.set_index(date_col).sort_index()
            
            # Resample para diferentes frequências
            freq = st.selectbox("Frequência:", ['D', 'W', 'M', 'Q', 'Y'])
            
            df_resampled = df_time[value_col].resample(freq).mean()
            
            fig = px.line(
                df_resampled,
                title=f"Série Temporal - {value_col}",
                labels={'value': value_col, 'index': 'Data'}
            )
            
            fig.update_layout(height=500)
            st.plotly_chart(fig, use_container_width=True)
    
    def display_categorical_analysis(self):
        """Exibe análise de variáveis categóricas"""
        if self.categorical_cols:
            st.subheader("📊 Análise de Variáveis Categóricas")
            
            col = st.selectbox("Selecione uma coluna categórica:", self.categorical_cols)
            
            # Contagem de valores
            value_counts = self.df[col].value_counts().head(20)
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Gráfico de barras
                fig1 = px.bar(
                    x=value_counts.index,
                    y=value_counts.values,
                    title=f"Top 20 Valores - {col}",
                    labels={'x': col, 'y': 'Contagem'}
                )
                fig1.update_layout(height=400)
                st.plotly_chart(fig1, use_container_width=True)
            
            with col2:
                # Gráfico de pizza
                fig2 = px.pie(
                    names=value_counts.index,
                    values=value_counts.values,
                    title=f"Distribuição - {col}"
                )
                fig2.update_layout(height=400)
                st.plotly_chart(fig2, use_container_width=True)
            
            # Tabela com estatísticas
            st.dataframe(value_counts.reset_index().rename(
                columns={'index': 'Valor', col: 'Contagem'}
            ), use_container_width=True)
    
    def display_scatter_plot(self):
        """Exibe gráfico de dispersão"""
        if len(self.numeric_cols) >= 2:
            st.subheader("🎯 Gráfico de Dispersão")
            
            col1, col2 = st.columns(2)
            
            with col1:
                x_col = st.selectbox("Eixo X:", self.numeric_cols, key='scatter_x')
            with col2:
                y_col = st.selectbox("Eixo Y:", self.numeric_cols, key='scatter_y')
            
            color_col = st.selectbox("Coluna para cor (opcional):", 
                                    [None] + self.categorical_cols)
            
            size_col = st.selectbox("Coluna para tamanho (opcional - numérica):",
                                   [None] + self.numeric_cols)
            
            fig = px.scatter(
                self.df,
                x=x_col,
                y=y_col,
                color=color_col,
                size=size_col,
                title=f"{y_col} vs {x_col}",
                hover_data=list(self.df.columns)[:5],
                trendline='ols' if st.checkbox("Mostrar linha de tendência") else None
            )
            
            fig.update_layout(height=600)
            st.plotly_chart(fig, use_container_width=True)
    
    def display_outlier_detection(self):
        """Detecta e exibe outliers"""
        if self.numeric_cols:
            st.subheader("⚠️ Detecção de Outliers")
            
            col = st.selectbox("Selecione uma coluna para análise de outliers:", 
                              self.numeric_cols, key='outlier_col')
            
            method = st.radio("Método de detecção:", ['IQR', 'Z-Score'], horizontal=True)
            
            data = self.df[col].dropna()
            
            if method == 'IQR':
                Q1 = data.quantile(0.25)
                Q3 = data.quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR
                outliers = self.df[(self.df[col] < lower_bound) | (self.df[col] > upper_bound)]
            else:
                z_scores = np.abs(stats.zscore(data))
                outliers = self.df[z_scores > 3]
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Total de Outliers", len(outliers))
            with col2:
                st.metric("% de Outliers", f"{(len(outliers)/len(data)*100):.2f}%")
            with col3:
                if not outliers.empty:
                    st.metric("Valor Máximo (Outlier)", f"{outliers[col].max():.2f}")
            
            if not outliers.empty:
                st.dataframe(outliers, use_container_width=True)
    
    def generate_report(self):
        """Gera relatório completo da análise"""
        report = {
            "dataset_info": {
                "shape": self.df.shape,
                "columns": list(self.df.columns),
                "dtypes": {col: str(dtype) for col, dtype in self.df.dtypes.items()}
            },
            "missing_values": self.df.isnull().sum().to_dict(),
            "basic_statistics": self.df.describe().to_dict() if not self.df.describe().empty else {}
        }
        
        return report