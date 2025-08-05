# Sistema de Análise de Variações Genéticas

## 📋 Arquivo requirements.txt
```
streamlit==1.28.0
pandas==2.0.3
sqlite3
```

## 🚀 Como executar o projeto

### 1. Instalação das dependências
```bash
pip install streamlit pandas
```

### 2. Executar a aplicação
```bash
streamlit run genetic_analysis.py
```

### 3. Acessar o sistema
- O Streamlit abrirá automaticamente no navegador
- URL padrão: http://localhost:8501

## 📁 Estrutura do Projeto
```
projeto_genetica/
│
├── genetic_analysis.py      # Código principal
├── requirements.txt         # Dependências
├── genetica.db             # Banco SQLite (criado automaticamente)
└── README.md               # Este arquivo
```

## 🧬 Exemplos de Sequências para Teste

### Sequência de Referência (Gene BRCA1 - fragmento):
```
ATGGATTTCCGTCTGAGGGTTGTAGTTTCGACGCAGGTGCGACTCCTGGCACAGCAAATGGCGAACCGCAGTGCAACAGAAACCTGGATATCCAAGCTGAA
```

### Sequência de Paciente (com algumas variações):
```
ATGGATTTCCGTCTGAGGGTTGTAGTTTCGACGCAGGTGCGACTCCTGGCACAGCAAATGGCGAACCGCAGTGCAACAGAAACCTGGATATCCAAGCTGAT
```

### Sequência com mais variações:
```
ATGGATTTCCGTCTGAGGGTTGTAGTTTCGACGCAGGTGCGACTCCTGGCACAGCAAATGGCGAACCGCAGTGCAACAGAAACCTGGATATCCAAGCTCAA
```

## 📊 Funcionalidades Implementadas

1. **Validação de Dados**: Verifica formato das sequências
2. **Análise Comparativa**: Compara nucleotídeo por nucleotídeo
3. **Banco de Dados**: Armazena pacientes e análises
4. **Interface Intuitiva**: Streamlit para facilitar o uso
5. **Histórico Completo**: Visualização de análises anteriores
6. **Estatísticas**: Métricas e gráficos dos resultados

## 🔬 Conceitos de Bioinformática Aplicados

- **Alinhamento de Sequências**: Comparação posição por posição
- **Polimorfismos**: Variações na sequência de DNA
- **Análise de Similaridade**: Percentual de identidade
- **Genética Médica**: Interpretação clínica dos resultados