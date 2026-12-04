"""Casos das regras do dia. Rodar: python -I guardiao/interface/teste_regras.py"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from regras import (FRASE_PROPOSITO, MENTOR_PADRAO, Trade, avaliar, avisos_de_estado,  # noqa: E402
                    avisos_de_hora, frases_fixas, margem_stop, motivo_da_trava, sequencia_pre_pregao)

D = datetime(2026, 12, 4)
ok = 0


def h(hh, mm, ss=0):
    return D.replace(hour=hh, minute=mm, second=ss)


def t(hh, mm, rs, setup="X"):
    return Trade(h(hh, mm), rs, setup)


def confere(nome, cond):
    global ok
    if not cond:
        print("FALHOU:", nome)
        sys.exit(1)
    ok += 1


s = avaliar([], h(9, 5))
confere("09:05 sem trade: verde, RPP", s.cor == "verde" and s.hora.setup == "RPP")
confere("contagem até o prazo da perna da RPP", s.contagem_texto == "prazo da perna da RPP" and s.contagem_seg == 300)
confere("08:50: aguarde", avaliar([], h(8, 50)).titulo == "AGUARDE")
confere("09:32: RPP ainda vale (09:10 é prazo da perna, não da entrada)", avaliar([], h(9, 32)).cor == "verde")
confere("09:05 com 1 trade na hora: cota usada", "cota" in avaliar([t(9, 2, 900)], h(9, 5)).motivo)
confere("10:20: MAV verde", avaliar([], h(10, 20)).cor == "verde")
confere("11:10: CSI ainda não", "11:30" in avaliar([], h(11, 10)).motivo)
confere("11:35: CSI verde", avaliar([], h(11, 35)).cor == "verde")
confere("12:00: trava", avaliar([], h(12, 0)).trava is not None)
confere("destravado às 12:10: amarelo", avaliar([], h(12, 10), destravado=True).cor == "amarelo")

# limites do dia
confere("1 stop: amarelo, mais um encerra", "mais um stop" in avaliar([t(9, 3, -400)], h(10, 5)).motivo)
confere("2 stops de 400: trava pela perda", motivo_da_trava([t(9, 3, -400), t(10, 4, -400)], h(10, 5)) == "perda do dia chegou a R$ 800")
confere("2 stops pequenos: trava por 2 seguidos", motivo_da_trava([t(9, 3, -200), t(10, 4, -150)], h(10, 5)) == "2 stops seguidos")
confere("stop, gain, stop: não são seguidos", motivo_da_trava([t(9, 3, -300), t(10, 4, 900), t(10, 20, -300)], h(10, 30)) == "3 trades no dia")
confere("perdas somam 800 mesmo com lucro no meio", motivo_da_trava([t(9, 3, -400), t(10, 4, 900), t(10, 20, -400)], h(10, 30)) == "perdas do dia somam R$ 800")
confere("2 trades: último trade", avaliar([t(9, 3, 300), t(10, 4, 300)], h(10, 30)).titulo == "ÚLTIMO TRADE")
confere("meta 1.700 batida", "meta" in motivo_da_trava([t(9, 3, 900), t(10, 4, 800)], h(10, 30)))
confere("1.699 não bate meta", motivo_da_trava([t(9, 3, 900), t(10, 4, 799)], h(10, 30)) is None)
confere("sem trade: stop até R$ 600", margem_stop([]) == 600)
confere("depois de −600: stop até R$ 200", margem_stop([t(9, 3, -600)]) == 200 and motivo_da_trava([t(9, 3, -600)], h(10, 5)) is None)
confere("depois de −300: stop até R$ 500", margem_stop([t(9, 3, -300)]) == 500)
confere("lucro não aumenta a margem: −400 e +900 dá R$ 400", margem_stop([t(9, 3, -400), t(10, 4, 900)]) == 400)
confere("com gain só: margem cheia de R$ 600", margem_stop([t(9, 3, 900)]) == 600)
confere("painel mostra o stop máximo", "stop até R$ 200 (100 pts)" in avaliar([t(9, 3, -600)], h(10, 5)).motivo)
s = avaliar([t(9, 3, -400), t(10, 4, -400)], h(10, 5))
confere("travado: contagem até 08:30 de amanhã", s.contagem_texto == "destrava às 08:30" and s.contagem_seg == (22 * 60 + 25) * 60)

# avisos
confere("cruzar 09:59:30 a 10:00:10 dá o aviso da 2ª hora", [k for k, _ in avisos_de_hora(h(9, 59, 30), h(10, 0, 10))] == ["2026-12-04-marco-600"])
confere("+15 min de 09:00 a 09:15 dá 1 aviso (09:10, prazo da perna)", len(avisos_de_hora(h(9, 0), h(9, 15))) == 1)
confere("tempo parado não avisa", avisos_de_hora(h(10, 0), h(10, 0)) == [])
M = MENTOR_PADRAO
um_stop = avisos_de_estado([t(9, 3, -400)], h(10, 5), mentor=M)
confere("1 stop avisa, e depois vem uma frase do mentor", [k.split("-")[3] for k, _ in um_stop] == ["stop1", "mentor"] and um_stop[1][1] in M)
confere("gain não chama o mentor", not any("mentor" in k for k, _ in avisos_de_estado([t(9, 3, 900)], h(10, 5), mentor=M)))
trava = avisos_de_estado([t(9, 3, -400), t(10, 4, -400)], h(10, 5), mentor=M)
confere("trava avisa a trava e depois o mentor", len(trava) == 2 and trava[1][1] in M)
confere("mesma semente, mesma frase (não muda a cada tick)",
        avisos_de_estado([t(9, 3, -400)], h(10, 5), mentor=M) == avisos_de_estado([t(9, 3, -400)], h(10, 6), mentor=M))
seq = sequencia_pre_pregao(M, "2026-12-04")
confere("08:50: duas do mentor e o propósito no fim", len(seq) == 3 and seq[0] in M and seq[1] in M and seq[0] != seq[1] and seq[2] == FRASE_PROPOSITO)
confere("08:50 é um marco de hora", [k for k, _ in avisos_de_hora(h(8, 49), h(8, 51))] == ["2026-12-04-marco-530"])

confere("stop falado sem valor (uma frase só, dá para gravar no site)",
        avisos_de_estado([t(9, 3, -412)], h(10, 5))[0][1] == avisos_de_estado([t(9, 3, -150)], h(10, 5))[0][1])
confere("lista para gravar tem até 30 frases", len(set(frases_fixas(M))) <= 30)
confere("trava por perda falada sem valor", "limite de perda do dia atingido" in trava[0][1])
fixas = set(frases_fixas(M))
confere("toda frase falada de um dia simulado está nas fixas (toca sem internet)",
        all(texto in fixas for dia in ([t(9, 3, -412)], [t(9, 3, -400), t(10, 4, -401)], [t(9, 3, 900), t(10, 4, 300)],
                                       [t(9, 3, -150), t(10, 4, -150)], [t(9, 3, 900), t(10, 4, 900)])
            for _, texto in avisos_de_estado(dia, h(10, 30), mentor=M))
        and all(texto in fixas for _, texto in avisos_de_hora(h(8, 0), h(12, 30)) if texto)
        and all(texto in fixas for texto in seq))
total = sum(len(f) for f in fixas)
confere(f"todas as frases somam {total} caracteres: cabem nos 10 mil grátis da ElevenLabs", total < 8000)

print(f"{ok} casos OK")
