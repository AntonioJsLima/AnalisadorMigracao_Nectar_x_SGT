import sys
import json
import argparse
from datetime import datetime
from pathlib import Path

# Ajuste de path para imports
sys.path.append(str(Path(__file__).resolve().parent))

from config.settings import (
    CONFIG, LAST_RUN_FILE, get_source_paths
)
from src.extractors import load_nectar_data, load_sgt_data
from src.reconciler import reconcile
from src.state_manager import update_lifecycle_and_state
from src.notifier import trigger_alerts
from src.exporter import export_for_powerbi

DIAS_SEMANA_MAP = {
    0: "segunda",
    1: "terca",
    2: "quarta",
    3: "quinta",
    4: "sexta",
    5: "sabado",
    6: "domingo"
}

def deve_executar_agendamento(force=False):
    if force:
        print("[SCHEDULER] Execução manual forçada (--force).")
        return True, "MANUAL"

    agendamento = CONFIG.get("agendamento", {})
    if not agendamento.get("ativo", True):
        print("[SCHEDULER] Agendamento desativado na configuração.")
        return False, None

    now = datetime.now()
    dia_semana_str = DIAS_SEMANA_MAP.get(now.weekday())

    # Só executa de segunda a sexta.
    dias_permitidos = [d.lower().strip() for d in agendamento.get("dias_semana", [])]
    if dia_semana_str not in dias_permitidos:
        return False, None

    # A partir do horário de início, tenta em cada disparo até obter sucesso.
    horario_inicio = agendamento.get("horario_inicio", "07:00")
    try:
        h_hora, h_min = map(int, horario_inicio.split(":"))
        inicio_dt = now.replace(hour=h_hora, minute=h_min, second=0, microsecond=0)
    except (ValueError, TypeError):
        print(f"[SCHEDULER] Horário de início inválido: {horario_inicio!r}.")
        return False, None

    if now < inicio_dt:
        return False, None

    # Só bloqueia novas tentativas depois que uma execução terminou com sucesso hoje.
    hoje_str = now.strftime("%Y-%m-%d")
    if LAST_RUN_FILE.exists():
        try:
            with open(LAST_RUN_FILE, "r", encoding="utf-8") as f:
                last_data = json.load(f)
            hora_ultima_execucao = str(last_data.get("hora", ""))
            if (
                last_data.get("data") == hoje_str
                and last_data.get("status") == "SUCESSO"
                and hora_ultima_execucao >= horario_inicio
            ):
                print("[SCHEDULER] A execução diária já foi concluída com sucesso.")
                return False, None
        except Exception:
            pass

    return True, horario_inicio

def registrar_lock(slot):
    now = datetime.now()
    lock_data = {
        "data": now.strftime("%Y-%m-%d"),
        "hora": now.strftime("%H:%M:%S"),
        "slot": slot,
        "status": "SUCESSO"
    }
    with open(LAST_RUN_FILE, "w", encoding="utf-8") as f:
        json.dump(lock_data, f, indent=2)

def run_pipeline(force=False):
    print("=" * 70)
    print("INICIANDO MOTOR DE AUDITORIA: NECTAR CRM x SGT")
    print(f"Timestamp: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print("=" * 70)

    deve_rodar, slot = deve_executar_agendamento(force=force)
    if not deve_rodar:
        print("[INFO] Fora da janela de disparo ou slot já executado. Encerrando.")
        return 0

    try:
        # 1. Obtenção de caminhos
        nectar_path, sgt_path = get_source_paths()

        # 2. Extração
        df_nectar = load_nectar_data(nectar_path)
        propostas_excluidas = df_nectar.attrs.get("propostas_excluidas_diferenca_lean", set())
        df_sgt = load_sgt_data(sgt_path)

        # 3. Conciliação
        merged_df = reconcile(df_nectar, df_sgt)

        # 4. Máquina de Estados e MTTR
        merged_df, novas_falhas, df_hist, resumo_execucao = update_lifecycle_and_state(
            merged_df,
            notificar_todas=force,
            propostas_excluidas=propostas_excluidas,
        )

        # 5. Notificação (Power Automate)
        trigger_alerts(
            novas_falhas,
            sem_novas_falhas=(resumo_execucao["qtd_novas_deteccoes"] == 0),
            qtd_falhas_anteriores=resumo_execucao["qtd_falhas_anteriores_abertas"],
            falhas_anteriores_abertas=resumo_execucao["falhas_anteriores_abertas"],
        )

        # 6. Exportação para Power BI
        export_for_powerbi(merged_df, df_hist)

        # 7. Registra trava de execução
        registrar_lock(slot)

        print("=" * 70)
        print("PIPELINE EXECUTADO COM SUCESSO ABSOLUTO!")
        print("=" * 70)
        return 0

    except Exception as e:
        print(f"[ERRO CRÍTICO] Falha durante a execução do pipeline: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Auditoria e Conciliação Nectar x SGT")
    parser.add_argument("--force", action="store_true", help="Força a execução ignorando checagem de horário do agendador")
    args = parser.parse_args()

    sys.exit(run_pipeline(force=args.force))
