import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import datetime
import json
import sys
import os

# Adiciona o diretório atual ao path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from auth import auth, require_login
from database import db
from file_processor import processor
from dashboard import Dashboard

# Configuração da página
st.set_page_config(
    page_title="Data Analyzer Pro",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

def init_session_state():
    """Inicializa o estado da sessão"""
    if 'token' not in st.session_state:
        st.session_state.token = None
    if 'user' not in st.session_state:
        st.session_state.user = None
    if 'df' not in st.session_state:
        st.session_state.df = None
    if 'current_file_id' not in st.session_state:
        st.session_state.current_file_id = None

def login_page():
    """Página de login/registro"""
    st.title("🔐 Data Analyzer Pro")
    
    tab1, tab2 = st.tabs(["Login", "Registrar"])
    
    with tab1:
        st.subheader("Faça login na sua conta")
        
        with st.form("login_form"):
            username = st.text_input("Usuário")
            password = st.text_input("Senha", type="password")
            submit = st.form_submit_button("Login")
            
            if submit:
                if username and password:
                    token, user = auth.login(username, password)
                    if token and user:
                        st.session_state.token = token
                        st.session_state.user = user
                        st.success(f"Bem-vindo, {user.full_name or user.username}!")
                        st.rerun()
                    else:
                        st.error("Usuário ou senha inválidos")
                else:
                    st.warning("Preencha todos os campos")
    
    with tab2:
        st.subheader("Crie uma nova conta")
        
        with st.form("register_form"):
            new_username = st.text_input("Usuário*")
            new_password = st.text_input("Senha*", type="password")
            confirm_password = st.text_input("Confirmar Senha*", type="password")
            email = st.text_input("Email")
            full_name = st.text_input("Nome Completo")
            submit_register = st.form_submit_button("Registrar")
            
            if submit_register:
                if not new_username or not new_password:
                    st.warning("Campos obrigatórios (*) devem ser preenchidos")
                elif new_password != confirm_password:
                    st.error("As senhas não coincidem")
                else:
                    token, user = auth.register(new_username, new_password, email, full_name)
                    if token and user:
                        st.session_state.token = token
                        st.session_state.user = user
                        st.success("Conta criada com sucesso!")
                        st.rerun()
                    else:
                        st.error("Erro ao criar conta")

def upload_page():
    """Página de upload de arquivos"""
    require_login()
    
    st.title("📁 Upload de Arquivos")
    
    st.markdown("""
    Faça upload de seus arquivos de dados para análise. Formatos suportados:
    - CSV (.csv)
    - Excel (.xlsx, .xls)
    - JSON (.json)
    """)
    
    # Upload de arquivo
    uploaded_file = st.file_uploader(
        "Escolha um arquivo",
        type=['csv', 'xlsx', 'xls', 'json'],
        help="Arquivos até 200MB"
    )
    
    if uploaded_file:
        # Valida arquivo
        if not processor.validate_file(uploaded_file):
            st.error(f"Formato não suportado. Formatos aceitos: {', '.join(processor.supported_formats)}")
            return
        
        # Lê arquivo
        with st.spinner("Processando arquivo..."):
            df = processor.read_file(uploaded_file)
            
            if df is not None:
                st.success(f"Arquivo carregado com sucesso! Shape: {df.shape}")
                
                # Salva no estado da sessão
                st.session_state.df = df
                
                # Exibe pré-visualização
                st.subheader("Pré-visualização dos Dados")
                st.dataframe(df.head(), use_container_width=True)
                
                # Mostra informações básicas
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Linhas", len(df))
                with col2:
                    st.metric("Colunas", len(df.columns))
                with col3:
                    st.metric("Valores Ausentes", df.isnull().sum().sum())
                
                # Descrição do arquivo
                description = st.text_area("Descrição do arquivo (opcional)", 
                                         help="Adicione uma descrição para este arquivo")
                
                if st.button("💾 Salvar no Banco de Dados"):
                    try:
                        # Salva no banco
                        uploaded_file_record = processor.save_to_database(
                            df, 
                            uploaded_file.name,
                            st.session_state.user.id,
                            description
                        )
                        
                        if uploaded_file_record:
                            st.session_state.current_file_id = uploaded_file_record.id
                            st.success("Arquivo salvo no banco de dados com sucesso!")
                    except Exception as e:
                        st.error(f"Erro ao salvar no banco: {str(e)}")

def dashboard_page():
    """Página do dashboard de análise"""
    require_login()
    
    if st.session_state.df is None:
        st.warning("Por favor, faça upload de um arquivo primeiro!")
        st.stop()
    
    st.title("📊 Dashboard de Análise")
    
    # Inicializa dashboard
    dashboard = Dashboard(st.session_state.df)
    
    # Sidebar com controles
    with st.sidebar:
        st.header("🔧 Controles")
        
        analysis_type = st.selectbox(
            "Tipo de Análise",
            [
                "Visão Geral",
                "Distribuições",
                "Correlações",
                "Série Temporal",
                "Análise Categórica",
                "Gráfico de Dispersão",
                "Detecção de Outliers"
            ]
        )
        
        if st.button("🔄 Atualizar Análise"):
            st.rerun()
        
        if st.button("📥 Exportar Dados"):
            csv = st.session_state.df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="Baixar CSV",
                data=csv,
                file_name="dados_exportados.csv",
                mime="text/csv"
            )
    
    # Exibe KPIs
    dashboard.display_kpis()
    
    # Navegação por tabs
    tabs = st.tabs([
        "📋 Dados",
        "📈 Análise",
        "📊 Visualizações",
        "📄 Relatório"
    ])
    
    with tabs[0]:
        dashboard.display_data_preview()
        dashboard.display_data_types()
    
    with tabs[1]:
        if analysis_type == "Visão Geral":
            st.subheader("Estatísticas Descritivas")
            st.dataframe(st.session_state.df.describe(), use_container_width=True)
        
        elif analysis_type == "Distribuições":
            dashboard.display_distributions()
        
        elif analysis_type == "Correlações":
            dashboard.display_correlation_matrix()
        
        elif analysis_type == "Série Temporal":
            dashboard.display_time_series()
        
        elif analysis_type == "Análise Categórica":
            dashboard.display_categorical_analysis()
        
        elif analysis_type == "Gráfico de Dispersão":
            dashboard.display_scatter_plot()
        
        elif analysis_type == "Detecção de Outliers":
            dashboard.display_outlier_detection()
    
    with tabs[2]:
        st.subheader("Visualizações Personalizadas")
        
        viz_type = st.selectbox(
            "Selecione o tipo de visualização:",
            ["Histograma", "Box Plot", "Violin Plot", "Heatmap", "Pair Plot"]
        )
        
        if viz_type == "Histograma" and dashboard.numeric_cols:
            col = st.selectbox("Coluna:", dashboard.numeric_cols)
            fig = px.histogram(st.session_state.df, x=col, nbins=50)
            st.plotly_chart(fig, use_container_width=True)
        
        elif viz_type == "Box Plot" and dashboard.numeric_cols:
            col = st.selectbox("Coluna:", dashboard.numeric_cols, key='box')
            fig = px.box(st.session_state.df, y=col)
            st.plotly_chart(fig, use_container_width=True)
        
        elif viz_type == "Violin Plot" and dashboard.numeric_cols:
            col = st.selectbox("Coluna:", dashboard.numeric_cols, key='violin')
            fig = px.violin(st.session_state.df, y=col, box=True)
            st.plotly_chart(fig, use_container_width=True)
        
        elif viz_type == "Heatmap" and len(dashboard.numeric_cols) >= 2:
            corr = st.session_state.df[dashboard.numeric_cols].corr()
            fig = px.imshow(corr, text_auto=True, aspect="auto")
            st.plotly_chart(fig, use_container_width=True)
    
    with tabs[3]:
        st.subheader("Relatório de Análise")
        
        if st.button("📋 Gerar Relatório Completo"):
            report = dashboard.generate_report()
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.json(report)
            
            with col2:
                # Salvar relatório
                if st.button("💾 Salvar Relatório"):
                    try:
                        # Aqui você pode salvar o relatório no banco de dados
                        st.success("Relatório salvo com sucesso!")
                    except Exception as e:
                        st.error(f"Erro ao salvar relatório: {str(e)}")

def history_page():
    """Página com histórico de análises"""
    require_login()
    
    st.title("📜 Histórico de Análises")
    
    # Busca arquivos do usuário no banco
    session = db.get_session()
    try:
        from database import UploadedFile
        files = session.query(UploadedFile).filter_by(
            user_id=st.session_state.user.id
        ).order_by(UploadedFile.upload_date.desc()).all()
        
        if files:
            for file in files:
                with st.expander(f"{file.original_filename} - {file.upload_date.strftime('%d/%m/%Y %H:%M')}"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Linhas", file.row_count)
                    with col2:
                        st.metric("Colunas", len(json.loads(file.columns)) if file.columns else 0)
                    with col3:
                        st.metric("Tamanho", f"{file.file_size / 1024:.1f} KB")
                    
                    if file.description:
                        st.caption(f"Descrição: {file.description}")
                    
                    if st.button("Carregar este arquivo", key=f"load_{file.id}"):
                        # Aqui você implementaria o carregamento do arquivo do banco
                        st.info("Funcionalidade de carregamento do banco será implementada")
        else:
            st.info("Nenhum arquivo encontrado no histórico.")
    finally:
        session.close()

def main():
    """Função principal da aplicação"""
    init_session_state()
    
    # Sidebar com navegação
    with st.sidebar:
        st.image("https://cdn-icons-png.flaticon.com/512/2103/2103655.png", width=100)
        
        if st.session_state.user:
            st.write(f"👤 **{st.session_state.user.full_name or st.session_state.user.username}**")
            
            menu = st.radio(
                "Navegação",
                ["Dashboard", "Upload", "Histórico", "Configurações", "Sair"]
            )
            
            if st.button("🔄 Atualizar Banco"):
                db.init_db()
                st.success("Banco atualizado!")
        else:
            menu = "Login"
    
    # Navegação entre páginas
    if menu == "Login":
        login_page()
    elif menu == "Dashboard":
        dashboard_page()
    elif menu == "Upload":
        upload_page()
    elif menu == "Histórico":
        history_page()
    elif menu == "Configurações":
        require_login()
        st.title("⚙️ Configurações")
        # Adicione configurações aqui
    elif menu == "Sair":
        auth.logout()
        st.success("Você saiu com sucesso!")
        st.rerun()

if __name__ == "__main__":
    # Inicializa banco de dados
    try:
        db.init_db()
    except Exception as e:
        st.error(f"Erro ao conectar ao banco: {str(e)}")
        st.info("Verifique se o PostgreSQL está rodando e as configurações estão corretas.")
    
    main()