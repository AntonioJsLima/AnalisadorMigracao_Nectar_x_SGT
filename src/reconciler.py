import pandas as pd
from config.settings import STATUS_DESCARTADOS_SGT, TOLERANCIA_VALOR
from src.extractors import format_proposal_code, parse_currency


def reconcile(df_nectar, df_sgt):
    print("[RECONCILE] Iniciando motor de conciliação...")

    nectar = df_nectar.copy()
    sgt = df_sgt.copy()
    status = sgt.get("Status_Normalizado", sgt.get("AtendimentoStatus", pd.Series("", index=sgt.index)))
    status = status.fillna("").astype(str).str.strip().str.lower()

    if "Eh_Atendimento_Ativo" not in sgt.columns:
        sgt["Eh_Atendimento_Ativo"] = ~status.isin(STATUS_DESCARTADOS_SGT)
    if "Eh_Evidencia_Migracao" not in sgt.columns:
        sgt["Eh_Evidencia_Migracao"] = status != "recusado"
    if "Eh_Atendimento_Cancelado" not in sgt.columns:
        sgt["Eh_Atendimento_Cancelado"] = status == "cancelado"

    # 1. Agregação Nectar por proposta, usando código normalizado no cruzamento.
    nectar_agg = nectar.groupby("CodProposta_Limpo").agg(
        valor_total_nectar=("Valor_Venda_Num", "sum"),
        qtd_itens_nectar=("Valor_Venda_Num", "count"),
        razao_social=("Razão Social", "first") if "Razão Social" in nectar.columns else ("cliente", "first"),
        unidade_executora=("unidadeexecutora", "first") if "unidadeexecutora" in nectar.columns else ("Unidade", "first"),
        tipo_servico=("tipo_servico", lambda s: ", ".join(sorted(set(str(x) for x in s if pd.notna(x))))) if "tipo_servico" in nectar.columns else ("tipo_servico", "first"),
        grupo_vendas=("GRUPO DE VENDAS", "first") if "GRUPO DE VENDAS" in nectar.columns else ("grupo_vendas", "first"),
        data_aceite_nectar=("dataaceite", "first") if "dataaceite" in nectar.columns else ("data_aceite", "first"),
    ).reset_index()
    nectar_agg["CodProposta_Formatado"] = nectar_agg["CodProposta_Limpo"].apply(format_proposal_code)

    # Valores ativos continuam excluindo cancelados e recusados.
    if "NmrReceitaEstimada" in sgt.columns:
        raw_estimativa = sgt["NmrReceitaEstimada"]
        sgt["NmrReceitaEstimada_Num"] = raw_estimativa.apply(parse_currency)
        sgt["NmrReceitaEstimada_Preenchida"] = (
            raw_estimativa.notna() & raw_estimativa.astype(str).str.strip().ne("")
        )
    else:
        sgt["NmrReceitaEstimada_Num"] = 0.0
        sgt["NmrReceitaEstimada_Preenchida"] = False

    sgt_active = sgt[sgt["Eh_Atendimento_Ativo"]].copy()
    if not sgt_active.empty:
        active_agg = sgt_active.groupby("DescProposta_Limpo").agg(
            valor_sgt_total=("Valor_Num", "sum"),
            valor_sgt_receita_estimada=("NmrReceitaEstimada_Num", "sum"),
            qtd_receita_estimada_sgt=("NmrReceitaEstimada_Preenchida", "sum"),
            qtd_atend_sgt=("Valor_Num", "count"),
            valor_sgt_financeiro=("VlrFinanceiro_Num", "sum"),
            valor_sgt_economico=("VlrEconomico_Num", "sum"),
        ).reset_index()
    else:
        active_agg = pd.DataFrame(columns=[
            "DescProposta_Limpo", "valor_sgt_total", "valor_sgt_receita_estimada",
            "qtd_receita_estimada_sgt", "qtd_atend_sgt",
            "valor_sgt_financeiro", "valor_sgt_economico",
        ])

    # Ativos e cancelados contam como evidência de migração; recusados não.
    sgt_evidence = sgt[sgt["Eh_Evidencia_Migracao"]].copy()
    if not sgt_evidence.empty:
        status_col = "AtendimentoStatus" if "AtendimentoStatus" in sgt_evidence.columns else "Status_Normalizado"
        evidence_agg = sgt_evidence.groupby("DescProposta_Limpo").agg(
            qtd_migracao_sgt=("DescProposta_Limpo", "size"),
            qtd_atend_cancelado_sgt=("Eh_Atendimento_Cancelado", "sum"),
            unidade_sgt=("Unidade", "first") if "Unidade" in sgt_evidence.columns else ("unidade", "first"),
            status_sgt=(status_col, lambda s: ", ".join(sorted(set(str(x) for x in s if pd.notna(x))))),
        ).reset_index()
    else:
        evidence_agg = pd.DataFrame(columns=[
            "DescProposta_Limpo", "qtd_migracao_sgt", "qtd_atend_cancelado_sgt", "unidade_sgt", "status_sgt",
        ])

    sgt_agg = evidence_agg.merge(active_agg, on="DescProposta_Limpo", how="left")
    for col in ("valor_sgt_total", "valor_sgt_receita_estimada", "qtd_receita_estimada_sgt",
                "qtd_atend_sgt", "valor_sgt_financeiro", "valor_sgt_economico"):
        sgt_agg[col] = sgt_agg[col].fillna(0)
    for col in (
        "qtd_atend_sgt", "qtd_receita_estimada_sgt", "qtd_migracao_sgt", "qtd_atend_cancelado_sgt"
    ):
        sgt_agg[col] = sgt_agg[col].astype(int)
    sgt_agg["valor_sgt_soma_fin_econ"] = sgt_agg["valor_sgt_financeiro"] + sgt_agg["valor_sgt_economico"]

    # 2. População auditada: propostas ganhas do Nectar.
    merged = pd.merge(
        nectar_agg,
        sgt_agg,
        left_on="CodProposta_Limpo",
        right_on="DescProposta_Limpo",
        how="left",
    )
    for col in (
        "qtd_atend_sgt", "qtd_migracao_sgt", "qtd_atend_cancelado_sgt",
        "valor_sgt_total", "valor_sgt_receita_estimada", "qtd_receita_estimada_sgt",
        "valor_sgt_financeiro", "valor_sgt_economico", "valor_sgt_soma_fin_econ",
    ):
        merged[col] = merged[col].fillna(0)
    for col in (
        "qtd_atend_sgt", "qtd_receita_estimada_sgt", "qtd_migracao_sgt", "qtd_atend_cancelado_sgt"
    ):
        merged[col] = merged[col].astype(int)
    merged["status_sgt"] = merged["status_sgt"].fillna("NAO_LOCALIZADO")

    # 3. Classificação. Cancelados cobrem itens migrados, mas não geram valor ativo.
    status_list = []
    divergencia_flag_list = []
    alarme_critico_list = []
    delta_list = []

    for _, row in merged.iterrows():
        v_nectar = round(row["valor_total_nectar"], 2)
        v_sgt = round(row["valor_sgt_total"], 2)
        v_fin = round(row["valor_sgt_financeiro"], 2)
        v_eco = round(row["valor_sgt_economico"], 2)
        v_soma = round(row["valor_sgt_soma_fin_econ"], 2)
        v_receita_estimada = round(row["valor_sgt_receita_estimada"], 2)
        qtd_receita_estimada_sgt = int(row["qtd_receita_estimada_sgt"])
        qtd_atend_sgt = int(row["qtd_atend_sgt"])
        qtd_nectar = int(row["qtd_itens_nectar"])
        qtd_migracao_sgt = int(row["qtd_migracao_sgt"])
        qtd_cancelados = int(row["qtd_atend_cancelado_sgt"])
        delta_list.append(round(v_nectar - v_sgt, 2))

        if qtd_migracao_sgt == 0:
            status_list.append("FALTA_NO_SGT")
            divergencia_flag_list.append(True)
            alarme_critico_list.append(True)
            continue

        if qtd_cancelados > 0:
            if qtd_nectar > qtd_migracao_sgt:
                status_list.append("MIGRACAO_PARCIAL")
                divergencia_flag_list.append(True)
                alarme_critico_list.append(True)
            else:
                # At proposal level, matching canceled records suppress all
                # value-based classifications; active amounts remain visible.
                status_list.append("CONCILIADA_OK")
                divergencia_flag_list.append(False)
                alarme_critico_list.append(False)
            continue

        bate_valor = abs(v_nectar - v_sgt) <= TOLERANCIA_VALOR
        bate_fin = abs(v_nectar - v_fin) <= TOLERANCIA_VALOR
        bate_eco = abs(v_nectar - v_eco) <= TOLERANCIA_VALOR
        bate_soma = abs(v_nectar - v_soma) <= TOLERANCIA_VALOR
        bate_receita_estimada = (
            qtd_atend_sgt > 0
            and qtd_receita_estimada_sgt == qtd_atend_sgt
            and abs(v_nectar - v_receita_estimada) <= TOLERANCIA_VALOR
            and not (qtd_nectar > qtd_migracao_sgt and v_nectar > v_sgt)
        )
        if bate_valor or bate_fin or bate_eco or bate_soma or bate_receita_estimada:
            status_list.append("CONCILIADA_OK")
            divergencia_flag_list.append(False)
            alarme_critico_list.append(False)
            continue

        if qtd_nectar > qtd_migracao_sgt and v_nectar > v_sgt:
            status_list.append("MIGRACAO_PARCIAL")
            divergencia_flag_list.append(True)
            alarme_critico_list.append(True)
            continue

        if v_sgt > (v_nectar + TOLERANCIA_VALOR):
            status_list.append("SGT_MAIOR_ADITIVO")
            divergencia_flag_list.append(True)
            alarme_critico_list.append(False)
            continue

        status_list.append("DIVERGENCIA_VALOR")
        divergencia_flag_list.append(True)
        alarme_critico_list.append(True)

    merged["status_auditoria"] = status_list
    merged["possui_divergencia"] = divergencia_flag_list
    merged["eh_alarme_critico"] = alarme_critico_list
    merged["delta_valor"] = delta_list

    resumo = merged["status_auditoria"].value_counts().to_dict()
    print(f"[RECONCILE] Conciliação concluída. Resumo: {resumo}")
    return merged
