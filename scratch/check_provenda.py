import sys
from pathlib import Path
import pandas as pd

sys.path.append(r"c:\Users\antonioneto.est\OneDrive - Sistema FIEG\Documentos\Sistema_De.Para")
from config.settings import get_source_paths

nectar_path, sgt_path = get_source_paths()
print(f"Lendo base Nectar de: {nectar_path}")

if nectar_path.suffix.lower() in [".xlsx", ".xls"]:
    df = pd.read_excel(nectar_path, sheet_name=0)
else:
    df = pd.read_csv(nectar_path, sep=",", encoding="utf-8")

cols = {c: c.strip() for c in df.columns}
df.rename(columns=cols, inplace=True)

proposta_col = next((c for c in df.columns if c.lower() in ["codproposta", "codigo_proposta"]), "CodProposta")
provenda_col = next((c for c in df.columns if c.lower() in ["provenda", "produto", "produto/serviço"]), "ProVenda")
valor_col = next((c for c in df.columns if c.lower() in ["valor venda", "valor_venda", "valor"]), "Valor Venda")

exemplos = [
    "0148837/2026", "0148840/2026", "0148842/2026", "0148873/2026",
    "0149041/2026", "0149104/2026", "0149144/2026", "0149309/2026",
    "0149517/2026", "0149555/2026", "0149598/2026", "0149642/2026",
    "0149661/2026", "0149721/2026", "0149766/2026"
]

df["Cod_Str"] = df[proposta_col].astype(str).str.strip()
df_ex = df[df["Cod_Str"].isin(exemplos)][["Cod_Str", provenda_col, valor_col]]
print(df_ex.to_string())

# Agora vamos verificar em TODAS as 457 propostas de MIGRACAO_PARCIAL quais são os produtos envolvidos!
fato = pd.read_csv(r"c:\Users\antonioneto.est\OneDrive - Sistema FIEG\Documentos\Sistema_De.Para\data\bi_output\fato_conciliacao_propostas.csv", sep=";", dtype=str)
mig_parcial_cods = set(fato[fato["status_auditoria"] == "MIGRACAO_PARCIAL"]["cod_proposta"].dropna().str.strip())

df_mig = df[df["Cod_Str"].isin(mig_parcial_cods)]
print("\n" + "="*70)
print(f"Total de linhas de produtos nas {len(mig_parcial_cods)} propostas de MIGRACAO_PARCIAL: {len(df_mig)}")
print("Contagem dos produtos (ProVenda) presentes nessas propostas:")
print(df_mig[provenda_col].value_counts().head(20))
