import streamlit as st
import pandas as pd
import sqlite3
from pathlib import Path   # Path: manipulação de caminho de arquivo
from collections import Counter #Counter: contagem rápida de caracteres
import datetime
import matplotlib.pyplot as plt
import io # io: para buffer (exportação)

# --- configurações ---
DB_PATH = Path("data") / "sequences.db"         # local do arquivo do DB (pasta data/)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)  # garante que a pasta 'data/' exista

# --- funções de banco de dados ---

def init_db(db_path: Path):
    """Cria o banco de dados e a tabela se não existirem."""
conn = sqlite3.connect(str(db_path))
cur = conn.cursor()

#tabela com conagens separada e métricas de (CG) (incluindo e excluindo N)

cur.execute("""
    CREATE TABLE IF NOT EXISTS sequences (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        seq TEXT NOT NULL,
        length INTEGER NOT NULL,
        a_count INTEGER,
        t_count INTEGER,
        c_count INTEGER,
        g_count INTEGER,
        n_count INTEGER,
        gc_including_n REAL,
        gc_excluding_n REAL,
        created_at TEXT NOT NULL
    )
""")
conn.commit()
conn.close()

def insert_sequence(conn, seq, counts, gc_inc, gc_exc):
    """
    Insere um registro na tabela 'sequences'.
    counts = dict com chaves 'A','T','C','G','N'
    gc_inc = GC% considerando o comprimento total (inclui N)
    gc_exc = GC% excluindo Ns (None se denom == 0)
    """
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO sequences
        (seq, length, a_count, t_count, c_count, g_count, n_count, gc_including_n, gc_excluding_n, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        seq,
        len(seq),
        counts.get("A", 0),
        counts.get("T", 0),
        counts.get("C", 0),
        counts.get("G", 0),
        counts.get("N", 0),
        gc_inc,
        gc_exc if gc_exc is not None else None,
        datetime.datetime.utcnow().isoformat()  # timestamp em UTC ISO format
    ))
    conn.commit()
    return cur.lastrowid            

def fetch_all(conn, limit=200):
    """
    Retorna as últimas `limit` entradas ordenadas por id desc.
    """
    cur = conn.cursor()
    cur.execute("SELECT * FROM sequences ORDER BY id DESC LIMIT ?", (limit,))
    cols = [c[0] for c in cur.description]       # nomes das colunas
    rows = cur.fetchall()
    # transforma em DataFrame para exibição/exportação mais fácil
    df = pd.DataFrame(rows, columns=cols)
    return df

# --- funções de análise de sequência ---
ALLOWED = set("ACGTN")                          # bases permitidas (maiúsculas)

def sanitize_sequence(raw: str) -> str:
    """
    Remove espaços, quebras de linha, converte para maiúsculas e retorna string.
    Não remove caracteres inválidos — isso será validado depois.
    """
    seq = raw.upper()                            # converte para maiúsculas
    seq = "".join(seq.split())                   # remove espaços e quebras de linha
    return seq

def validate_sequence(seq: str):
    """
    Verifica se a sequência contém apenas caracteres permitidos.
    Retorna (True, []) se válido, caso contrário (False, [listadecharsinvalidos]).
    """
    invalid = sorted(set(seq) - ALLOWED)         # caracteres que não pertencem a ALLOWED
    return (len(invalid) == 0, invalid)

def compute_counts_and_gc(seq: str):
    """
    Conta bases e calcula GC%:
      - gc_including_n: (G + C) / length_total * 100
      - gc_excluding_n: (G + C) / (A+T+C+G) * 100  (None se denom == 0)
    Retorna (counts_dict, gc_including_n, gc_excluding_n)
    """
    counter = Counter(seq)                       # conta cada caractere
    a = counter.get("A", 0)
    t = counter.get("T", 0)
    c = counter.get("C", 0)
    g = counter.get("G", 0)
    n = counter.get("N", 0)
    length = a + t + c + g + n
    # GC incluindo Ns no denominador
    gc_including_n = ((g + c) / length * 100) if length > 0 else 0.0
    # GC excluindo Ns (se houver apenas N, denom será 0)
    denom_excluding_n = a + t + c + g
    gc_excluding_n = ((g + c) / denom_excluding_n * 100) if denom_excluding_n > 0 else None
    counts = {"A": a, "T": t, "C": c, "G": g, "N": n, "length": length}
    return counts, gc_including_n, gc_excluding_n

# --- inicialização do DB (quando o app inicia) ---
conn = init_db(DB_PATH)                         # cria/abre conexão com o DB

# --- interface Streamlit ---
st.set_page_config(page_title="GC Counter & SQLite Demo", layout="centered")

st.title("🧬 GC Counter — Streamlit + SQLite")
st.markdown(
    "Cole uma sequência de DNA (A, C, G, T, N). O app calcula as contagens, o GC% "
    "(incluindo e excluindo Ns), plota um gráfico de frequência e salva os resultados no SQLite."
)

# área para entrada de sequência
raw_seq = st.text_area("Sequência de DNA", height=150,
                       placeholder="Ex: ATGCGATNNGGCTA...")

# botão para limpar a área (UI)
if st.button("Limpar entrada"):
    st.experimental_rerun()                      # recarrega a página (simpler way to clear)

# opção para inserir um exemplo rápido
if st.button("Usar sequência de exemplo"):
    st.experimental_set_query_params()           # apenas para comportamento previsível
    raw_seq = "ATGCGATNNGGCTAATCG"               # sobrescreve localmente (não altera a text_area visível)
    # Observação: atualizar o widget programaticamente é limitado; pedimos ao usuário colar

# quando o usuário clicar em Processar
if st.button("Processar e Salvar"):
    seq = sanitize_sequence(raw_seq)             # limpa (espaços, uppercase)
    is_valid, invalid_chars = validate_sequence(seq)  # valida caracteres
    if not seq:
        st.error("Sequência vazia — insira uma sequência de DNA.")
    elif not is_valid:
        st.error(f"Caracteres inválidos detectados: {invalid_chars}. Use apenas A, C, G, T, N.")
    else:
        counts, gc_inc, gc_exc = compute_counts_and_gc(seq)  # computa contagens e GC
        # insere no banco
        try:
            new_id = insert_sequence(conn, seq, counts, gc_inc, gc_exc)
            st.success(f"Sequência salva com id = {new_id}. Comprimento = {counts['length']} bases.")
        except Exception as e:
            st.error(f"Erro ao salvar no banco: {e}")

        # mostra resumo rápido
        st.subheader("Resumo da sequência")
        st.write(f"Length: {counts['length']} bases")
        st.write(f"A: {counts['A']}, T: {counts['T']}, C: {counts['C']}, G: {counts['G']}, N: {counts['N']}")
        st.write(f"GC% (incluindo N): {gc_inc:.2f}%")
        if gc_exc is not None:
            st.write(f"GC% (excluindo N): {gc_exc:.2f}%")
        else:
            st.write("GC% (excluindo N): não disponível (somente N na sequência)")

        # gráfico de barras com matplotlib
        fig, ax = plt.subplots(figsize=(6, 4))
        bases = ["A", "T", "C", "G", "N"]
        values = [counts[b] for b in bases]
        ax.bar(bases, values)                        # cria barras
        ax.set_xlabel("Base")
        ax.set_ylabel("Contagem")
        ax.set_title("Frequência de bases")
        for i, v in enumerate(values):
            ax.text(i, v + 0.1, str(v), ha='center')  # anota valores acima das barras
        st.pyplot(fig)                               # exibe o gráfico no Streamlit

# mostra últimas entradas salvas
st.header("Últimas sequências salvas (SQLite)")
df = fetch_all(conn, limit=200)
if df.empty:
    st.info("Nenhum registro no banco ainda.")
else:
    # exibir tabela reduzida (datas, id, comprimento, GC)
    st.dataframe(df[["id", "length", "a_count", "t_count", "c_count", "g_count", "n_count", "gc_including_n", "gc_excluding_n", "created_at"]])

    # botão para exportar como CSV
    csv = df.to_csv(index=False)
    st.download_button("Exportar CSV", data=csv, file_name="sequences_export.csv", mime="text/csv")

# instruções rápidas (ajuda)
st.markdown("""
**Observações técnicas**
- O cálculo `gc_including_n` usa o comprimento total (inclui Ns).  
- O cálculo `gc_excluding_n` ignora Ns (útil quando existem bases ambíguas).  
- O banco SQLite fica em `data/sequences.db`. Você pode abrir com `DB Browser for SQLite` ou `sqlite3`.
""")



                                 
