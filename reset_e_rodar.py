import os
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# 1. Zera o historico_controle.csv com apenas o cabeçalho
state_file = BASE_DIR / "data" / "state" / "historico_controle.csv"
header = "cod_proposta;razao_social;unidade_executora;tipo_servico;tipo_falha;valor_total_nectar;valor_total_sgt;delta_valor;status_vida;primeira_deteccao;ultimo_check;data_notificacao;data_resolucao;mttr_horas;sla_cumprido\n"

state_file.parent.mkdir(parents=True, exist_ok=True)
with open(state_file, "w", encoding="utf-8") as f:
    f.write(header)
print("[RESET] Histórico de controle zerado com sucesso!")

# 2. Remove trava de agendamento (last_run.json)
last_run = BASE_DIR / "logs" / "last_run.json"
if last_run.exists():
    last_run.unlink()
    print("[RESET] Trava de agendamento (last_run.json) removida!")

# 3. Limpa arquivos de alerta antigos
alerts_dir = BASE_DIR / "data" / "alerts"
if alerts_dir.exists():
    for f in alerts_dir.glob("*.json"):
        try:
            f.unlink()
        except Exception:
            pass
    for f in alerts_dir.glob("*.csv"):
        try:
            f.unlink()
        except Exception:
            pass
    print("[RESET] Pasta de alertas limpa!")

print("\n" + "="*60)
print("AMBIENTE RESETADO COMO PRIMEIRA EXECUÇÃO!")
print("Iniciando pipeline com --force agora...")
print("="*60 + "\n")

# 4. Executa o main.py
os.system("python main.py --force")
