import streamlit as st
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt

# --- Funções do Banco de Dados ---
def init_db():
    """Conecta ao banco de dados e cria a tabela se ela não existir."""
    conn = sqlite3.connect('dna_analysis.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sequences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sequence TEXT NOT NULL,
            gc_content REAL NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def save_analysis(sequence, gc_content):
    """Salva a sequência e o conteúdo GC no banco de dados."""
    conn = sqlite3.connect('dna_analysis.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO sequences (sequence, gc_content) VALUES (?, ?)
    ''', (sequence, gc_content))
    conn.commit()
    conn.close()

def get_all_analyses():
    """Recupera todas as análises salvas no banco de dados."""
    conn = sqlite3.connect('dna_analysis.db')
    df = pd.read_sql_query("SELECT sequence, gc_content FROM sequences", conn)
    conn.close()
    return df

# --- Funções de Análise de DNA ---
def calculate_gc_content(sequence):
    """Calcula o percentual de G+C em uma sequência de DNA."""
    if not sequence:
        return 0
    gc_count = sequence.upper().count('G') + sequence.upper().count('C')
    total_bases = len(sequence)
    return (gc_count / total_bases) * 100

def create_base_frequency_plot(sequence):
    """Cria um gráfico de barras da frequência de bases."""
    # Garante que a sequência esteja em maiúsculas para contagem correta
    sequence = sequence.upper()
    
    # Conta a frequência de cada base
    base_counts = {
        'A': sequence.count('A'),
        'T': sequence.count('T'),
        'C': sequence.count('C'),
        'G': sequence.count('G')
    }

    # Cria o gráfico usando Matplotlib
    fig, ax = plt.subplots()
    bases = list(base_counts.keys())
    counts = list(base_counts.values())
    ax.bar(bases, counts, color=['green', 'red', 'blue', 'orange'])
    ax.set_title('Frequência de Bases na Sequência')
    ax.set_ylabel('Número de Bases')
    ax.set_xlabel('Bases')
    
    return fig

# --- Interface do Streamlit ---
def main():
    """Função principal que constrói a aplicação Streamlit."""
    # Inicializa o banco de dados
    init_db()
    
    st.title("Analisador de Conteúdo CG e Visualização de DNA")
    st.write("Insira uma sequência de DNA para calcular seu conteúdo de CG e ver a frequência de bases.")
    
    # Campo de entrada de texto para a sequência de DNA
    user_sequence = st.text_area("Sequência de DNA:", height=100)
    
    if st.button("Analisar Sequência"):
        if not user_sequence:
            st.error("Por favor, insira uma sequência de DNA.")
        else:
            # Validação da sequência para garantir que contém apenas bases A, T, C, G
            if all(base in 'ATCGatcg' for base in user_sequence):
                # Calcula o conteúdo GC
                gc_content = calculate_gc_content(user_sequence)
                
                # Salva a análise no banco de dados
                save_analysis(user_sequence, gc_content)
                
                # Exibe o resultado para o usuário
                st.success("Análise concluída!")
                st.write(f"O conteúdo de GC é: **{gc_content:.2f}%**")
                
                # Exibe o gráfico de frequência
                st.subheader("Gráfico de Frequência de Bases")
                fig = create_base_frequency_plot(user_sequence)
                st.pyplot(fig)
            else:
                st.error("Sequência inválida. Por favor, use apenas as bases A, T, C, G.")
    
    # --- Seção para exibir o histórico de análises ---
    st.markdown("---")
    st.subheader("Histórico de Análises")
    
    # Recupera todas as análises do banco de dados
    df_history = get_all_analyses()
    
    if not df_history.empty:
        st.dataframe(df_history)
    else:
        st.info("Nenhuma análise salva ainda.")

if __name__ == "__main__":
    main()