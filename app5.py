import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import re
import os

# Configuração da página Streamlit
st.set_page_config(
    page_title="Analisador de Conteúdo GC",
    page_icon="🧬",
    layout="wide"
)

class DNAAnalyzer:
    """
    Classe principal para análise de sequências de DNA
    Responsável por todas as operações de análise bioinformática
    """
    
    def __init__(self, db_path="dna_analysis.db"):
        """
        Inicializa o analisador de DNA e cria/conecta ao banco de dados
        
        Args:
            db_path (str): Caminho para o arquivo do banco de dados SQLite
        """
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """
        Cria a tabela no banco de dados se ela não existir
        A tabela armazena: ID, nome da amostra, sequência, conteúdo GC, comprimento e timestamp
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # SQL para criar tabela - se não existir
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS dna_sequences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sample_name TEXT NOT NULL,
                    sequence TEXT NOT NULL,
                    gc_content REAL NOT NULL,
                    sequence_length INTEGER NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            conn.close()
            
            # Debug: Verifica se o banco foi criado
            if os.path.exists(self.db_path):
                st.sidebar.success(f"✅ Banco de dados conectado: {self.db_path}")
            
        except Exception as e:
            st.error(f"Erro ao inicializar banco de dados: {e}")
    
    def validate_dna_sequence(self, sequence):
        """
        Valida se a sequência contém apenas nucleotídeos válidos (A, T, G, C)
        
        Args:
            sequence (str): Sequência de DNA a ser validada
            
        Returns:
            tuple: (bool, str) - (é_válida, mensagem_de_erro)
        """
        # Remove espaços e converte para maiúsculo
        sequence = sequence.upper().replace(" ", "").replace("\n", "").replace("\t", "")
        
        # Verifica se está vazia
        if not sequence:
            return False, "Sequência não pode estar vazia"
        
        # Verifica se contém apenas A, T, G, C
        if not re.match("^[ATGC]+$", sequence):
            invalid_chars = set(sequence) - set("ATGC")
            return False, f"Caracteres inválidos encontrados: {', '.join(invalid_chars)}"
        
        return True, "Sequência válida"
    
    def calculate_gc_content(self, sequence):
        """
        Calcula o conteúdo GC da sequência de DNA
        
        Args:
            sequence (str): Sequência de DNA
            
        Returns:
            float: Porcentagem de conteúdo GC (0-100)
        """
        # Remove espaços e converte para maiúsculo
        sequence = sequence.upper().replace(" ", "").replace("\n", "").replace("\t", "")
        
        # Conta nucleotídeos G e C
        gc_count = sequence.count('G') + sequence.count('C')
        total_length = len(sequence)
        
        # Evita divisão por zero
        if total_length == 0:
            return 0.0
        
        # Calcula porcentagem
        gc_percentage = (gc_count / total_length) * 100
        return round(gc_percentage, 2)
    
    def analyze_nucleotide_composition(self, sequence):
        """
        Analisa a composição completa de nucleotídeos
        
        Args:
            sequence (str): Sequência de DNA
            
        Returns:
            dict: Dicionário com contagem e frequência de cada nucleotídeo
        """
        sequence = sequence.upper().replace(" ", "").replace("\n", "").replace("\t", "")
        total_length = len(sequence)
        
        composition = {
            'A': sequence.count('A'),
            'T': sequence.count('T'),
            'G': sequence.count('G'),
            'C': sequence.count('C')
        }
        
        # Calcula frequências (porcentagens)
        frequencies = {
            nucleotide: round((count / total_length) * 100, 2) 
            for nucleotide, count in composition.items()
        }
        
        return {
            'counts': composition,
            'frequencies': frequencies,
            'total_length': total_length
        }
    
    def save_to_database(self, sample_name, sequence, gc_content):
        """
        Salva a análise no banco de dados SQLite
        
        Args:
            sample_name (str): Nome da amostra
            sequence (str): Sequência de DNA
            gc_content (float): Conteúdo GC calculado
            
        Returns:
            tuple: (bool, str) - (sucesso, mensagem)
        """
        try:
            # Limpa a sequência
            clean_sequence = sequence.upper().replace(" ", "").replace("\n", "").replace("\t", "")
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Insere dados na tabela
            cursor.execute('''
                INSERT INTO dna_sequences (sample_name, sequence, gc_content, sequence_length, timestamp)
                VALUES (?, ?, ?, ?, ?)
            ''', (sample_name, clean_sequence, gc_content, len(clean_sequence), datetime.now()))
            
            # Confirma a transação
            conn.commit()
            
            # Verifica se foi inserido
            cursor.execute("SELECT COUNT(*) FROM dna_sequences WHERE sample_name = ? AND sequence = ?", 
                          (sample_name, clean_sequence))
            count = cursor.fetchone()[0]
            
            conn.close()
            
            if count > 0:
                return True, f"✅ Análise salva com sucesso! Total de registros: {count}"
            else:
                return False, "❌ Erro: Dados não foram salvos corretamente"
                
        except Exception as e:
            return False, f"❌ Erro ao salvar no banco de dados: {str(e)}"
    
    def get_all_analyses(self):
        """
        Recupera todas as análises salvas no banco de dados
        
        Returns:
            pandas.DataFrame: DataFrame com todas as análises
        """
        try:
            conn = sqlite3.connect(self.db_path)
            
            # Query SQL para buscar todos os dados
            query = '''
                SELECT id, sample_name, sequence, gc_content, 
                       sequence_length, timestamp
                FROM dna_sequences
                ORDER BY timestamp DESC
            '''
            
            df = pd.read_sql_query(query, conn)
            conn.close()
            
            return df
            
        except Exception as e:
            st.error(f"Erro ao carregar dados: {e}")
            return pd.DataFrame()
    
    def get_database_stats(self):
        """
        Retorna estatísticas básicas do banco de dados
        
        Returns:
            dict: Estatísticas do banco
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Conta total de registros
            cursor.execute("SELECT COUNT(*) FROM dna_sequences")
            total_records = cursor.fetchone()[0]
            
            # Última inserção
            cursor.execute("SELECT MAX(timestamp) FROM dna_sequences")
            last_insert = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'total_records': total_records,
                'last_insert': last_insert
            }
            
        except Exception as e:
            return {'total_records': 0, 'last_insert': None, 'error': str(e)}

def create_nucleotide_chart(composition_data):
    """
    Cria gráfico de barras para composição de nucleotídeos
    
    Args:
        composition_data (dict): Dados de composição dos nucleotídeos
        
    Returns:
        plotly.graph_objects.Figure: Gráfico plotly
    """
    nucleotides = list(composition_data['counts'].keys())
    counts = list(composition_data['counts'].values())
    frequencies = list(composition_data['frequencies'].values())
    
    # Cores específicas para cada nucleotídeo (padrão em bioinformática)
    colors = {
        'A': '#FF6B6B',  # Vermelho para Adenina
        'T': '#4ECDC4',  # Azul-verde para Timina
        'G': '#45B7D1',  # Azul para Guanina
        'C': '#96CEB4'   # Verde para Citosina
    }
    
    fig = go.Figure(data=[
        go.Bar(
            x=nucleotides,
            y=counts,
            text=[f'{freq}%' for freq in frequencies],
            textposition='auto',
            marker_color=[colors[nuc] for nuc in nucleotides],
            hovertemplate='<b>%{x}</b><br>' +
                         'Contagem: %{y}<br>' +
                         'Frequência: %{text}<br>' +
                         '<extra></extra>'
        )
    ])
    
    fig.update_layout(
        title="Composição de Nucleotídeos",
        xaxis_title="Nucleotídeos",
        yaxis_title="Contagem",
        showlegend=False,
        height=400
    )
    
    return fig

def create_gc_history_chart(df):
    """
    Cria gráfico de linha mostrando histórico do conteúdo GC
    
    Args:
        df (pandas.DataFrame): DataFrame com dados históricos
        
    Returns:
        plotly.express.line: Gráfico de linha plotly
    """
    if df.empty:
        return None
    
    # Prepara dados para o gráfico
    df_sorted = df.sort_values('timestamp')
    
    fig = px.line(
        df_sorted, 
        x='timestamp', 
        y='gc_content',
        hover_data=['sample_name', 'sequence_length'],
        title="Histórico do Conteúdo GC",
        labels={
            'timestamp': 'Data/Hora',
            'gc_content': 'Conteúdo GC (%)',
            'sample_name': 'Nome da Amostra',
            'sequence_length': 'Comprimento'
        }
    )
    
    fig.update_traces(mode='markers+lines')
    fig.update_layout(height=400)
    
    return fig

def main():
    """
    Função principal da aplicação Streamlit
    Controla toda a interface do usuário e fluxo da aplicação
    """
    # Inicializa o analisador de DNA
    analyzer = DNAAnalyzer()
    
    # Título principal da aplicação
    st.title("🧬 Analisador de Conteúdo GC em DNA")
    st.markdown("**Aplicação para análise bioinformática de sequências de DNA**")
    
    # Sidebar para navegação
    st.sidebar.title("Menu de Navegação")
    option = st.sidebar.selectbox(
        "Escolha uma opção:",
        ["Análise de Nova Sequência", "Histórico de Análises", "Estatísticas Gerais"]
    )
    
    # Status do banco de dados na sidebar
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📊 Status do Banco")
    db_stats = analyzer.get_database_stats()
    if 'error' not in db_stats:
        st.sidebar.metric("Total de Registros", db_stats['total_records'])
        if db_stats['last_insert']:
            st.sidebar.text(f"Última inserção: {db_stats['last_insert']}")
    else:
        st.sidebar.error("Erro ao conectar banco")
    
    # === SEÇÃO 1: ANÁLISE DE NOVA SEQUÊNCIA ===
    if option == "Análise de Nova Sequência":
        st.header("📊 Análise de Nova Sequência")
        
        # Cria duas colunas: formulário e instruções
        col1, col2 = st.columns([2, 1])
        
        with col2:
            st.markdown("### 💡 Instruções")
            st.markdown("""
            **Formato da Sequência:**
            - Use apenas A, T, G, C
            - Maiúsculas ou minúsculas
            - Espaços serão removidos
            
            **Exemplo:**
            ```
            ATGCGATCGTAGCTA
            AAATTTGGGCCC
            ```
            
            **Sobre Conteúdo GC:**
            - Baixo: < 30%
            - Médio: 30-50%
            - Alto: > 50%
            """)
        
        with col1:
            # Formulário para entrada de dados
            with st.form("dna_analysis_form", clear_on_submit=False):
                # Campo para nome da amostra
                sample_name = st.text_input(
                    "Nome da Amostra:",
                    placeholder="Ex: Amostra_001, Gene_BRCA1, etc."
                )
                
                # Campo para sequência de DNA
                dna_sequence = st.text_area(
                    "Sequência de DNA:",
                    placeholder="Digite a sequência de DNA (apenas A, T, G, C)",
                    help="Insira apenas nucleotídeos válidos: A, T, G, C",
                    height=100
                )
                
                # Checkbox para salvamento automático
                auto_save = st.checkbox("💾 Salvar automaticamente no banco", value=True)
                
                # Botão para submeter análise
                submitted = st.form_submit_button("🔬 Analisar Sequência", use_container_width=True)
            
            # Processamento quando formulário é submetido
            if submitted:
                if not sample_name:
                    st.error("❌ Por favor, insira um nome para a amostra.")
                elif not dna_sequence:
                    st.error("❌ Por favor, insira uma sequência de DNA.")
                else:
                    # Valida a sequência
                    is_valid, message = analyzer.validate_dna_sequence(dna_sequence)
                    
                    if not is_valid:
                        st.error(f"❌ Sequência inválida: {message}")
                    else:
                        # Processa sequência válida
                        clean_sequence = dna_sequence.upper().replace(" ", "").replace("\n", "").replace("\t", "")
                        
                        # Calcula conteúdo GC
                        gc_content = analyzer.calculate_gc_content(clean_sequence)
                        
                        # Analisa composição de nucleotídeos
                        composition = analyzer.analyze_nucleotide_composition(clean_sequence)
                        
                        # Exibe resultados
                        st.success("✅ Análise concluída com sucesso!")
                        
                        # Salvamento automático ou manual
                        if auto_save:
                            success, save_message = analyzer.save_to_database(sample_name, clean_sequence, gc_content)
                            if success:
                                st.success(save_message)
                            else:
                                st.error(save_message)
                        
                        # Métricas principais
                        col1_metrics, col2_metrics, col3_metrics, col4_metrics = st.columns(4)
                        
                        with col1_metrics:
                            st.metric("Conteúdo GC", f"{gc_content}%")
                        with col2_metrics:
                            st.metric("Comprimento", f"{composition['total_length']} bp")
                        with col3_metrics:
                            st.metric("Conteúdo AT", f"{100 - gc_content}%")
                        with col4_metrics:
                            # Classificação do conteúdo GC
                            if gc_content < 30:
                                gc_class = "Baixo"
                                gc_color = "red"
                            elif gc_content < 50:
                                gc_class = "Médio"
                                gc_color = "orange"
                            else:
                                gc_class = "Alto"
                                gc_color = "green"
                            st.metric("Classificação GC", gc_class)
                        
                        # Gráfico de composição
                        st.subheader("📈 Composição de Nucleotídeos")
                        chart = create_nucleotide_chart(composition)
                        st.plotly_chart(chart, use_container_width=True)
                        
                        # Tabela detalhada
                        st.subheader("📋 Detalhes da Análise")
                        details_df = pd.DataFrame({
                            'Nucleotídeo': ['A', 'T', 'G', 'C'],
                            'Contagem': [composition['counts'][nuc] for nuc in ['A', 'T', 'G', 'C']],
                            'Frequência (%)': [composition['frequencies'][nuc] for nuc in ['A', 'T', 'G', 'C']]
                        })
                        st.dataframe(details_df, use_container_width=True)
                        
                        # Informações adicionais sobre a sequência
                        st.subheader("🔬 Informações Biológicas")
                        col_info1, col_info2 = st.columns(2)
                        
                        with col_info1:
                            st.markdown(f"""
                            **Análise da Sequência:**
                            - **Nome:** {sample_name}
                            - **Comprimento:** {composition['total_length']} nucleotídeos
                            - **Conteúdo GC:** {gc_content}%
                            - **Conteúdo AT:** {100 - gc_content}%
                            """)
                        
                        with col_info2:
                            st.markdown(f"""
                            **Significado Biológico:**
                            - **Estabilidade:** {'Alta' if gc_content > 50 else 'Média' if gc_content > 30 else 'Baixa'}
                            - **Tm estimada:** ~{round(2 * (composition['counts']['A'] + composition['counts']['T']) + 4 * (composition['counts']['G'] + composition['counts']['C']))}°C
                            - **Tipo:** {'Rica em GC' if gc_content > 60 else 'Rica em AT' if gc_content < 40 else 'Balanceada'}
                            """)
                        
                        # Botão para salvamento manual (se não foi automático)
                        if not auto_save:
                            if st.button("💾 Salvar Análise no Banco", use_container_width=True):
                                success, save_message = analyzer.save_to_database(sample_name, clean_sequence, gc_content)
                                if success:
                                    st.success(save_message)
                                    st.rerun()  # Atualiza a página para mostrar novos dados
                                else:
                                    st.error(save_message)
    
    # === SEÇÃO 2: HISTÓRICO DE ANÁLISES ===
    elif option == "Histórico de Análises":
        st.header("📚 Histórico de Análises")
        
        # Carrega dados do banco
        df = analyzer.get_all_analyses()
        
        if df.empty:
            st.info("📋 Nenhuma análise encontrada no banco de dados.")
            st.markdown("**Para adicionar dados:**")
            st.markdown("1. Vá para 'Análise de Nova Sequência'")
            st.markdown("2. Insira uma sequência de DNA")
            st.markdown("3. Marque 'Salvar automaticamente no banco'")
        else:
            st.success(f"✅ Encontradas **{len(df)}** análises no banco de dados.")
            
            # Botão para atualizar dados
            if st.button("🔄 Atualizar Dados"):
                st.rerun()
            
            # Gráfico histórico
            st.subheader("📈 Evolução do Conteúdo GC")
            history_chart = create_gc_history_chart(df)
            if history_chart:
                st.plotly_chart(history_chart, use_container_width=True)
            
            # Filtros
            st.subheader("🔍 Filtros")
            col_filter1, col_filter2 = st.columns(2)
            
            with col_filter1:
                # Filtro por conteúdo GC
                gc_min, gc_max = st.slider(
                    "Filtrar por Conteúdo GC (%)",
                    min_value=float(df['gc_content'].min()),
                    max_value=float(df['gc_content'].max()),
                    value=(float(df['gc_content'].min()), float(df['gc_content'].max()))
                )
            
            with col_filter2:
                # Filtro por comprimento
                len_min, len_max = st.slider(
                    "Filtrar por Comprimento (bp)",
                    min_value=int(df['sequence_length'].min()),
                    max_value=int(df['sequence_length'].max()),
                    value=(int(df['sequence_length'].min()), int(df['sequence_length'].max()))
                )
            
            # Aplica filtros
            filtered_df = df[
                (df['gc_content'] >= gc_min) & 
                (df['gc_content'] <= gc_max) &
                (df['sequence_length'] >= len_min) & 
                (df['sequence_length'] <= len_max)
            ]
            
            # Tabela com dados filtrados
            st.subheader(f"🗂️ Análises Filtradas ({len(filtered_df)} registros)")
            
            if not filtered_df.empty:
                # Formatação da tabela
                display_df = filtered_df.copy()
                display_df['timestamp'] = pd.to_datetime(display_df['timestamp']).dt.strftime('%d/%m/%Y %H:%M')
                display_df['sequence_preview'] = display_df['sequence'].str[:50] + '...'
                
                # Seleciona colunas para exibir
                columns_to_show = ['sample_name', 'gc_content', 'sequence_length', 'sequence_preview', 'timestamp']
                column_names = ['Nome da Amostra', 'Conteúdo GC (%)', 'Comprimento (bp)', 'Sequência (prévia)', 'Data/Hora']
                
                display_df = display_df[columns_to_show]
                display_df.columns = column_names
                
                st.dataframe(display_df, use_container_width=True)
                
                # Opção para download
                csv = filtered_df.to_csv(index=False)
                st.download_button(
                    label="📥 Download CSV dos Dados Filtrados",
                    data=csv,
                    file_name=f"analises_dna_filtradas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            else:
                st.warning("⚠️ Nenhum registro encontrado com os filtros aplicados.")
    
    # === SEÇÃO 3: ESTATÍSTICAS GERAIS ===
    elif option == "Estatísticas Gerais":
        st.header("📊 Estatísticas Gerais")
        
        df = analyzer.get_all_analyses()
        
        if df.empty:
            st.info("📊 Nenhuma análise encontrada para gerar estatísticas.")
            st.markdown("Adicione algumas análises primeiro na seção 'Análise de Nova Sequência'.")
        else:
            # Estatísticas descritivas
            st.subheader(f"📈 Análise de {len(df)} Sequências")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### 📊 Estatísticas do Conteúdo GC")
                gc_stats = df['gc_content'].describe()
                
                stats_df = pd.DataFrame({
                    'Estatística': ['Média', 'Mediana', 'Mínimo', 'Máximo', 'Desvio Padrão'],
                    'Valor (%)': [
                        round(gc_stats['mean'], 2),
                        round(gc_stats['50%'], 2),
                        round(gc_stats['min'], 2),
                        round(gc_stats['max'], 2),
                        round(gc_stats['std'], 2)
                    ]
                })
                st.dataframe(stats_df, use_container_width=True)
            
            with col2:
                st.markdown("#### 📏 Estatísticas de Comprimento")
                length_stats = df['sequence_length'].describe()
                
                length_df = pd.DataFrame({
                    'Estatística': ['Média', 'Mediana', 'Mínimo', 'Máximo', 'Desvio Padrão'],
                    'Valor (bp)': [
                        int(length_stats['mean']),
                        int(length_stats['50%']),
                        int(length_stats['min']),
                        int(length_stats['max']),
                        int(length_stats['std'])
                    ]
                })
                st.dataframe(length_df, use_container_width=True)
            
            # Métricas resumo
            col_metric1, col_metric2, col_metric3, col_metric4 = st.columns(4)
            
            with col_metric1:
                st.metric("Total de Amostras", len(df))
            with col_metric2:
                st.metric("GC Médio", f"{df['gc_content'].mean():.1f}%")
            with col_metric3:
                st.metric("Comprimento Médio", f"{df['sequence_length'].mean():.0f} bp")
            with col_metric4:
                unique_samples = df['sample_name'].nunique()
                st.metric("Amostras Únicas", unique_samples)
            
            # Histograma do conteúdo GC
            st.subheader("📊 Distribuição do Conteúdo GC")
            hist_fig = px.histogram(
                df, 
                x='gc_content', 
                nbins=20,
                title="Distribuição do Conteúdo GC nas Amostras",
                labels={'gc_content': 'Conteúdo GC (%)', 'count': 'Número de Amostras'},
                color_discrete_sequence=['#45B7D1']
            )
            hist_fig.update_layout(showlegend=False)
            st.plotly_chart(hist_fig, use_container_width=True)
            
            # Scatter plot: GC vs Comprimento
            st.subheader("🔗 Relação GC vs Comprimento")
            scatter_fig = px.scatter(
                df,
                x='sequence_length',
                y='gc_content',
                hover_data=['sample_name'],
                title="Conteúdo GC vs Comprimento da Sequência",
                labels={
                    'sequence_length': 'Comprimento (bp)',
                    'gc_content': 'Conteúdo GC (%)',
                    'sample_name': 'Nome da Amostra'
                },
                color='gc_content',
                color_continuous_scale='viridis'
            )
            st.plotly_chart(scatter_fig, use_container_width=True)
    
    # Rodapé informativo
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📖 Sobre o Projeto")
    st.sidebar.markdown("""
    **Desenvolvido para:**
    - Análise de conteúdo GC
    - Estudos de bioinformática
    - Armazenamento em SQLite
    - Visualização interativa
    
    **Tecnologias:**
    - Python 🐍
    - Streamlit 🚀
    - SQLite 💾
    - Plotly 📊
    """)
    
    # Debug do banco na sidebar
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🔧 Debug do Banco")
    if st.sidebar.button("🗑️ Limpar Banco (CUIDADO!)"):
        try:
            conn = sqlite3.connect(analyzer.db_path)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM dna_sequences")
            conn.commit()
            conn.close()
            st.sidebar.success("Banco limpo!")
            st.rerun()
        except Exception as e:
            st.sidebar.error(f"Erro: {e}")

# Executa a aplicação
if __name__ == "__main__":
    main()

    