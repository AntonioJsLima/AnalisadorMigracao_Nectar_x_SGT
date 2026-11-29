import json
from datetime import datetime
import pandas as pd
from pathlib import Path
from config.settings import ALERTS_DIR, ALERT_TO, ALERT_CC
from src.extractors import format_proposal_code

def trigger_alerts(novas_falhas):
    if not novas_falhas:
        print("[NOTIFIER] Nenhuma nova falha com carência vencida. Nenhum alerta disparado.")
        return None

    novas_falhas = [
        {**falha, "cod_proposta": format_proposal_code(falha.get("cod_proposta", ""))}
        for falha in novas_falhas
    ]

    now = datetime.now()
    timestamp_str = now.strftime("%Y%m%d_%H%M%S")
    timestamp_display = now.strftime("%d/%m/%Y %H:%M:%S")

    total_falhas = len(novas_falhas)
    valor_total_represado = sum(f.get("valor_nectar", 0.0) for f in novas_falhas)

    payload = {
        "timestamp": timestamp_display,
        "assunto": f"[AUDITORIA INTEGRAÇÃO] {total_falhas} Nova(s) Falha(s) Detectada(s) (Nectar x SGT)",
        "destinatario_para": ALERT_TO,
        "destinatario_cc": ALERT_CC,
        "total_novas_falhas": total_falhas,
        "valor_total_represado": round(valor_total_represado, 2),
        "falhas": novas_falhas
    }

    # 1. Grava o JSON de gatilho para o Power Automate
    json_path = ALERTS_DIR / f"alerta_{timestamp_str}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    # 2. Grava também uma versão em CSV com a lista de itens
    csv_path = ALERTS_DIR / f"alerta_{timestamp_str}.csv"
    df_alertas = pd.DataFrame(novas_falhas)
    df_alertas.to_csv(csv_path, sep=";", index=False, encoding="utf-8")

    print(f"[NOTIFIER] ALERTA GERADO COM SUCESSO! Arquivo: {json_path.name}")
    print(f"[NOTIFIER] Destinatários: Para: {ALERT_TO} | Cc: {ALERT_CC}")
    return json_path
