"""Teste da Fase 0 (TASK-002): o Profit grava o .tr na hora da execucao ou so ao fechar?

So consulta data e tamanho do arquivo (os.stat), nunca abre: zero risco de travar a
gravacao do Profit. Rodar antes de abrir o Profit e deixar ate fechar.
Cada mudanca vira uma linha em guardiao/dias/AAAA-MM-DD/vigia_tr.log (fora do git).
Depois do pregao, comparar as horas do log com as horas das execucoes (ler_ordens.py).

Roda sozinho pela tarefa agendada "Guardiao - vigia do .tr" (dias uteis, 08:30) e para as 13:00.
Uso manual: python -I guardiao/vigia_tr.py
"""
from __future__ import annotations

import datetime as dt
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ler_ordens import PASTA_PROVA, achar_arquivo_tr  # noqa: E402


def main() -> int:
    alvo = achar_arquivo_tr(PASTA_PROVA)
    pasta_log = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dias", f"{dt.date.today():%Y-%m-%d}")
    os.makedirs(pasta_log, exist_ok=True)
    log = os.path.join(pasta_log, "vigia_tr.log")
    anterior = None
    print(f"vigiando {alvo}\nlog em {log}\nCtrl+C para parar")
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"{dt.datetime.now():%H:%M:%S} inicio do vigia (para as 13:00)\n")
    while dt.datetime.now().time() < dt.time(13, 0):
        try:
            st = os.stat(alvo)
            atual = (st.st_mtime, st.st_size)
        except FileNotFoundError:
            atual = None
        if atual != anterior:
            agora = dt.datetime.now()
            linha = (
                f"{agora:%H:%M:%S} arquivo sumiu"
                if atual is None
                else f"{agora:%H:%M:%S} mtime={dt.datetime.fromtimestamp(atual[0]):%H:%M:%S} tamanho={atual[1]}"
            )
            print(linha)
            with open(log, "a", encoding="utf-8") as f:
                f.write(linha + "\n")
            anterior = atual
        time.sleep(1)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
