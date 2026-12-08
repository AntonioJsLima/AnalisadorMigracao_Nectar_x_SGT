import os
from datetime import datetime
import pandas as pd
from pathlib import Path
from config.settings import SERVICOS_EXCLUIDOS_HISTORICO, STATE_FILE
from src.extractors import clean_proposal_code, format_proposal_code, normalize_service_name

def format_dt(dt):
    if pd.isna(dt) or dt is None or dt == "":
        return ""
    if isinstance(dt, str):
        return dt
    return dt.strftime("%Y-%m-%d %H:%M:%S")

def parse_dt(dt_str):
    if pd.isna(dt_str) or not dt_str or str(dt_str).strip() == "":
        return None
    try:
        return pd.to_datetime(dt_str)
    except Exception:
        return None

def load_or_create_history():
    columns = [
        "cod_proposta", "razao_social", "unidade_executora", "tipo_servico", "tipo_falha",
        "valor_total_nectar", "valor_total_sgt", "delta_valor",
        "status_vida", "primeira_deteccao", "ultimo_check",
        "data_notificacao", "data_resolucao", "mttr_horas", "sla_cumprido", "data_aceite_nectar"
    ]
    if STATE_FILE.exists():
        try:
            df_hist = pd.read_csv(STATE_FILE, sep=";", encoding="utf-8", dtype=str)
        except UnicodeDecodeError:
            df_hist = pd.read_csv(STATE_FILE, sep=";", encoding="latin1", dtype=str)
        for col in columns:
            if col not in df_hist.columns:
                df_hist[col] = ""
        # Limpa nulos
        df_hist.fillna("", inplace=True)
        return df_hist
    else:
        return pd.DataFrame(columns=columns)

def update_lifecycle_and_state(merged_df, propostas_excluidas=None):
    print("[STATE] Processando máquina de estados sem período de carência...")
    now = datetime.now()
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")

    df_hist = load_or_create_history()
    if not df_hist.empty and "tipo_servico" in df_hist.columns:
        excluded_service_names = {
            normalize_service_name(service)
            for service in SERVICOS_EXCLUIDOS_HISTORICO
        }
        excluded_service_rows = df_hist["tipo_servico"].apply(normalize_service_name).isin(
            excluded_service_names
        )
        removed_count = int(excluded_service_rows.sum())
        if removed_count:
            df_hist = df_hist.loc[~excluded_service_rows].copy().reset_index(drop=True)
            print(
                "[STATE] Removidos do histórico os registros do serviço fora de escopo: "
                f"{removed_count}."
            )
    novas_falhas = []
    novas_deteccoes = set()

    # Dicionário do histórico para busca rápida
    hist_dict = {}
    if not df_hist.empty:
        for idx, row in df_hist.iterrows():
            normalized_code = clean_proposal_code(row["cod_proposta"])
            if normalized_code:
                hist_dict[normalized_code] = idx

    status_vida_consolidado = []
    codigos_abertos_antes = {
        cod for cod, idx in hist_dict.items()
        if str(df_hist.at[idx, "status_vida"]).strip()
        in {"PENDENTE_CARENCIA", "FALHA_NOTIFICADA"}
    }

    for _, row in merged_df.iterrows():
        cod = str(row["CodProposta_Limpo"]).strip()
        cod_exibicao = row.get("CodProposta_Formatado", format_proposal_code(cod))
        status_auditoria = str(row["status_auditoria"])
        eh_critico = bool(row["eh_alarme_critico"])
        v_nectar = float(row["valor_total_nectar"])
        v_sgt = float(row["valor_sgt_total"])
        delta = float(row["delta_valor"])
        razao = str(row["razao_social"])
        unidade = str(row["unidade_executora"])
        tipo_servico = str(row["tipo_servico"]) if "tipo_servico" in row and pd.notna(row["tipo_servico"]) else "STI"
        data_aceite_nectar = format_dt(row.get("data_aceite_nectar", ""))

        if cod in hist_dict and data_aceite_nectar:
            df_hist.at[hist_dict[cod], "data_aceite_nectar"] = data_aceite_nectar

        if eh_critico:
            if cod in hist_dict:
                idx = hist_dict[cod]
                status_atual_vida = str(df_hist.at[idx, "status_vida"]).strip()

                if status_atual_vida == "RESOLVIDA":
                    # Reincidência
                    novas_deteccoes.add(cod)
                    df_hist.at[idx, "status_vida"] = "FALHA_NOTIFICADA"
                    df_hist.at[idx, "cod_proposta"] = cod_exibicao
                    df_hist.at[idx, "tipo_falha"] = status_auditoria
                    df_hist.at[idx, "tipo_servico"] = tipo_servico
                    df_hist.at[idx, "primeira_deteccao"] = now_str
                    df_hist.at[idx, "ultimo_check"] = now_str
                    df_hist.at[idx, "data_notificacao"] = now_str
                    df_hist.at[idx, "data_resolucao"] = ""
                    df_hist.at[idx, "mttr_horas"] = ""
                    df_hist.at[idx, "sla_cumprido"] = ""
                    novas_falhas.append({
                        "cod_proposta": cod_exibicao,
                        "razao_social": razao,
                        "unidade_executora": unidade,
                        "tipo_servico": tipo_servico,
                        "data_aceite_nectar": data_aceite_nectar,
                        "tipo_falha": status_auditoria,
                        "valor_nectar": v_nectar,
                        "valor_sgt": v_sgt,
                        "qtd_atend_sgt": int(row.get("qtd_atend_sgt", 0)),
                        "delta_valor": delta,
                        "primeira_deteccao": now_str,
                        "horas_represada": 0.0
                    })
                    status_vida_consolidado.append("FALHA_NOTIFICADA")

                elif status_atual_vida == "PENDENTE_CARENCIA":
                    dt_primeira = parse_dt(df_hist.at[idx, "primeira_deteccao"])
                    df_hist.at[idx, "ultimo_check"] = now_str
                    df_hist.at[idx, "cod_proposta"] = cod_exibicao
                    df_hist.at[idx, "tipo_falha"] = status_auditoria
                    df_hist.at[idx, "tipo_servico"] = tipo_servico
                    df_hist.at[idx, "valor_total_nectar"] = str(v_nectar)
                    df_hist.at[idx, "valor_total_sgt"] = str(v_sgt)
                    df_hist.at[idx, "delta_valor"] = str(delta)

                    # Converte registros legados pendentes e os notifica agora.
                    df_hist.at[idx, "status_vida"] = "FALHA_NOTIFICADA"
                    df_hist.at[idx, "data_notificacao"] = now_str
                    horas_passadas = (now - dt_primeira).total_seconds() / 3600.0 if dt_primeira else 0.0
                    novas_deteccoes.add(cod)
                    novas_falhas.append({
                        "cod_proposta": cod_exibicao,
                        "razao_social": razao,
                        "unidade_executora": unidade,
                        "tipo_servico": tipo_servico,
                        "data_aceite_nectar": data_aceite_nectar,
                        "tipo_falha": status_auditoria,
                        "valor_nectar": v_nectar,
                        "valor_sgt": v_sgt,
                        "qtd_atend_sgt": int(row.get("qtd_atend_sgt", 0)),
                        "delta_valor": delta,
                        "primeira_deteccao": format_dt(dt_primeira) if dt_primeira else now_str,
                        "horas_represada": round(horas_passadas, 1)
                    })
                    status_vida_consolidado.append("FALHA_NOTIFICADA")

                elif status_atual_vida == "FALHA_NOTIFICADA":
                    df_hist.at[idx, "ultimo_check"] = now_str
                    df_hist.at[idx, "cod_proposta"] = cod_exibicao
                    df_hist.at[idx, "tipo_falha"] = status_auditoria
                    df_hist.at[idx, "tipo_servico"] = tipo_servico
                    df_hist.at[idx, "valor_total_nectar"] = str(v_nectar)
                    df_hist.at[idx, "valor_total_sgt"] = str(v_sgt)
                    df_hist.at[idx, "delta_valor"] = str(delta)
                    status_vida_consolidado.append("FALHA_NOTIFICADA")

            else:
                # Novo registro de falha detectada
                novas_deteccoes.add(cod)
                status_vida_inicial = "FALHA_NOTIFICADA"
                data_notif_inicial = now_str
                status_vida_consolidado.append("FALHA_NOTIFICADA")

                novo_registro = {
                    "cod_proposta": cod_exibicao,
                    "razao_social": razao,
                    "unidade_executora": unidade,
                    "tipo_servico": tipo_servico,
                    "data_aceite_nectar": data_aceite_nectar,
                    "tipo_falha": status_auditoria,
                    "valor_total_nectar": str(v_nectar),
                    "valor_total_sgt": str(v_sgt),
                    "delta_valor": str(delta),
                    "status_vida": status_vida_inicial,
                    "primeira_deteccao": now_str,
                    "ultimo_check": now_str,
                    "data_notificacao": data_notif_inicial,
                    "data_resolucao": "",
                    "mttr_horas": "",
                    "sla_cumprido": ""
                }
                df_hist = pd.concat([df_hist, pd.DataFrame([novo_registro])], ignore_index=True)
                hist_dict[cod] = len(df_hist) - 1
                novas_falhas.append({
                    "cod_proposta": cod_exibicao,
                    "razao_social": razao,
                    "unidade_executora": unidade,
                    "tipo_servico": tipo_servico,
                    "data_aceite_nectar": data_aceite_nectar,
                    "tipo_falha": status_auditoria,
                    "valor_nectar": v_nectar,
                    "valor_sgt": v_sgt,
                    "qtd_atend_sgt": int(row.get("qtd_atend_sgt", 0)),
                    "delta_valor": delta,
                    "primeira_deteccao": now_str,
                    "horas_represada": 0.0
                })

        else:
            status_vida_consolidado.append("INTEGRADA_OK")

            if cod in hist_dict:
                idx = hist_dict[cod]
                status_atual_vida = str(df_hist.at[idx, "status_vida"]).strip()
                if status_atual_vida in ["PENDENTE_CARENCIA", "FALHA_NOTIFICADA"]:
                    dt_notif = parse_dt(df_hist.at[idx, "data_notificacao"])
                    dt_prim = parse_dt(df_hist.at[idx, "primeira_deteccao"])

                    ref_inicio = dt_notif if dt_notif else dt_prim
                    mttr = round((now - ref_inicio).total_seconds() / 3600.0, 2) if ref_inicio else 0.0

                    df_hist.at[idx, "status_vida"] = "RESOLVIDA"
                    df_hist.at[idx, "cod_proposta"] = cod_exibicao
                    df_hist.at[idx, "data_resolucao"] = now_str
                    df_hist.at[idx, "ultimo_check"] = now_str
                    df_hist.at[idx, "mttr_horas"] = str(mttr)
                    df_hist.at[idx, "sla_cumprido"] = "Sim" if mttr <= 48.0 else "Não"
                    print(f"[STATE] Proposta {cod} resolvida! MTTR: {mttr} horas.")

    from src.exporter import safe_to_csv
    safe_to_csv(df_hist, STATE_FILE)
    print(f"[STATE] Histórico persistido em: {STATE_FILE.name}")

    # Monta a lista de propostas ainda abertas para enviar no JSON do alerta.
    # Exclui propostas fora da população auditada e remove códigos duplicados.
    excluded_codes = {clean_proposal_code(code) for code in (propostas_excluidas or set())}
    excluded_codes.discard("")
    status_abertos = df_hist["status_vida"].astype(str).str.strip().isin(
        ["PENDENTE_CARENCIA", "FALHA_NOTIFICADA"]
    )
    hist_codes = df_hist["cod_proposta"].apply(clean_proposal_code)
    mask_pendentes = status_abertos & hist_codes.ne("") & ~hist_codes.isin(excluded_codes)
    novos_codigos = {clean_proposal_code(f.get("cod_proposta", "")) for f in novas_falhas}
    codigos_anteriores = codigos_abertos_antes - novos_codigos
    mask_pendentes &= hist_codes.isin(codigos_anteriores)
    df_pendentes = df_hist.loc[mask_pendentes].copy()
    df_pendentes["_cod_normalizado"] = hist_codes.loc[mask_pendentes]
    df_pendentes.drop_duplicates(subset=["_cod_normalizado"], keep="last", inplace=True)

    falhas_anteriores_abertas = []
    for _, hist_row in df_pendentes.iterrows():
        falhas_anteriores_abertas.append({
            "cod_proposta": format_proposal_code(hist_row.get("cod_proposta", "")),
            "razao_social": str(hist_row.get("razao_social", "")),
            "unidade_executora": str(hist_row.get("unidade_executora", "")),
            "tipo_servico": str(hist_row.get("tipo_servico", "")),
            "data_aceite_nectar": str(hist_row.get("data_aceite_nectar", "")),
            "tipo_falha": str(hist_row.get("tipo_falha", "")),
            "primeira_deteccao": str(hist_row.get("primeira_deteccao", "")),
        })
    qtd_falhas_anteriores = len(falhas_anteriores_abertas)

    # Propostas fora da população de conciliação também não devem aparecer no
    # BI como erros antigos. Mantemos o histórico persistido sem apagá-lo.
    if excluded_codes and not df_hist.empty:
        df_hist_bi = df_hist.loc[~hist_codes.isin(excluded_codes)].copy()
    else:
        df_hist_bi = df_hist

    merged_df["status_vida"] = status_vida_consolidado

    resumo_execucao = {
        "qtd_novas_deteccoes": len(novas_deteccoes),
        "qtd_falhas_anteriores_abertas": qtd_falhas_anteriores,
        "falhas_anteriores_abertas": falhas_anteriores_abertas,
    }
    return merged_df, novas_falhas, df_hist_bi, resumo_execucao
