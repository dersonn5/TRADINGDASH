"""
Regras do dia da prova que a interface do Guardiao mostra (SPEC_GUARDIAO.md FR-003, FR-015 a FR-019).

Logica pura, sem Qt: recebe os trades do dia e a hora, devolve a situacao (cor, motivo, trava,
contagem) e os avisos por regra. Os numeros seguem cockpit/lib/prova.ts (plano de 03/12/2026).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

MAX_TRADES = 3
MAX_STOPS_SEGUIDOS = 2
CORTE_PERDA_RS = 800
META_DIA_RS = 1700
CONTRATOS = 10
RS_POR_PONTO = 0.20 * CONTRATOS  # WIN: R$ 0,20 por ponto por contrato
# 04/12/2026: o stop varia por trade, ate R$ 600 (300 pts), e so as perdas consomem os R$ 800 do dia
RISCO_MAX_TRADE_RS = 600
STOP_MAX_PTS = int(RISCO_MAX_TRADE_RS / RS_POR_PONTO)  # 300
FIM_DO_DIA_MIN = 12 * 60
DESTRAVA_MIN = 8 * 60 + 30


@dataclass(frozen=True)
class Hora:
    chave: str  # "9h"
    nome: str  # "1ª hora"
    inicio: int  # minuto do dia, inclusive
    fim: int  # minuto do dia, exclusive
    setup: str  # sigla do unico setup da hora
    detalhe: str
    max_trades: int
    libera: int  # antes disso a hora ainda nao libera entrada
    ultima_entrada: int | None = None  # depois disso a hora nao aceita mais entrada


HORAS: tuple[Hora, ...] = (
    Hora("9h", "1ª hora", 540, 600, "RPP", "perna de 800 pts até 09:10 · entrada depois vale", 1, 540),
    Hora("10h", "2ª hora", 600, 660, "MAV", "até 2 trades", 2, 600),
    Hora("11h", "3ª hora", 660, 720, "CSI", "a partir das 11:30", 1, 690),
)


@dataclass
class Trade:
    hora: datetime
    resultado_rs: float
    setup: str = ""
    pontos: float | None = None

    @property
    def stop(self) -> bool:
        return self.resultado_rs < 0


@dataclass
class Situacao:
    cor: str  # "verde" | "amarelo" | "vermelho"
    titulo: str
    motivo: str
    trava: str | None
    hora: Hora | None
    trades_na_hora: int
    resultado_rs: float
    stops_seguidos: int
    margem_stop_rs: float  # maior stop permitido no proximo trade
    contagem_texto: str
    contagem_seg: int


def minuto(t: datetime) -> int:
    return t.hour * 60 + t.minute


def hora_do_pregao(t: datetime) -> Hora | None:
    m = minuto(t)
    return next((h for h in HORAS if h.inicio <= m < h.fim), None)


def stops_seguidos(trades: list[Trade]) -> int:
    n = 0
    for tr in reversed(trades):
        if not tr.stop:
            break
        n += 1
    return n


def brl(v: float, sinal: bool = True) -> str:
    s = f"{abs(v):,.0f}".replace(",", ".")
    pre = ("+" if v > 0 else "−" if v < 0 else "") if sinal else ""
    return f"{pre}R$ {s}"


def perda_consumida(trades: list[Trade]) -> float:
    """Quanto dos R$ 800 do dia ja foi: a soma das perdas (o lucro nao devolve margem)."""
    perdas = sum(-t.resultado_rs for t in trades if t.resultado_rs < 0)
    return max(perdas, -sum(t.resultado_rs for t in trades), 0)


def margem_stop(trades: list[Trade]) -> float:
    """Maior stop permitido no proximo trade: ate R$ 600 e dentro do que falta dos R$ 800."""
    return max(0.0, min(RISCO_MAX_TRADE_RS, CORTE_PERDA_RS - perda_consumida(trades)))


def motivo_da_trava(trades: list[Trade], agora: datetime) -> str | None:
    """Por que o dia acabou, ou None. A ordem e a de gravidade para o operador ler."""
    resultado = sum(t.resultado_rs for t in trades)
    consumida = perda_consumida(trades)
    if consumida >= CORTE_PERDA_RS:
        oque = "perdas do dia somam" if consumida > -resultado else "perda do dia chegou a"
        return f"{oque} {brl(consumida, False)}"
    if stops_seguidos(trades) >= MAX_STOPS_SEGUIDOS:
        return "2 stops seguidos"
    if resultado >= META_DIA_RS:
        return f"meta do dia de {brl(META_DIA_RS)} batida"
    if len(trades) >= MAX_TRADES:
        return "3 trades no dia"
    if minuto(agora) >= FIM_DO_DIA_MIN:
        return "12:00, fim da janela de operar"
    return None


# Marcos do pregao para a contagem regressiva e para os avisos de hora
MARCOS: tuple[tuple[int, str, str], ...] = (
    (530, "", ""),  # 08:50: o Guardiao toca a sequencia do mentor (sequencia_pre_pregao)
    # 09:10 e o prazo da PERNA da RPP (800 pts), nao da entrada: a entrada pode vir depois
    # (gain de 03/12 entrou 09:36). Ver cockpit/supabase/migration_rpp_0910.sql.
    (540, "abre a 1ª hora", "Começou a primeira hora. Só RPP, um trade. A perna precisa fazer oitocentos pontos até nove e dez."),
    (550, "prazo da perna da RPP", "Nove e dez. Se a perna não fez oitocentos pontos, hoje não tem RPP."),
    (600, "abre a 2ª hora", "Começou a segunda hora. Só MAV, até dois trades."),
    (660, "abre a 3ª hora", "Começou a terceira hora. CSI só a partir das onze e meia."),
    (690, "libera o CSI", "CSI liberado. Um trade."),
    (715, "", "Faltam cinco minutos para a trava do meio-dia."),
    (720, "trava às 12:00", "Meio-dia. Fim da janela de operar."),
)


def _contagem(agora: datetime, travado: bool) -> tuple[str, int]:
    if travado:
        alvo = agora.replace(hour=8, minute=30, second=0, microsecond=0)
        if agora >= alvo:
            alvo += timedelta(days=1)
        s = int((alvo - agora).total_seconds())
        return "destrava às 08:30", s
    seg_dia = agora.hour * 3600 + agora.minute * 60 + agora.second
    for m, texto, _ in MARCOS:
        if texto and seg_dia < m * 60:
            return texto, m * 60 - seg_dia
    return "pregão encerrado", 0


def avaliar(trades: list[Trade], agora: datetime, destravado: bool = False) -> Situacao:
    resultado = sum(t.resultado_rs for t in trades)
    seguidos = stops_seguidos(trades)
    h = hora_do_pregao(agora)
    na_hora = sum(1 for t in trades if h and h.inicio <= minuto(t.hora) < h.fim)
    trava = None if destravado else motivo_da_trava(trades, agora)
    texto, seg = _contagem(agora, trava is not None)
    margem = 0.0 if trava else margem_stop(trades)

    def sit(cor: str, titulo: str, motivo: str) -> Situacao:
        return Situacao(cor, titulo, motivo, trava, h, na_hora, resultado, seguidos, margem, texto, seg)

    if trava:
        return sit("vermelho", "TRAVADO", trava)
    if destravado and minuto(agora) >= FIM_DO_DIA_MIN:
        return sit("amarelo", "DESTRAVADO POR SENHA", "fora da janela de operar · registrado")
    m = minuto(agora)
    if h is None:
        return sit("amarelo", "AGUARDE", "pregão da prova abre às 09:00")
    if m < h.libera:
        return sit("amarelo", "AGUARDE", f"{h.setup} só a partir das {h.libera // 60:02d}:{h.libera % 60:02d}")
    if h.ultima_entrada is not None and m >= h.ultima_entrada:
        return sit("amarelo", "AGUARDE", f"entrada da {h.setup} só até {h.ultima_entrada // 60:02d}:{h.ultima_entrada % 60:02d} · próxima: MAV às 10h")
    if na_hora >= h.max_trades:
        return sit("amarelo", "AGUARDE", f"cota da {h.chave} usada ({na_hora}/{h.max_trades})")
    if len(trades) == MAX_TRADES - 1:
        return sit("amarelo", "ÚLTIMO TRADE", f"{h.chave} · só {h.setup} · é o último trade do dia")
    stop_txt = f"stop até {brl(margem, False)} ({margem / RS_POR_PONTO:.0f} pts)"
    if seguidos == MAX_STOPS_SEGUIDOS - 1:
        return sit("amarelo", "ATENÇÃO", f"{h.chave} · só {h.setup} · {stop_txt} · mais um stop encerra o dia")
    resta = h.max_trades - na_hora
    return sit("verde", "PODE OPERAR", f"{h.chave} · só {h.setup} · {stop_txt} · {resta} trade{'s' if resta > 1 else ''} na hora")


def avisos_de_hora(desde: datetime, ate: datetime) -> list[tuple[str, str]]:
    """Avisos dos marcos cruzados no intervalo (desde, ate]. Chave unica por dia."""
    if ate <= desde:
        return []
    a, b = desde.hour * 60 + desde.minute + desde.second / 60, ate.hour * 60 + ate.minute + ate.second / 60
    dia = ate.strftime("%Y-%m-%d")
    return [(f"{dia}-marco-{m}", fala) for m, _, fala in MARCOS if a < m <= b]


def frase_da_trava(motivo: str) -> str:
    # perda sai sem valor (pode ser R$ 812 com stop escorregado): toda frase falada e fixa,
    # e assim fica gravada no PC e toca mesmo sem internet
    if motivo.startswith("perda"):
        motivo = "limite de perda do dia atingido"
    return f"Dia encerrado: {motivo}. O Profit da prova vai travar."


def frase_do_stop(_margem: float) -> str:
    """
    Aviso do primeiro stop, sem o valor: assim e uma frase so, que o operador pode gravar no site
    da ElevenLabs e baixar (voz_baixada). O stop maximo exato fica no painel.
    """
    return "Um stop. Mais um encerra o dia. Confira no painel o stop máximo do próximo trade."


# Frases de mentor (pedido do operador, 04/12/2026): 08:50, depois de cada stop e na trava.
# O Guardiao le e edita a lista em %LOCALAPPDATA%\Guardiao\frases_mentor.txt (uma por linha);
# esta e so a lista inicial.
MENTOR_PADRAO = [
    "Faz seis anos que você está nessa. Lembre-se: é um dia após o outro. Hoje é apenas um dia dentro "
    "de uma amostragem maior. Não se esqueça disso. Brigar contra o mercado te deixa mais longe do seu objetivo.",
    "Você não precisa operar todo movimento. Você precisa operar o seu setup, e só ele.",
    "O stop é o custo do negócio. Aceite, respire e siga o plano.",
    "Esperar o setup também é trabalho. A paciência paga melhor que a pressa.",
    "Proteja o capital primeiro. O lucro vem como consequência da disciplina.",
]
MARCO_MENTOR = 530  # 08:50: sequencia do mentor antes do pregao


def frase_do_mentor(mentor: list[str], semente: str) -> str:
    """Uma frase da lista, sempre a mesma para a mesma semente (dia + trade): nao repete no clique."""
    lista = mentor or [FRASE_PROPOSITO]
    return lista[int(hashlib_hex(semente), 16) % len(lista)]


def sequencia_pre_pregao(mentor: list[str], dia: str) -> list[str]:
    """08:50: ate duas frases do mentor (rodando por dia) e o proposito para fechar."""
    if not mentor:
        return [FRASE_PROPOSITO]
    i = int(hashlib_hex(dia), 16) % len(mentor)
    escolhidas = [mentor[i]] + ([mentor[(i + 1) % len(mentor)]] if len(mentor) > 1 else [])
    return escolhidas + [FRASE_PROPOSITO]


def hashlib_hex(s: str) -> str:
    import hashlib
    return hashlib.sha1(s.encode()).hexdigest()


FRASE_ULTIMO = "Atenção: próximo trade é o último do dia."
FRASE_PORTAO = "Faça a pré-sessão. O Profit da prova foi fechado."
FRASE_DESTRAVOU = "Destravado por senha. Fica registrado."
FRASE_TESTE = "Guardião ligado. Esta é a voz dos avisos."
FRASE_PROFIT_BLOQUEADO = "O Profit está travado até amanhã, às oito e meia."
FRASE_FECHE_PROFIT = "Dia encerrado. Zere a posição e feche o Profit."
# Pedido do operador (04/12/2026): ao abrir o Guardiao e no fim da sequencia das 08:50
FRASE_PROPOSITO = ("Lembre-se do seu propósito. Lembre-se dos momentos e das pessoas pelas quais "
                   "você luta todos os dias para fazer isso dar certo.")


def frases_fixas(mentor: list[str] | None = None) -> list[str]:
    """Toda frase que o Guardiao fala: a voz grava todas ao abrir e depois toca sem internet."""
    travas = ["2 stops seguidos", "3 trades no dia", f"meta do dia de {brl(META_DIA_RS)} batida",
              "12:00, fim da janela de operar", "perda"]
    return ([FRASE_PROPOSITO, FRASE_TESTE] + list(mentor or []) + [fala for _, _, fala in MARCOS if fala]
            + [frase_da_trava(m) for m in travas]
            + [FRASE_ULTIMO, FRASE_PORTAO, FRASE_DESTRAVOU, FRASE_PROFIT_BLOQUEADO, FRASE_FECHE_PROFIT]
            + [frase_do_stop(0)])


def avisos_de_estado(trades: list[Trade], agora: datetime, destravado: bool = False,
                     mentor: list[str] | None = None) -> list[tuple[str, str]]:
    """Avisos que dependem dos trades. A chave muda a cada trade, entao cada aviso sai uma vez."""
    dia = agora.strftime("%Y-%m-%d")
    n = len(trades)
    out: list[tuple[str, str]] = []
    trava = None if destravado else motivo_da_trava(trades, agora)
    if trava:
        out.append((f"{dia}-trava-{n}-{trava}", frase_da_trava(trava)))
        out.append((f"{dia}-mentor-trava-{n}", frase_do_mentor(mentor or [], f"{dia}-trava-{n}")))
        return out
    if n == MAX_TRADES - 1:
        out.append((f"{dia}-ultimo-{n}", FRASE_ULTIMO))
    if stops_seguidos(trades) == MAX_STOPS_SEGUIDOS - 1:
        out.append((f"{dia}-stop1-{n}", frase_do_stop(margem_stop(trades))))
    if trades and trades[-1].stop:
        out.append((f"{dia}-mentor-{n}", frase_do_mentor(mentor or [], f"{dia}-stop-{n}")))
    return out
