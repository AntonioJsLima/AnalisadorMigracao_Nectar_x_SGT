import os
import time
from datetime import datetime
import pandas as pd
from pathlib import Path
from config.settings import BI_FATO_CONCILIACAO, BI_DIM_HISTORICO

def safe_to_csv(df, filepath, sep=";", encoding="utf-8", max_retries=5, delay_seconds=2):
    """
    Grava o DataFrame em CSV com tentativas (retry) e proteção contra
    bloqueios de arquivo do OneDrive for Business ou do Power BI.
    """
    path = Path(filepath)

    for attempt in range(1, max_retries + 1):
        try:
            # Tenta gravação direta
            df.to_csv(path, sep=sep, index=False, encoding=encoding)
            return True
        except (PermissionError, OSError) as e:
            if attempt == max_retries:
                # Se o arquivo estiver aberto no Excel ou em sincronização contínua,
                # grava arquivo com timestamp para não perder dados da auditoria
                timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                fallback_path = path.parent / f"{path.stem}_{timestamp_str}{path.suffix}"
                try:
                    df.to_csv(fallback_path, sep=sep, index=False, encoding=encoding)
                    print(f"[AVISO ONEDRIVE/EXCEL] Arquivo '{path.name}' bloqueado por sincronização/leitura. Salvo em: {fallback_path.name}")
                    return False
                except Exception as ex:
                    print(f"[ERRO] Falha ao gravar fallback: {ex}")
                    return False
            time.sleep(delay_seconds)
    return False

def export_for_powerbi(merged_df, df_hist):
    print("[EXPORTER] Exportando bases consolidadas para Power BI (.csv)...")
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 1. Tabela Fato: fato_conciliacao_propostas.csv
    fato_df = pd.DataFrame({
        "cod_proposta": merged_df["CodProposta_Formatado"],
        "razao_social": merged_df["razao_social"],
        "unidade_executora": merged_df["unidade_executora"],
        "grupo_vendas": merged_df["grupo_vendas"],
        "data_aceite_nectar": merged_df["data_aceite_nectar"],
        "qtd_itens_nectar": merged_df["qtd_itens_nectar"],
        "valor_total_nectar": merged_df["valor_total_nectar"],
        "qtd_atend_sgt": merged_df["qtd_atend_sgt"],
        "qtd_migracao_sgt": merged_df["qtd_migracao_sgt"],
        "qtd_atend_cancelado_sgt": merged_df["qtd_atend_cancelado_sgt"],
        "valor_sgt_total": merged_df["valor_sgt_total"],
        "valor_sgt_financeiro": merged_df["valor_sgt_financeiro"],
        "valor_sgt_economico": merged_df["valor_sgt_economico"],
        "valor_sgt_soma_fin_econ": merged_df["valor_sgt_soma_fin_econ"],
        "delta_valor": merged_df["delta_valor"],
        "status_auditoria": merged_df["status_auditoria"],
        "status_vida": merged_df["status_vida"],
        "em_carencia": merged_df["em_carencia"],
        "status_atendimentos_sgt": merged_df["status_sgt"],
        "data_auditoria": now_str
    })
    safe_to_csv(fato_df, BI_FATO_CONCILIACAO)
    print(f"[EXPORTER] Fato gerada: {BI_FATO_CONCILIACAO.name} ({len(fato_df)} registros)")

    # 2. Tabela Dimensão/Log Histórico: dim_inconsistencias_historico.csv
    dim_df = df_hist.copy()
    safe_to_csv(dim_df, BI_DIM_HISTORICO)
    print(f"[EXPORTER] Dimensão Histórico/MTTR gerada: {BI_DIM_HISTORICO.name} ({len(dim_df)} ocorrências)")

    return BI_FATO_CONCILIACAO, BI_DIM_HISTORICO
