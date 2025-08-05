import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime

# --- Sequência de Referência (Hardcoded para este exemplo) ---
# Em um projeto real, esta sequência viria de um arquivo ou banco de dados.
# Vamos usar uma sequência fictícia de um gene.
REFERENCE_SEQUENCE = "ATGCGCCGCTAGGCTAAGCTAGCTGACGTAGCTAGCTA"

# --- Funções do Banco de Dados ---
def init_db():
    """Conecta ao banco de dados e cria a tabela 'comparisons' se ela não existir."""
    conn = sqlite3.connect('dna_comparisons.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS comparisons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT NOT NULL,
            patient_age INTEGER NOT NULL,
            patient_sequence TEXT NOT NULL,
            reference_sequence TEXT NOT NULL,
            differences INTEGER NOT NULL,
            analysis_date TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def save_comparison(patient_name, patient_age, patient_sequence, reference_sequence, differences):
    """Salva os resultados da comparação no banco de dados."""
    conn = sqlite3.connect('dna_comparisons.db')
    cursor = conn.cursor()
    analysis_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute('''
        INSERT INTO comparisons (patient_name, patient_age, patient_sequence, reference_sequence, differences, analysis_date) 
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (patient_name, patient_age, patient_sequence, reference_sequence, differences, analysis_date))
    conn.commit()
    conn.close()

def get_all_comparisons():
    """Recupera todas as comparações salvas para exibir no histórico."""
    conn = sqlite3.connect('dna_comparisons.db')
    df = pd.read_sql_query("SELECT patient_name, patient_age, differences, analysis_date FROM comparisons", conn)
    conn.close()
    return df

# --- Funções de Análise de DNA ---
def compare_sequences(patient_seq, ref_seq):
    """
    Compara duas sequências de DNA e conta o número de diferenças de nucleotídeos.
    Esta função assume que as sequências já estão alinhadas e têm o mesmo comprimento.
    """
    # Garantimos que as sequências tenham o mesmo comprimento para a comparação
    if len(patient_seq) != len(ref_seq):
        st.error("Erro: As sequências têm comprimentos diferentes e não podem ser comparadas.")
        return -1

    differences = 0
    # Iteramos sobre as sequências e contamos onde os nucleotídeos são diferentes
    for i in range(len(patient_seq)):
        if patient_seq[i].upper() != ref_seq[i].upper():
            differences += 1
            
    return differences

# --- Interface do Streamlit ---
def main():
    """Função principal que constrói a aplicação Streamlit."""
    init_db()
    
    st.title("Comparador de Sequências de DNA com Referência")
    st.write("Insira os dados do paciente e sua sequência para comparar com a sequência de referência.")
    
    # Exibe a sequência de referência para o usuário
    st.info(f"A sequência de referência é: `{REFERENCE_SEQUENCE}`")
    
    # Campos de entrada de dados do paciente
    patient_name = st.text_input("Nome do Paciente:")
    patient_age = st.number_input("Idade do Paciente:", min_value=0, max_value=120)
    
    # Campo de entrada de texto para a sequência de DNA do paciente
    patient_sequence = st.text_area("Sequência de DNA do Paciente:", height=100)
    
    if st.button("Comparar Sequência"):
        # Validação básica dos dados inseridos
        if not patient_name or not patient_sequence:
            st.error("Por favor, preencha o nome e a sequência do paciente.")
        elif len(patient_sequence) != len(REFERENCE_SEQUENCE):
            st.error("Erro: A sequência do paciente deve ter o mesmo comprimento que a sequência de referência.")
        elif not all(base in 'ATCGatcg' for base in patient_sequence):
            st.error("Sequência inválida. Por favor, use apenas as bases A, T, C, G.")
        else:
            # Realiza a comparação
            diff_count = compare_sequences(patient_sequence, REFERENCE_SEQUENCE)
            
            if diff_count != -1:
                # Salva a análise no banco de dados
                save_comparison(patient_name, patient_age, patient_sequence, REFERENCE_SEQUENCE, diff_count)
                
                # Exibe o resultado para o usuário
                st.success("Comparação concluída e salva!")
                st.write(f"Paciente: **{patient_name}**")
                st.write(f"Idade: **{patient_age}**")
                st.write(f"A sequência do paciente possui **{diff_count}** diferença(s) de nucleotídeo(s) em relação à referência.")
    
    # --- Seção para exibir o histórico de análises ---
    st.markdown("---")
    st.subheader("Histórico de Comparações")
    
    df_history = get_all_comparisons()
    
    if not df_history.empty:
        st.dataframe(df_history)
    else:
        st.info("Nenhuma comparação salva ainda.")

if __name__ == "__main__":
    main()
