import os
import re
import unicodedata
import pandas as pd
from pathlib import Path
from config.settings import (
    SERVICOS_EXCLUIDOS_HISTORICO,
    SERVICOS_STI_SET,
    STATUS_DESCARTADOS_SGT,
)

def clean_proposal_code(val):
    if pd.isna(val):
        return ""
    val_str = str(val).strip()
    # Remove sufixos .0 se for lido como float
    if val_str.endswith(".0"):
        val_str = val_str[:-2]
    val_str = val_str.strip()
    # Se contiver barra (ex: 0148765/2026 ou 148765/2026), padroniza
    if "/" in val_str:
        partes = val_str.split("/")
        num = partes[0].strip().lstrip("0")
        ano = partes[1].strip()
        return f"{num}/{ano}"
    # Se for apenas número
    return val_str.lstrip("0")


def format_proposal_code(val):
    """Formato de exibição: número com ao menos 7 dígitos e ano com 4."""
    cleaned = clean_proposal_code(val)
    if not cleaned:
        return ""
    if "/" in cleaned:
        numero, ano = cleaned.split("/", 1)
        return f"{numero.zfill(7)}/{ano.zfill(4)}"
    return cleaned.zfill(7)


def normalize_service_name(val):
    """Normaliza texto de serviço para comparações sem diferença de acento/espaço."""
    if pd.isna(val):
        return ""
    value = unicodedata.normalize("NFKD", str(val).strip().casefold())
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"\s+", " ", value)

def parse_currency(val):
    if pd.isna(val):
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    val_str = str(val).strip()
    if not val_str or val_str == "-":
        return 0.0
    # Remove R$ e espaços
    val_str = re.sub(r"[R$\s]", "", val_str)
    # Se contiver vírgula e ponto (ex: 1.758,02)
    if "." in val_str and "," in val_str:
        val_str = val_str.replace(".", "").replace(",", ".")
    elif "," in val_str:
        val_str = val_str.replace(",", ".")
    try:
        return float(val_str)
    except ValueError:
        return 0.0

def load_nectar_data(filepath):
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Arquivo do Nectar não encontrado: {path}")

    print(f"[EXTRACT] Lendo base Nectar: {path.name}")
    if path.suffix.lower() in [".xlsx", ".xls"]:
        df = pd.read_excel(path, sheet_name=0)
    else:
        # Fallback para CSV
        try:
            df = pd.read_csv(path, sep=",", encoding="utf-8")
        except UnicodeDecodeError:
            df = pd.read_csv(path, sep=",", encoding="latin1")

    # Mapeamento e normalização de colunas
    cols = {c: c.strip() for c in df.columns}
    df.rename(columns=cols, inplace=True)

    # Filtro obrigatório de escopo: Apenas Senai e Ganha
    entidade_col = next((c for c in df.columns if c.lower() in ["entidadeexec", "entidade"]), None)
    status_col = next((c for c in df.columns if c.lower() in ["statusoport", "status"]), None)
    proposta_col = next((c for c in df.columns if c.lower() in ["codproposta", "codigo_proposta"]), "CodProposta")
    valor_col = next((c for c in df.columns if c.lower() in ["valor venda", "valor_venda", "valor"]), "Valor Venda")
    provenda_col = next((c for c in df.columns if c.lower() in ["provenda", "produto", "produto/serviço"]), None)

    if not status_col:
        raise KeyError("Coluna de status da oportunidade ('StatusOport') não encontrada no arquivo do Nectar.")

    # Determine proposal-level exclusions across the full source before applying
    # the won/SENAI/STI row filters, so one marked line excludes every line for
    # that proposal from reconciliation.
    df["CodProposta_Limpo"] = df[proposta_col].apply(clean_proposal_code)
    codigos_excluidos_diferenca_lean = set()
    if provenda_col:
        servico_diferenca_lean = "diferenca lean manufacturing"
        codigos_excluidos_diferenca_lean = set(
            df.loc[
                df[provenda_col].apply(normalize_service_name) == servico_diferenca_lean,
                "CodProposta_Limpo",
            ]
        )
        codigos_excluidos_diferenca_lean.discard("")

    if entidade_col:
        df = df[df[entidade_col].astype(str).str.strip().str.lower() == "senai"].copy()
    df = df[df[status_col].astype(str).str.strip().str.lower() == "ganha"].copy()
    if codigos_excluidos_diferenca_lean:
        df = df[~df["CodProposta_Limpo"].isin(codigos_excluidos_diferenca_lean)].copy()
    print(
        "[EXTRACT] Propostas excluídas por DIFERENÇA LEAN MANUFACTURING: "
        f"{len(codigos_excluidos_diferenca_lean)}."
    )

    # Filtro essencial: Manter APENAS serviços de STI (Soluções em Tecnologia e Inovação)
    if provenda_col:
        qtd_antes_sti = len(df)
        df["ProVenda_Normalizado"] = df[provenda_col].apply(normalize_service_name)
        servicos_excluidos = {
            normalize_service_name(service)
            for service in SERVICOS_EXCLUIDOS_HISTORICO
        }
        servicos_sti_normalizados = {
            normalize_service_name(service)
            for service in SERVICOS_STI_SET
        }
        df = df[
            df["ProVenda_Normalizado"].isin(servicos_sti_normalizados)
            & ~df["ProVenda_Normalizado"].isin(servicos_excluidos)
        ].copy()
        df["tipo_servico"] = df[provenda_col].astype(str).str.strip()
        qtd_depois_sti = len(df)
        print(f"[EXTRACT] Filtro STI aplicado: {qtd_depois_sti} itens mantidos (descartados {qtd_antes_sti - qtd_depois_sti} itens não-STI / educacionais).")
    else:
        df["tipo_servico"] = "STI"

    df["CodProposta_Formatado"] = df["CodProposta_Limpo"].apply(format_proposal_code)
    df["Valor_Venda_Num"] = df[valor_col].apply(parse_currency)
    
    # Remove registros sem código de proposta
    df = df[df["CodProposta_Limpo"] != ""].copy()
    df.attrs["propostas_excluidas_diferenca_lean"] = codigos_excluidos_diferenca_lean
    
    print(f"[EXTRACT] Nectar carregado: {len(df)} itens Senai Ganha de STI.")
    return df

def load_sgt_data(filepath):
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Arquivo do SGT não encontrado: {path}")

    print(f"[EXTRACT] Lendo base SGT: {path.name}")
    try:
        df = pd.read_csv(path, sep=";", encoding="utf-8", low_memory=False)
    except (UnicodeDecodeError, pd.errors.ParserError):
        df = pd.read_csv(path, sep=";", encoding="latin1", low_memory=False)

    cols = {c: c.strip() for c in df.columns}
    df.rename(columns=cols, inplace=True)

    status_col = "AtendimentoStatus" if "AtendimentoStatus" in df.columns else None
    proposta_col = "DescProposta" if "DescProposta" in df.columns else None

    if not proposta_col:
        raise KeyError("Coluna 'DescProposta' não encontrada no arquivo de atendimentos do SGT.")

    # Mantém todos os registros para separar valores ativos de evidências de migração.
    if status_col:
        df["Status_Normalizado"] = df[status_col].astype(str).str.strip().str.lower()
    else:
        df["Status_Normalizado"] = ""

    df["Eh_Atendimento_Ativo"] = ~df["Status_Normalizado"].isin(STATUS_DESCARTADOS_SGT)
    # Cancelados contam como evidência de migração; recusados permanecem excluídos.
    df["Eh_Evidencia_Migracao"] = df["Status_Normalizado"] != "recusado"
    df["Eh_Atendimento_Cancelado"] = df["Status_Normalizado"] == "cancelado"

    df["DescProposta_Limpo"] = df[proposta_col].apply(clean_proposal_code)
    df["DescProposta_Formatado"] = df["DescProposta_Limpo"].apply(format_proposal_code)
    
    # Conversão de valores
    for col_val in ["Valor", "VlrFinanceiro", "VlrEconomico"]:
        if col_val in df.columns:
            df[f"{col_val}_Num"] = df[col_val].apply(parse_currency)
        else:
            df[f"{col_val}_Num"] = 0.0

    df = df[df["DescProposta_Limpo"] != ""].copy()
    qtd_ativos = int(df["Eh_Atendimento_Ativo"].sum())
    qtd_cancelados = int(df["Eh_Atendimento_Cancelado"].sum())
    print(f"[EXTRACT] SGT carregado: {qtd_ativos} atendimentos ativos e {qtd_cancelados} cancelados considerados como evidência.")
    return df
