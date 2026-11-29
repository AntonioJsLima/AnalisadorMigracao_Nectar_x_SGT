import pandas as pd
import re

sgt_path = r"c:\Users\antonioneto.est\Downloads\Dados- De.Para\atendimentos.csv"

# Carrega SGT
try:
    df_sgt = pd.read_csv(sgt_path, sep=";", encoding="utf-8", low_memory=False)
except Exception:
    df_sgt = pd.read_csv(sgt_path, sep=";", encoding="latin1", low_memory=False)

df_sgt.columns = [c.strip() for c in df_sgt.columns]

# Códigos para investigar
cods_investigar = [
    "1161227/2026", "1248012/2025", "0555213/2026", "555213/2026",
    "0756487/2026", "756487/2026", "0858248/2026", "858248/2026",
    "1060099/2026", "1060790/2026", "1060842/2026", "1161085/2026",
    "1161091/2026", "1161132/2026", "1161255/2026", "1161277/2026",
    "1161373/2026", "1161376/2026", "1161393/2026"
]

print("=== COLUNAS DO SGT ===")
print(list(df_sgt.columns))

# Vamos ver como a coluna DescProposta armazena esses códigos
proposta_col = next((c for c in df_sgt.columns if c.lower() in ["descproposta", "proposta", "codproposta"]), None)
print(f"\nColuna de proposta no SGT: {proposta_col}")

# Filtra propostas pesquisadas
df_sgt['proposta_str'] = df_sgt[proposta_col].astype(str).str.strip()

for cod in ["1060099", "1060790", "1161227", "1248012", "555213", "756487", "858248"]:
    matches = df_sgt[df_sgt['proposta_str'].str.contains(cod, na=False, case=False)]
    print(f"\n---> Busca por '{cod}' no SGT: Encontradas {len(matches)} linhas")
    if not matches.empty:
        cols_show = [proposta_col, "AtendimentoStatus" if "AtendimentoStatus" in matches.columns else matches.columns[0]]
        for col_val in ["Valor", "VlrFinanceiro", "VlrEconomico"]:
            if col_val in matches.columns:
                cols_show.append(col_val)
        print(matches[cols_show].to_string())
