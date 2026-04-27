"""
diagnostico.py - Roda esse arquivo para entender o formato dos logs.
Execute: python diagnostico.py
"""
import os, sys

PASTA_RAIZ = r"D:\Test Flow\TLY_A01227-ZBR_PA_ChargingTest_20260423_V1.02"

def testar_arquivo(filepath):
    print(f"\n{'='*60}")
    print(f"Arquivo: {os.path.basename(filepath)}")
    print(f"Caminho: {filepath}")

    # Tamanho
    try:
        tamanho = os.path.getsize(filepath)
        print(f"Tamanho: {tamanho} bytes")
        if tamanho == 0:
            print("!!! ARQUIVO VAZIO !!!")
            return
    except Exception as e:
        print(f"Erro ao checar tamanho: {e}")
        return

    # Tenta ler com cada encoding
    for enc in ['gbk', 'gb2312', 'latin-1', 'utf-8']:
        try:
            with open(filepath, 'r', encoding=enc, errors='replace') as f:
                content = f.read()
            print(f"Encoding funcionou: {enc} ({len(content)} caracteres)")
            print(f"\n--- Primeiras 500 caracteres ---")
            print(repr(content[:500]))
            print(f"\n--- Primeiras 20 linhas ---")
            for i, linha in enumerate(content.split('\n')[:20]):
                print(f"  {i+1}: {linha}")
            break
        except Exception as e:
            print(f"Encoding {enc} falhou: {e}")

# Pega o primeiro arquivo encontrado
for raiz, dirs, files in os.walk(PASTA_RAIZ):
    for fname in files:
        if fname.lower().endswith(('.txt', '.log')):
            testar_arquivo(os.path.join(raiz, fname))
            print(f"\n{'='*60}")
            print("Diagnostico concluido! Mande uma foto desta tela.")
            input("Pressione Enter para fechar...")
            sys.exit(0)

print("Nenhum arquivo .txt/.log encontrado!")
input("Pressione Enter para fechar...")
