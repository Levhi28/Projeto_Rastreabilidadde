"""
watcher.py - Vigia a pasta de logs, copia para pasta local e importa.
Execute: python watcher.py
"""

import time
import os
import shutil
import importlib.util
from datetime import datetime

# === Configuracao - EDITE AQUI ===============================================
PASTA_RAIZ  = r"D:\Test Flow\TLY_A01227-ZBR_PA_ChargingTest_20260423_V1.02"
INTERVALO   = 10   # Segundos entre cada varredura
# =============================================================================

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
PASTA_COPIA = os.path.join(BASE_DIR, "logs_copiados")  # Pasta local sem bloqueio

def _load(name, fname):
    path = os.path.join(BASE_DIR, fname)
    spec = importlib.util.spec_from_file_location(name, path)
    mod  = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def log(msg):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)

def buscar_todos_logs(pasta_raiz):
    arquivos = []
    for raiz, dirs, files in os.walk(pasta_raiz):
        for fname in files:
            if fname.lower().endswith(('.txt', '.log')):
                arquivos.append(os.path.join(raiz, fname))
    return arquivos

def copiar_arquivo(src):
    """Copia o arquivo para pasta local para contornar bloqueio do ATE."""
    try:
        dest = os.path.join(PASTA_COPIA, os.path.basename(src))
        shutil.copy2(src, dest)
        return dest
    except Exception as e:
        # Tenta com xcopy via subprocess como fallback
        try:
            import subprocess
            dest = os.path.join(PASTA_COPIA, os.path.basename(src))
            subprocess.run(
                ['xcopy', src, PASTA_COPIA + '\\', '/Y', '/Q'],
                capture_output=True, timeout=10
            )
            return dest if os.path.exists(dest) else None
        except:
            return None

def processar_arquivo(filepath, log_parser, db_mod):
    fname    = os.path.basename(filepath)
    pasta    = os.path.basename(os.path.dirname(filepath))
    data_dir = os.path.basename(os.path.dirname(os.path.dirname(filepath)))

    # Determina resultado pela pasta (fallback)
    result_pasta = 'PASS' if pasta.lower() == 'passed' else ('FAIL' if pasta.lower() == 'failed' else 'UNKNOWN')

    # Copia para pasta local
    arquivo_local = copiar_arquivo(filepath)
    if not arquivo_local:
        log(f"  SEM PERMISSAO | {pasta} | {fname}")
        # Salva com dados minimos mesmo sem conseguir ler
        data = {
            'filename': fname, 'project': '', 'batch': '', 'material': '',
            'station': '', 'jig': '', 'line': '', 'operator': '',
            'test_time': data_dir, 'duration_s': 0,
            'result': result_pasta, 'fail_item': '',
            'sn_board': fname.replace('.txt','').replace('.log',''),
            'btmac': '', 'rfid': '',
            'total_steps': 0, 'passed_steps': 0, 'failed_steps': 0, 'steps': []
        }
        db_mod.insert_placa(data)
        return False

    # Le o arquivo copiado
    try:
        data = log_parser.parse_log_file(arquivo_local)
    except Exception as e:
        log(f"  ERRO parser | {fname}: {e}")
        data = None

    if not data:
        data = {
            'filename': fname, 'project': '', 'batch': '', 'material': '',
            'station': '', 'jig': pasta, 'line': '', 'operator': '',
            'test_time': data_dir, 'duration_s': 0,
            'result': result_pasta, 'fail_item': '',
            'sn_board': fname.replace('.txt','').replace('.log',''),
            'btmac': '', 'rfid': '',
            'total_steps': 0, 'passed_steps': 0, 'failed_steps': 0, 'steps': []
        }

    try:
        inserted = db_mod.insert_placa(data)
    except Exception as e:
        log(f"  ERRO banco | {fname}: {e}")
        return False

    if inserted:
        sn = data['sn_board'] or fname
        log(f"  OK | {data['result']:7s} | {data_dir}/{pasta} | SN: {sn}")
    return inserted

def main():
    try:
        log_parser = _load('log_parser', 'parser.py')
        db_mod     = _load('db_mod',     'database.py')
    except Exception as e:
        log(f"ERRO ao carregar modulos: {e}")
        input("Pressione Enter para sair...")
        return

    db_mod.init_db()
    os.makedirs(PASTA_COPIA, exist_ok=True)

    if not os.path.isdir(PASTA_RAIZ):
        log(f"ERRO: Pasta nao encontrada: {PASTA_RAIZ}")
        input("Pressione Enter para sair...")
        return

    log("=" * 65)
    log("  Rastreabilidade ATE - Vigia de Pasta")
    log(f"  Monitorando: {PASTA_RAIZ}")
    log(f"  Copia local:  {PASTA_COPIA}")
    log(f"  Intervalo:    {INTERVALO}s")
    log("=" * 65)

    processados = set()

    log("\nPrimeira varredura - importando arquivos existentes...")
    todos = buscar_todos_logs(PASTA_RAIZ)
    log(f"  {len(todos)} arquivo(s) encontrado(s).")

    novos = 0
    for fpath in todos:
        fname = os.path.basename(fpath)
        if fname not in processados:
            if processar_arquivo(fpath, log_parser, db_mod):
                novos += 1
            processados.add(fname)

    log(f"\nVarredura inicial: {novos} novo(s) importado(s).")
    log("Aguardando novos arquivos...\n")

    while True:
        try:
            for fpath in buscar_todos_logs(PASTA_RAIZ):
                fname = os.path.basename(fpath)
                if fname not in processados:
                    time.sleep(1)
                    processar_arquivo(fpath, log_parser, db_mod)
                    processados.add(fname)
        except Exception as e:
            log(f"  ERRO na varredura: {e}")
        time.sleep(INTERVALO)

if __name__ == '__main__':
    main()
