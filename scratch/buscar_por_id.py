import pandas as pd

sgt_path = r"c:\Users\antonioneto.est\Downloads\Dados- De.Para\atendimentos.csv"
try:
    df_sgt = pd.read_csv(sgt_path, sep=";", encoding="utf-8", low_memory=False)
except Exception:
    df_sgt = pd.read_csv(sgt_path, sep=";", encoding="latin1", low_memory=False)

df_sgt.columns = [c.strip() for c in df_sgt.columns]

# IDs de atendimento que aparecem nos prints do usuário:
# 1161227/2026: 848954, 847119, 847118
# 1248012/2025: 813699, 813698
# 555213/2026: 807431
# 756487/2026: 814514
# 858248/2026: 828883, 828882, 828881
# 1060099/2026: 848985
# 1060790/2026: 848962, 848961, 848960, 848959
# 1060842/2026: 848971
# 1161085/2026: 848976
# 1161091/2026: 848973, 848972
# 1161132/2026: 848975, 848974
# 1161255/2026: 848963
# 1161277/2026: 848956, 848955
# 1161373/2026: 848989
# 1161376/2026: 848990
# 1161393/2026: 848987, 848986

test_ids = [848954, 847119, 847118, 813699, 813698, 807431, 814514, 828883, 848985, 848962, 848971, 848976, 848973]

print(f"Total de linhas em atendimentos.csv: {len(df_sgt)}")
if "idAtendimento" in df_sgt.columns:
    df_sgt["idAtend_int"] = pd.to_numeric(df_sgt["idAtendimento"], errors="coerce")
    achados = df_sgt[df_sgt["idAtend_int"].isin(test_ids)]
    print(f"\nBusca por IDs de atendimento da tela do SGT: {len(achados)} encontrados de {len(test_ids)}!")
    if not achados.empty:
        print(achados[["idAtendimento", "DescProposta", "CodIntegracaoProposta", "cliente", "Valor", "VlrFinanceiro", "VlrEconomico", "AtendimentoStatus"]].to_string())
    else:
        print("Nenhum desses IDs de atendimento foi encontrado em atendimentos.csv!")
        print("Maior idAtendimento no CSV:", df_sgt["idAtend_int"].max())
        print("Menor idAtendimento no CSV:", df_sgt["idAtend_int"].min())
        print("Datas mais recentes no CSV:", df_sgt["DataAceitacao"].dropna().tail(10).tolist())
