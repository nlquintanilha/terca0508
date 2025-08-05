import streamlit as st
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime

# --- Funções do Banco de Dados ---
def init_db():
    """Conecta ao banco de dados e cria a tabela se ela não existir, com novas colunas."""
    conn = sqlite3.connect('dna_analysis.db')
    cursor = conn.cursor()
    # Adicionamos as colunas 'patient_name' e 'analysis_date'
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sequences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sequence TEXT NOT NULL,
            gc_content REAL NOT NULL,
            patient_name TEXT,
            analysis_date TEXT
        )
    ''')
    conn.commit()
    conn.close()

def save_analysis(sequence, gc_content, patient_name, analysis_date):
    """Salva a análise completa no banco de dados, incluindo nome do paciente e data."""
    conn = sqlite3.connect('dna_analysis.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO sequences (sequence, gc_content, patient_name, analysis_date) 
        VALUES (?, ?, ?, ?)
    ''', (sequence, gc_content, patient_name, analysis_date))
    conn.commit()
    conn.close()

def get_all_analyses():
    """Recupera todas as análises salvas no banco de dados para exibir no histórico."""
    conn = sqlite3.connect('dna_analysis.db')
    # Selecionamos todas as colunas para o DataFrame
    df = pd.read_sql_query("SELECT patient_name, sequence, gc_content, analysis_date FROM sequences", conn)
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
    sequence = sequence.upper()
    
    base_counts = {
        'A': sequence.count('A'),
        'T': sequence.count('T'),
        'C': sequence.count('C'),
        'G': sequence.count('G')
    }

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
    init_db()
    
    st.title("Analisador de Conteúdo CG e Visualização de DNA")
    st.write("Insira uma sequência de DNA, o nome do paciente para análise e veja o histórico.")
    
    # Campo de entrada para o nome do paciente
    patient_name = st.text_input("Nome do Paciente:")
    
    # Campo de entrada de texto para a sequência de DNA
    user_sequence = st.text_area("Sequência de DNA:", height=100)
    
    if st.button("Analisar Sequência"):
        if not user_sequence:
            st.error("Por favor, insira uma sequência de DNA.")
        elif not patient_name:
            st.error("Por favor, insira o nome do paciente.")
        else:
            if all(base in 'ATCGatcg' for base in user_sequence):
                # Calcula o conteúdo GC
                gc_content = calculate_gc_content(user_sequence)
                
                # Captura a data e hora atual
                analysis_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                # Salva a análise completa no banco de dados
                save_analysis(user_sequence, gc_content, patient_name, analysis_date)
                
                st.success("Análise concluída e salva!")
                st.write(f"Paciente: **{patient_name}**")
                st.write(f"Data da Análise: **{analysis_date}**")
                st.write(f"O conteúdo de GC é: **{gc_content:.2f}%**")
                
                st.subheader("Gráfico de Frequência de Bases")
                fig = create_base_frequency_plot(user_sequence)
                st.pyplot(fig)
            else:
                st.error("Sequência inválida. Por favor, use apenas as bases A, T, C, G.")
    
    st.markdown("---")
    st.subheader("Histórico de Análises")
    
    df_history = get_all_analyses()
    
    if not df_history.empty:
        st.dataframe(df_history)
    else:
        st.info("Nenhuma análise salva ainda.")

if __name__ == "__main__":
    main()