import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
import re

# Configuração da página do Streamlit
st.set_page_config(
    page_title="Sistema de Análise Genética",
    page_icon="🧬",
    layout="wide"
)

# Função para criar e conectar ao banco de dados
def criar_banco_dados():
    """
    Cria a conexão com o banco SQLite e inicializa as tabelas necessárias.
    O SQLite é ideal para projetos pequenos pois não requer servidor separado.
    """
    # Conecta ao banco (cria o arquivo se não existir)
    conn = sqlite3.connect('genetica.db')
    cursor = conn.cursor()
    
    # Cria a tabela de pacientes se não existir
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pacientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            idade INTEGER NOT NULL,
            data_cadastro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Cria a tabela de análises genéticas
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS analises_geneticas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paciente_id INTEGER,
            sequencia_paciente TEXT NOT NULL,
            sequencia_referencia TEXT NOT NULL,
            total_nucleotideos INTEGER,
            diferencas_encontradas INTEGER,
            porcentagem_similaridade REAL,
            posicoes_diferencas TEXT,
            data_analise TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (paciente_id) REFERENCES pacientes (id)
        )
    ''')
    
    # Confirma as alterações no banco
    conn.commit()
    return conn

# Função para validar sequência de DNA
def validar_sequencia_dna(sequencia):
    """
    Valida se a sequência contém apenas nucleotídeos válidos (A, T, G, C).
    Em bioinformática, é crucial validar dados de entrada para evitar erros.
    """
    # Remove espaços e converte para maiúscula
    sequencia = sequencia.upper().replace(" ", "").replace("\n", "")
    
    # Verifica se contém apenas A, T, G, C
    if not re.match("^[ATGC]+$", sequencia):
        return False, "Sequência inválida! Use apenas A, T, G, C"
    
    return True, sequencia

# Função para comparar sequências de DNA
def comparar_sequencias(seq_paciente, seq_referencia):
    """
    Compara duas sequências de DNA nucleotídeo por nucleotídeo.
    Retorna estatísticas detalhadas da comparação.
    """
    # Garante que ambas tenham o mesmo comprimento para comparação
    tamanho_min = min(len(seq_paciente), len(seq_referencia))
    
    # Lista para armazenar posições onde há diferenças
    diferencas = []
    
    # Compara cada posição
    for i in range(tamanho_min):
        if seq_paciente[i] != seq_referencia[i]:
            # Armazena a posição (1-indexed) e os nucleotídeos diferentes
            diferencas.append({
                'posicao': i + 1,
                'paciente': seq_paciente[i],
                'referencia': seq_referencia[i]
            })
    
    # Calcula estatísticas
    total_nucleotideos = tamanho_min
    num_diferencas = len(diferencas)
    similaridade = ((total_nucleotideos - num_diferencas) / total_nucleotideos) * 100
    
    return {
        'total_nucleotideos': total_nucleotideos,
        'diferencas': num_diferencas,
        'similaridade': round(similaridade, 2),
        'posicoes_diferencas': diferencas
    }

# Função para salvar paciente no banco
def salvar_paciente(conn, nome, idade):
    """
    Insere um novo paciente no banco de dados.
    Retorna o ID do paciente inserido.
    """
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO pacientes (nome, idade) VALUES (?, ?)",
        (nome, idade)
    )
    conn.commit()
    return cursor.lastrowid

# Função para salvar análise genética
def salvar_analise(conn, paciente_id, seq_paciente, seq_referencia, resultado):
    """
    Salva os resultados da análise genética no banco de dados.
    """
    cursor = conn.cursor()
    
    # Converte as posições de diferenças para string JSON-like
    posicoes_str = str(resultado['posicoes_diferencas'])
    
    cursor.execute('''
        INSERT INTO analises_geneticas 
        (paciente_id, sequencia_paciente, sequencia_referencia, 
         total_nucleotideos, diferencas_encontradas, porcentagem_similaridade, 
         posicoes_diferencas) 
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (
        paciente_id, seq_paciente, seq_referencia,
        resultado['total_nucleotideos'], resultado['diferencas'],
        resultado['similaridade'], posicoes_str
    ))
    conn.commit()

# Função para buscar histórico de análises
def buscar_historico(conn):
    """
    Recupera o histórico completo de análises do banco de dados.
    """
    query = '''
        SELECT 
            p.nome,
            p.idade,
            a.total_nucleotideos,
            a.diferencas_encontradas,
            a.porcentagem_similaridade,
            a.data_analise
        FROM analises_geneticas a
        JOIN pacientes p ON a.paciente_id = p.id
        ORDER BY a.data_analise DESC
    '''
    return pd.read_sql_query(query, conn)

# Interface principal do Streamlit
def main():
    st.title("🧬 Sistema de Análise de Variações Genéticas")
    st.markdown("### Ferramenta para análise de sequências de DNA em pacientes")
    
    # Conecta ao banco de dados
    conn = criar_banco_dados()
    
    # Sidebar para navegação
    st.sidebar.title("Navegação")
    opcao = st.sidebar.selectbox(
        "Escolha uma opção:",
        ["Nova Análise", "Histórico de Análises", "Sobre o Sistema"]
    )
    
    if opcao == "Nova Análise":
        st.header("📝 Nova Análise Genética")
        
        # Formulário para dados do paciente
        with st.form("analise_genetica"):
            col1, col2 = st.columns(2)
            
            with col1:
                nome_paciente = st.text_input("Nome do Paciente:")
                idade_paciente = st.number_input("Idade:", min_value=0, max_value=120, value=25)
            
            with col2:
                st.info("💡 **Dica**: Use apenas A, T, G, C nas sequências")
            
            # Área para sequências de DNA
            st.subheader("Sequências de DNA")
            
            seq_paciente = st.text_area(
                "Sequência do Paciente:",
                height=100,
                help="Digite a sequência de DNA do paciente (apenas A, T, G, C)"
            )
            
            seq_referencia = st.text_area(
                "Sequência de Referência:",
                height=100,
                help="Digite a sequência de DNA de referência para comparação",
                value="ATGCGATCGTAGCTATCGATCGTAGCTATCGATCG"  # Exemplo padrão
            )
            
            # Botão para processar
            submitted = st.form_submit_button("🔬 Analisar Sequências")
            
            if submitted:
                # Validações
                if not nome_paciente:
                    st.error("Por favor, digite o nome do paciente.")
                elif not seq_paciente or not seq_referencia:
                    st.error("Por favor, digite ambas as sequências de DNA.")
                else:
                    # Valida sequência do paciente
                    valida_pac, seq_pac_limpa = validar_sequencia_dna(seq_paciente)
                    if not valida_pac:
                        st.error(f"Sequência do paciente: {seq_pac_limpa}")
                        return
                    
                    # Valida sequência de referência
                    valida_ref, seq_ref_limpa = validar_sequencia_dna(seq_referencia)
                    if not valida_ref:
                        st.error(f"Sequência de referência: {seq_ref_limpa}")
                        return
                    
                    # Realiza a análise
                    resultado = comparar_sequencias(seq_pac_limpa, seq_ref_limpa)
                    
                    # Salva no banco de dados
                    paciente_id = salvar_paciente(conn, nome_paciente, idade_paciente)
                    salvar_analise(conn, paciente_id, seq_pac_limpa, seq_ref_limpa, resultado)
                    
                    # Exibe resultados
                    st.success("✅ Análise concluída com sucesso!")
                    
                    # Métricas principais
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Total de Nucleotídeos", resultado['total_nucleotideos'])
                    
                    with col2:
                        st.metric("Diferenças Encontradas", resultado['diferencas'])
                    
                    with col3:
                        st.metric("Similaridade", f"{resultado['similaridade']}%")
                    
                    with col4:
                        # Interpretação clínica básica
                        if resultado['similaridade'] >= 99:
                            status = "🟢 Normal"
                        elif resultado['similaridade'] >= 95:
                            status = "🟡 Atenção"
                        else:
                            status = "🔴 Significativa"
                        st.metric("Status", status)
                    
                    # Detalhes das diferenças
                    if resultado['posicoes_diferencas']:
                        st.subheader("🔍 Detalhes das Variações")
                        
                        # Cria dataframe com as diferenças
                        df_dif = pd.DataFrame(resultado['posicoes_diferencas'])
                        st.dataframe(df_dif, use_container_width=True)
                        
                        # Visualização das sequências
                        st.subheader("📊 Comparação Visual")
                        
                        # Mostra apenas os primeiros 50 nucleotídeos para visualização
                        tamanho_viz = min(50, len(seq_pac_limpa))
                        
                        st.text("Paciente:   " + seq_pac_limpa[:tamanho_viz])
                        st.text("Referência: " + seq_ref_limpa[:tamanho_viz])
                        
                        # Marca as diferenças
                        marcador = ""
                        for i in range(tamanho_viz):
                            if i < len(seq_pac_limpa) and i < len(seq_ref_limpa):
                                if seq_pac_limpa[i] != seq_ref_limpa[i]:
                                    marcador += "^"
                                else:
                                    marcador += " "
                        st.text("Diferenças: " + marcador)
    
    elif opcao == "Histórico de Análises":
        st.header("📊 Histórico de Análises")
        
        # Busca dados do histórico
        df_historico = buscar_historico(conn)
        
        if not df_historico.empty:
            # Estatísticas gerais
            st.subheader("📈 Estatísticas Gerais")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Total de Análises", len(df_historico))
            
            with col2:
                media_similaridade = df_historico['porcentagem_similaridade'].mean()
                st.metric("Similaridade Média", f"{media_similaridade:.1f}%")
            
            with col3:
                total_diferencas = df_historico['diferencas_encontradas'].sum()
                st.metric("Total de Variações", int(total_diferencas))
            
            # Tabela do histórico
            st.subheader("🗂️ Registros Detalhados")
            
            # Formata as colunas para melhor visualização
            df_display = df_historico.copy()
            df_display['data_analise'] = pd.to_datetime(df_display['data_analise']).dt.strftime('%d/%m/%Y %H:%M')
            df_display.columns = ['Paciente', 'Idade', 'Nucleotídeos', 'Diferenças', 'Similaridade %', 'Data/Hora']
            
            st.dataframe(df_display, use_container_width=True)
            
            # Gráfico de distribuição de similaridade
            st.subheader("📊 Distribuição de Similaridade")
            st.bar_chart(df_historico['porcentagem_similaridade'])
            
        else:
            st.info("Nenhuma análise encontrada. Realize sua primeira análise na aba 'Nova Análise'.")
    
    elif opcao == "Sobre o Sistema":
        st.header("ℹ️ Sobre o Sistema")
        
        st.markdown("""
        ### 🎯 Objetivo
        Este sistema foi desenvolvido para análise de variações genéticas, comparando sequências de DNA de pacientes 
        com sequências de referência.
        
        ### 🔬 Funcionalidades
        - **Validação de Sequências**: Verifica se as sequências contêm apenas nucleotídeos válidos (A, T, G, C)
        - **Análise Comparativa**: Compara sequência do paciente com referência nucleotídeo por nucleotídeo
        - **Cálculo de Similaridade**: Determina o percentual de similaridade entre as sequências
        - **Armazenamento**: Salva dados de pacientes e análises em banco SQLite
        - **Histórico**: Mantém registro completo de todas as análises realizadas
        
        ### 📊 Interpretação dos Resultados
        - **🟢 ≥99% Similaridade**: Considerado normal
        - **🟡 95-98% Similaridade**: Requer atenção
        - **🔴 <95% Similaridade**: Variação significativa
        
        ### 🛠️ Tecnologias Utilizadas
        - **Python**: Linguagem de programação principal
        - **SQLite**: Banco de dados local
        - **Streamlit**: Interface web interativa
        - **Pandas**: Manipulação e análise de dados
        
        ### 👨‍🏫 Conceitos de Bioinformática
        - **Sequenciamento de DNA**: Análise da ordem dos nucleotídeos
        - **Variações Genéticas**: Diferenças na sequência de DNA entre indivíduos
        - **Similaridade de Sequências**: Medida de quão parecidas são duas sequências
        - **Análise Comparativa**: Método fundamental em genética médica
        """)
    
    # Fecha conexão com o banco
    conn.close()

# Executa a aplicação
if __name__ == "__main__":
    main()
