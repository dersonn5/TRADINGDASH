"""Le as execucoes da conta da prova direto do Profit (somente leitura).

Arquivo: %APPDATA%/Nelogica/Profit_profitprova/Roteamento/<corretora>_<conta>v2.tr
Formato descoberto na Fase 0 (03/12/2026), versao 3:
  cabecalho: int32 versao, int32 quantidade de execucoes
  cada execucao:
    str16 conta | str16 id da ordem (NELO.<corretora><AAAAMMDDhhmmss><seq>) | str16 ativo
    float64 hora da execucao (TDateTime do Delphi: dias desde 30/12/1899)
    int32 quantidade | 4 bytes zerados | float64 preco | int32 lado (1 compra, 2 venda) | 6 bytes zerados
  str16 = uint16 tamanho + texto latin-1

Nunca abre o arquivo com o Profit aberto: copia para a pasta temporaria e le a copia.
Execucoes viram trades pela posicao: o trade comeca quando a posicao sai do zero e
termina quando volta ao zero (aumentar ou reduzir sem zerar e o mesmo trade).

Uso: python -I guardiao/ler_ordens.py [caminho.tr] [--forcar]
"""
from __future__ import annotations

import datetime as dt
import glob
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field

PASTA_PROVA = os.path.join(os.environ.get("APPDATA", ""), "Nelogica", "Profit_profitprova")
RS_POR_PONTO = 0.20  # WIN: R$ 0,20 por ponto por contrato
_BASE = dt.datetime(1899, 12, 30)


@dataclass
class Execucao:
    hora: dt.datetime
    ativo: str
    qtd: int  # positivo compra, negativo venda
    preco: float
    ordem: str


@dataclass
class Trade:
    inicio: dt.datetime
    lado: str  # "C" ou "V"
    execucoes: list[Execucao] = field(default_factory=list)
    fim: dt.datetime | None = None
    max_contratos: int = 0
    caixa_pts: float = 0.0  # soma de -qtd x preco

    @property
    def resultado_rs(self) -> float:
        return self.caixa_pts * RS_POR_PONTO


def achar_arquivo_tr(pasta: str = PASTA_PROVA) -> str:
    achados = glob.glob(os.path.join(pasta, "Roteamento", "*v2.tr"))
    if len(achados) != 1:
        raise FileNotFoundError(f"esperava 1 arquivo *v2.tr em Roteamento, achei {len(achados)}")
    return achados[0]


def profit_aberto() -> bool:
    saida = subprocess.run(
        ["tasklist", "/FI", "IMAGENAME eq profitchart.exe", "/NH"], capture_output=True, text=True
    ).stdout
    return "profitchart.exe" in saida.lower()


def ler_execucoes(caminho: str) -> list[Execucao]:
    d = open(caminho, "rb").read()
    versao, n = struct.unpack_from("<ii", d, 0)
    if versao != 3:
        raise ValueError(f"versao {versao} do .tr nao conhecida (esperava 3)")
    p = 8

    def texto(p: int) -> tuple[str, int]:
        (tam,) = struct.unpack_from("<H", d, p)
        return d[p + 2 : p + 2 + tam].decode("latin-1"), p + 2 + tam

    execs: list[Execucao] = []
    while p < len(d):
        _conta, p = texto(p)
        ordem, p = texto(p)
        ativo, p = texto(p)
        (dias,) = struct.unpack_from("<d", d, p)
        p += 8
        (qtd,) = struct.unpack_from("<i", d, p)
        (preco,) = struct.unpack_from("<d", d, p + 8)
        (lado,) = struct.unpack_from("<i", d, p + 16)
        p += 26
        if lado not in (1, 2):
            raise ValueError(f"lado {lado} desconhecido na ordem {ordem}")
        execs.append(Execucao(_BASE + dt.timedelta(days=dias), ativo, qtd if lado == 1 else -qtd, preco, ordem))
    if len(execs) != n:
        raise ValueError(f"cabecalho diz {n} execucoes, li {len(execs)}")
    return sorted(execs, key=lambda e: e.hora)


def montar_trades(execs: list[Execucao]) -> tuple[list[Trade], int]:
    """Devolve os trades fechados e a posicao que sobrou aberta."""
    trades: list[Trade] = []
    pos = 0
    atual: Trade | None = None
    for e in execs:
        if pos == 0:
            atual = Trade(inicio=e.hora, lado="C" if e.qtd > 0 else "V")
        assert atual is not None
        atual.execucoes.append(e)
        atual.caixa_pts += -e.qtd * e.preco
        pos += e.qtd
        atual.max_contratos = max(atual.max_contratos, abs(pos))
        if pos == 0:
            atual.fim = e.hora
            trades.append(atual)
            atual = None
    return trades, pos


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    caminho = args[0] if args else achar_arquivo_tr()
    if profit_aberto() and "--forcar" not in sys.argv:
        print("Profit aberto: feche antes de ler (ou use --forcar, que so copia o arquivo).")
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        copia = os.path.join(tmp, "ordens.tr")
        shutil.copy2(caminho, copia)
        execs = ler_execucoes(copia)
    trades, aberta = montar_trades(execs)
    print(f"{len(execs)} execucoes, {len(trades)} trades, posicao aberta no fim: {aberta}")
    dia_atual = None
    for t in trades:
        if t.inicio.date() != dia_atual:
            dia_atual = t.inicio.date()
            do_dia = [x for x in trades if x.inicio.date() == dia_atual]
            total = sum(x.resultado_rs for x in do_dia)
            print(f"\n{dia_atual:%d/%m/%Y}  {len(do_dia)} trades  R$ {total:,.2f}")
        assert t.fim is not None
        print(
            f"  {t.inicio:%H:%M:%S}-{t.fim:%H:%M:%S} {t.lado} {t.max_contratos:>2} ctr"
            f"  R$ {t.resultado_rs:>9,.2f}  ({len(t.execucoes)} exec)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
