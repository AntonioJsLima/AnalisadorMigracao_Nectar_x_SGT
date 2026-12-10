import os
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = BASE_DIR / "config" / "scheduler_config.json"

def load_config():
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(f"Arquivo de configuração não encontrado: {CONFIG_FILE}")
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

CONFIG = load_config()

# Diretórios principais
DATA_DIR = BASE_DIR / "data"
SAMPLE_DIR = DATA_DIR / "sample"
STATE_DIR = DATA_DIR / "state"
BI_OUTPUT_DIR = DATA_DIR / "bi_output"
ALERTS_DIR = DATA_DIR / "alerts"
ALERTS_PROCESSED_DIR = ALERTS_DIR / "processados"
LOGS_DIR = BASE_DIR / "logs"

# Criação automática dos diretórios
for directory in [DATA_DIR, SAMPLE_DIR, STATE_DIR, BI_OUTPUT_DIR, ALERTS_DIR, ALERTS_PROCESSED_DIR, LOGS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Arquivos de estado e controle
STATE_FILE = STATE_DIR / "historico_controle.csv"
LAST_RUN_FILE = LOGS_DIR / "last_run.json"

# Arquivos de saída para o Power BI
BI_FATO_CONCILIACAO = BI_OUTPUT_DIR / "fato_conciliacao_propostas.csv"
BI_DIM_HISTORICO = BI_OUTPUT_DIR / "dim_inconsistencias_historico.csv"
BI_FATO_HISTORICO_EXECUCOES = BI_OUTPUT_DIR / "fato_historico_execucoes.csv"

# Regras de negócio
TOLERANCIA_VALOR = float(CONFIG.get("tolerancia_financeira_reais", 1.00))
STATUS_DESCARTADOS_SGT = [s.lower().strip() for s in CONFIG.get("status_descartados_sgt", ["cancelado", "recusado"])]

# Lista Oficial de Serviços de STI (Soluções em Tecnologia e Inovação)
SERVICOS_STI_OFICIAIS = [
    "Análises clínicas e patológicas",
    "Análises de difração dos raios-X de fármacos sólidos da indústria farmacêutica, conforme RDC 167 e RDC 166 da ANVISA",
    "Análises de difração dos raios-X de materiais sólidos dos setores produtivos químico e de mineração",
    "ARGAMASSA ( COMPRESSÃO)",
    "Assessoria para Registro de Produtos",
    "Auditoria de Conformidade",
    "Auditoria em Segurança de Alimentos",
    "AUTOMAÇÃO, CONTROLE E INTEGRAÇÃO DE SISTEMAS INDUSTRIAIS",
    "Avaliação da Qualidade do Ar Externo e Interno",
    "Avaliação de Emissão Atmosférica de Fonte Estacionárias",
    "Avaliação de Ruído Ambiental",
    "BRASIL MAIS - MENTORIA LEAN",
    "BRASIL MAIS PRODUTIVO",
    "BRASIL MAIS PRODUTIVO - EFICIÊNCIA ENERGÉTICA",
    "BRASIL MAIS PRODUTIVO - IPEA",
    "Brasil mais Produtivo: CONSULTORIA EM LEAN MANUFACTURING - Moda Têxtil e Vestuário",
    "Brasil mais Produtivo:CONSULTORIA EM LEAN MANUFACTURING - Alimentos e Bebidas",
    "Brasil mais Produtivo:CONSULTORIA EM LEAN MANUFACTURING - Outros",
    "Calibração de Massa",
    "CONEXAO SENAI - Mentoria para Equipamentos de Proteção",
    "Confecção de Máscaras - COVID",
    "CONSTRUÇÃO SUSTENTÁVEL",
    "Consultoria e Implantação de Programa de Produção Responsável",
    "Consultoria em atendimento a legislação e normas outros",
    "Consultoria em Automação com utilização de Microcontroladores",
    "Consultoria em Coaching",
    "CONSULTORIA EM DESENVOLVIMENTO DE PRODUTOS - OUTROS",
    "CONSULTORIA EM DESENVOLVIMENTO DE SOFTWARES",
    "Consultoria em fontes alternativas de energia",
    "Consultoria em Gestão Empresarial",
    "Consultoria em LGPD",
    "CONSULTORIA EM MANUFATURA AVANÇADA",
    "Consultoria em Processo Produtivo - Meio Ambiente",
    "Consultoria em Processo Produtivo - Outros",
    "Consultoria em Processo Produtivo - Soluções Energéticas e Renováveis",
    "Consultoria em Processo Produtivo em Alimentos",
    "Consultoria em processos e Produtivos - Química",
    "Consultoria em Produtividade Energética",
    "Consultoria em Qualidade - Metrologia",
    "Consultoria em Segurança de Alimentos - APPCC",
    "Consultoria em Segurança em Alimentos - BPF",
    "Consultoria em Sistemas Industriais  Automatizados",
    "Consultoria em Solda",
    "Consultoria na Identidade Visual do Ambiente",
    "Consultoria no processo produtivo de Solda",
    "Consultoria p/ Atend. de Legislações, Normas e Regulamentos Técnicos - Outros",
    "Consultoria para desenvolvimento e Melhorias em Projetos Mecânicos Industriais",
    "Consultoria Técnica no Processo Produtivo",
    "Consultoria Técnica no Processo Produtivo - Automação",
    "Consultoria Técnica no Processo Produtivo - Moda, Têxtil e Vestuário",
    "Controle Tecnológico de Aço",
    "Criação/Produção de Kits",
    "DESENVOLVIMENTO DE NOVOS MATERIAIS",
    "Desenvolvimento de Soluções em Software e Redes de Computadores",
    "Diagnóstico Ambiental",
    "Diagnóstico em Automação de Processos Industriais",
    "Digitalização, escala e plotagem de moldes e modelos",
    "Dosagem Experimental",
    "Elaboração de Projetos em Desenho Assistido por Computador (CAD) - Outros",
    "ENSAIO DE EMISSÃO ACÚSTICA CESTAS AÉREAS - NR12",
    "Ensaio de Esclerometria",
    "Ensaio de Granulometria",
    "Ensaios Físico-Químicos",
    "Ensaios Físico-Químicos - MA",
    "Ensaios Mecânicos",
    "Ensaios Microbiológicos",
    "Ensaios Microbiológicos - MA",
    "Ensaios Químicos e Ambientais",
    "Escrita de Projetos - Outros",
    "Escrita de Projetos - Soluções Energéticas e Renováveis",
    "EXAME PCR COVID - PESSOA FÍSICA",
    "Fabricação de Peças",
    "Implantação da Norma Regulamentadora NR 12",
    "Implantação de Normas de Segurança de Alimentos",
    "IMPLANTAÇÃO E IMPLEMENTAÇÃO DE BPF - RDC48 (COSMÉTICOS)",
    "Implantação e Implementação de BPF - RDC47 (Saneantes)",
    "Implantação e ou Melhoria de Processo Produtivo - Moda, Têxtil e Vestuário",
    "Implantação e ou Melhoria de Processo Produtivo - Outros",
    "INDUSTRIA MAIS AVANÇADA",
    "Inovação de Processo",
    "Inspeções e ensaios não-destrutivos",
    "Manutenção de Software",
    "Manutenção Respiradores",
    "MENTORIA CONEXÃO SENAI DE EQUIPAMENTOS DE PROTEÇÃO",
    "Moldagem e Ruptura de Corpos de Prova",
    "Montagem, programação e parametrização de componentes eletroeletrônicos e de automação industrial",
    "MOVER Hands-On",
    "NOVO B+P EFICIÊNCIA ENERGÉTICA",
    "NOVO B+P LEAN CONSTRUCTION",
    "NOVO B+P LEAN MANUFACTURING",
    "NOVO B+P LEAN MANUFACTURING (CELSO CHARURI)",
    "NOVO B+P LEAN MANUFACTURING COLORADO",
    "NOVO B+P MANUFATURA ENXUTA",
    "NOVO B+P SMART FACTORY",
    "NOVO B+P SMART FACTORY - PILOTO",
    "NOVO B+P TRANSFORMAÇÃO DIGITAL (DIAGNÓSTICO)",
    "NOVO B+P TRANSFORMAÇÃO DIGITAL (DIAGNÓSTICO) – PILOTO",
    "NOVO B+P TRANSFORMAÇÃO DIGITAL (FASE 1) - PILOTO",
    "NOVO B+P TRANSFORMAÇÃO DIGITAL (FASE 2) - PILOTO",
    "NOVO B+P TRANSFORMAÇÃO DIGITAL (IMPLEMENTAÇÃO)",
    "NOVO B+P TRANSFORMAÇÃO DIGITAL (IMPLEMENTAÇÃO) - PILOTO",
    "NOVO B+P TRANSFORMAÇÃO DIGITAL (SIRI & PLANO DE DIGITALIZAÇÃO)",
    "OTIMIZAÇÃO DE PROCESSOS",
    "Otimização de Processos - PRODUTIVIDADE",
    "Pesquisa, Desenvolvimento e Inovação de Processo - Alimentos e Bebidas",
    "Pesquisa, Desenvolvimento e Inovação de Processo - Outros",
    "PESQUISA, DESENVOLVIMENTO E INOVAÇÃO DE PROCESSO - SOLUÇÕES ENERGÉTICAS E RENOVÁVEIS",
    "Pesquisa, Desenvolvimento e Inovação de Produto",
    "Pesquisa, Desenvolvimento e Inovação de Produto - Alimentos e Bebidas",
    "Pesquisa, Desenvolvimento e Inovação de Produto - Design",
    "Pesquisa, Desenvolvimento e Inovação de Produto - Meio Ambiente",
    "Pesquisa, Desenvolvimento e Inovação de Produto - Outros",
    "PJ FINEP - ANDIROBA - SERVIÇO",
    "PJ PEQUI E BABAÇU",
    "PJ SEBRAE ALIMENTOS DO FUTURO",
    "PJ SEBRAE DESENV DE EMULSIFICANTE",
    "PJ SEBRAE OPTIMUSLAR",
    "PJ SEBRAE SECADOR SEMENTE",
    "PJ SEBRAE-SENAI-ALIMENTOS",
    "PJ SEBRAE-SENAI-AUTOMAÇÃO",
    "PJ SEBRAE-SENAI-FATESG",
    "PJ.SEBRAE BIOATIVO MELALEUCA",
    "PJ.SEBRAE MICROENC. LEVEDURA",
    "PJ.SEBRAE NANOEMULSO JOJOBA",
    "PJ.SEBRAE TORNO PCNC",
    "PLANEJAMENTO E DESENVOLVIMENTO DE COLEÇÕES DE PRODUTOS DE MODA",
    "Plano de Gerenciamento de Resíduos Sólidos, efluentes líquidos e emissões atmosféricas.",
    "Projetos de Inovação DN",
    "Projetos em Automação",
    "Prototipagem e Impressão 3D",
    "Prototipagem Rápida",
    "Qualidade do ar interior",
    "Resistência de Aderência à Tração",
    "RESISTÊNCIA DE ADERÊNCIA À TRAÇÃO EM REVESTIMENTOS ARGAMASSADOS E CERÂMICOS",
    "Rota 2030 - Consultoria em Lean e Digitalização",
    "Rotulagem de Alimentos e Bebidas",
    "SEBRAETEC - CONSULTORIA EM SEGURANÇA DE ALIMENTOS - APPCC",
    "SEBRAETEC - ENSAIOS FÍSICO-QUÍMICOS",
    "SEBRAETEC - ENSAIOS MICROBIOLÓGICOS",
    "SEBRAETEC - IMPLANTAÇÃO E IMPLEMENTAÇÃO DE BPF - RDC47 (SANEANTES)",
    "SEBRAETEC - MAPEAMENTO DE MELHORIA DE PROCESSOS - IB",
    "SEBRAETEC - PESQUISA, DESENVOLVIMENTO E INOVAÇÃO DE PRODUTO - ALIMENTOS E BEBIDAS",
    "SEBRAETEC - PESQUISA, DESENVOLVIMENTO E INOVAÇÃO DE PRODUTO - OUTROS",
    "SEBRAETEC - PLANEJAMENTO E DESENVOLVIMENTO DE COLEÇÕES DE PRODUTOS DE MODA",
    "SEBRAETEC - ROTULAGEM DE ALIMENTOS E BEBIDAS",
    "SELO - Consultoria em Segurança de Alimentos - APPCC",
    "SELO - Consultoria em Segurança em Alimentos - BPF",
    "SELO - Rotulagem de Alimentos e Bebidas",
    "SENAILAB ABC - Alimentos e Bebidas",
    "SENAILAB ABC - Outros",
    "SENAILAB AUTOMAÇÃO",
    "Serviço de Inspeção em Máquinas e Equipamentos",
    "Soluções em Adequações de Layout",
    "Soluções em Eficiência Energética"
]

SERVICOS_STI_SET = {s.strip().lower() for s in SERVICOS_STI_OFICIAIS}

# Serviço retirado do escopo de auditoria. Também removemos suas ocorrências
# antigas do histórico para que não reapareçam nos CSVs e alertas futuros.
SERVICOS_EXCLUIDOS_HISTORICO = [
    "PotencializEE - Consultoria em Eficiência Energética",
]

# Contatos de Alerta
ALERT_TO = CONFIG.get("alertas", {}).get("destinatario_para", "antonioneto.est@fieg.com.br")
ALERT_CC = CONFIG.get("alertas", {}).get("destinatario_cc", "guilhermealves.senai@fieg.com.br")

def get_source_paths():
    nectar_path = Path(CONFIG.get("origem_nectar", r"\\10.2.2.36\QlikSense\AppData\1.resources\DET\GANHAS_NEGOCIAÇÃO_PERDIDAS.xlsx"))
    sgt_path = Path(CONFIG.get("origem_sgt", r"\\PRDWINBIS003\QlikSense\AppData\1.resources\SGT\atendimentos.csv"))
    
    print(f"[SETTINGS] Origem Néctar configurada: {nectar_path}")
    print(f"[SETTINGS] Origem SGT configurada: {sgt_path}")
    
    return nectar_path, sgt_path
