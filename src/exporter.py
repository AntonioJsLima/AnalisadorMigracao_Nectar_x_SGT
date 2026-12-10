import os
import time
from datetime import datetime
import pandas as pd
from pathlib import Path
from config.settings import (
    BI_FATO_CONCILIACAO,
    BI_DIM_HISTORICO,
    BI_FATO_HISTORICO_EXECUCOES,
)

def safe_to_csv(
    df,
    filepath,
    sep=";",
    encoding="utf-8",
    max_retries=5,
    delay_seconds=2,
    float_format=None,
):
    """
    Grava o DataFrame em CSV com tentativas (retry) e proteção contra
    bloqueios de arquivo do OneDrive for Business ou do Power BI.
    """
    path = Path(filepath)

    for attempt in range(1, max_retries + 1):
        try:
            # Tenta gravação direta
            df.to_csv(
                path, sep=sep, index=False, encoding=encoding,
                float_format=float_format,
            )
            return True
        except (PermissionError, OSError) as e:
            if attempt == max_retries:
                # Se o arquivo estiver aberto no Excel ou em sincronização contínua,
                # grava arquivo com timestamp para não perder dados da auditoria
                timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                fallback_path = path.parent / f"{path.stem}_{timestamp_str}{path.suffix}"
                try:
                    df.to_csv(
                        fallback_path, sep=sep, index=False, encoding=encoding,
                        float_format=float_format,
                    )
                    print(f"[AVISO ONEDRIVE/EXCEL] Arquivo '{path.name}' bloqueado por sincronização/leitura. Salvo em: {fallback_path.name}")
                    return False
                except Exception as ex:
                    print(f"[ERRO] Falha ao gravar fallback: {ex}")
                    return False
            time.sleep(delay_seconds)
    return False


HISTORICO_EXECUCOES_COLUNAS = [
    "data_execucao",
    "total_propostas_auditadas",
    "total_conciliadas_ok",
    "total_falhas_ativas",
    "taxa_sucesso",
]


def _linha_historico_execucao(data_execucao, total_auditadas, total_ok, falhas_ativas):
    taxa_sucesso = total_ok / total_auditadas if total_auditadas else None
    return {
        "data_execucao": data_execucao,
        "total_propostas_auditadas": total_auditadas,
        "total_conciliadas_ok": total_ok,
        "total_falhas_ativas": falhas_ativas,
        "taxa_sucesso": taxa_sucesso,
    }


def upsert_historico_execucoes(fato_df, dim_df):
    """Preserva os marcos anteriores e atualiza o resumo da execução de hoje."""
    if BI_FATO_HISTORICO_EXECUCOES.exists():
        try:
            historico = pd.read_csv(
                BI_FATO_HISTORICO_EXECUCOES, sep=";", encoding="utf-8-sig"
            )
            historico = historico.reindex(columns=HISTORICO_EXECUCOES_COLUNAS)
        except (pd.errors.EmptyDataError, pd.errors.ParserError):
            historico = pd.DataFrame(columns=HISTORICO_EXECUCOES_COLUNAS)
    else:
        # Marcos validados a partir das bases atuais, já sem o serviço excluído.
        historico = pd.DataFrame(
            [
                _linha_historico_execucao("2026-12-04", 2191, 2142, 49),
                _linha_historico_execucao("2026-12-07", 2195, 2154, 41),
            ],
            columns=HISTORICO_EXECUCOES_COLUNAS,
        )

    hoje = datetime.now().strftime("%Y-%m-%d")
    total_auditadas = int(len(fato_df))
    status = fato_df["status_auditoria"].astype(str).str.strip()
    total_ok = int(status.isin(["CONCILIADA_OK", "SGT_MAIOR_ADITIVO"]).sum())

    if "status_vida" in dim_df.columns:
        status_vida = dim_df["status_vida"].astype(str).str.strip().str.upper()
        falhas_ativas = int(
            status_vida.isin(["PENDENTE_CARENCIA", "FALHA_NOTIFICADA"]).sum()
        )
    else:
        falhas_ativas = 0

    historico = historico[historico["data_execucao"].astype(str) != hoje]
    nova_linha = pd.DataFrame(
        [_linha_historico_execucao(hoje, total_auditadas, total_ok, falhas_ativas)],
        columns=HISTORICO_EXECUCOES_COLUNAS,
    )
    historico = pd.concat([historico, nova_linha], ignore_index=True)
    historico["data_execucao"] = pd.to_datetime(
        historico["data_execucao"], errors="coerce"
    )
    historico = historico.dropna(subset=["data_execucao"]).sort_values("data_execucao")
    historico["data_execucao"] = historico["data_execucao"].dt.strftime("%Y-%m-%d")
    historico = historico[HISTORICO_EXECUCOES_COLUNAS]

    saved = safe_to_csv(
        historico,
        BI_FATO_HISTORICO_EXECUCOES,
        encoding="utf-8-sig",
        float_format="%.6f",
    )
    if saved:
        print(
            f"[EXPORTER] Histórico de execuções atualizado: "
            f"{BI_FATO_HISTORICO_EXECUCOES.name} ({len(historico)} datas)"
        )
    return BI_FATO_HISTORICO_EXECUCOES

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
        "status_atendimentos_sgt": merged_df["status_sgt"],
        "data_auditoria": now_str
    })
    safe_to_csv(fato_df, BI_FATO_CONCILIACAO)
    print(f"[EXPORTER] Fato gerada: {BI_FATO_CONCILIACAO.name} ({len(fato_df)} registros)")

    # 2. Tabela Dimensão/Log Histórico: dim_inconsistencias_historico.csv
    dim_df = df_hist.copy()
    safe_to_csv(dim_df, BI_DIM_HISTORICO)
    print(f"[EXPORTER] Dimensão Histórico/MTTR gerada: {BI_DIM_HISTORICO.name} ({len(dim_df)} ocorrências)")

    # 3. Fato diária para tendência no Power BI.
    upsert_historico_execucoes(fato_df, dim_df)

    return BI_FATO_CONCILIACAO, BI_DIM_HISTORICO
