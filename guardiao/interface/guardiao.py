"""
Guardiao da prova: interface no Windows (SPEC_GUARDIAO.md FR-004a, FR-015 a FR-020).

Estado atual: SIMULACAO. Os trades vem dos botoes "simular"; nada le o Profit, nada fecha
programa, nada fala com o Supabase. A fonte de dados real (Fase 1) entra no lugar de
FonteSimulada sem mexer na tela.

Processo:
  Guardiao.exe            -> vigia: abre o painel (--painel) e reabre se ele cair
  Guardiao.exe --painel   -> o programa com bandeja e painel
Uma instancia so: abrir de novo so mostra o painel que ja esta aberto.
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import logging
import os
import subprocess
import sys
import time
import webbrowser
from datetime import datetime, timedelta
from logging.handlers import RotatingFileHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import regras as R  # noqa: E402

APP = "Guardiao"
COCKPIT = "https://tradingdash-psi.vercel.app"
PASTA_DADOS = Path(os.environ.get("LOCALAPPDATA", Path.home())) / APP
LOG = PASTA_DADOS / "guardiao.log"
CHAVE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
NOME_SERVIDOR = "GuardiaoProva-painel"

# Voz Dora: o venv do Kokoro do cockpit (cockpit/SPEC_VOZ_KOKORO.md) e os arquivos do motor
KOKORO_PYTHON = r"C:\Users\Pc\kokoro-voz\Scripts\python.exe"
if getattr(sys, "frozen", False):
    _BASE = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    ARQUIVOS_MOTOR_VOZ = [_BASE / "voz_worker.py", _BASE / "pronuncia.py"]
else:
    _AQUI = Path(__file__).resolve().parent
    ARQUIVOS_MOTOR_VOZ = [_AQUI / "voz_worker.py", _AQUI.parent.parent / "tools" / "voz" / "pronuncia.py"]

# Senha de destravar (FR-004a). Prototipo: 1234. So o hash fica no codigo.
SAL = b"guardiao-prova-v1"
HASH_SENHA = hashlib.pbkdf2_hmac("sha256", b"1234", SAL, 200_000).hex()

log = logging.getLogger(APP)

# Como a Francisca deve ler o que nao e palavra portuguesa (o texto na tela nao muda)
PRONUNCIA_FRANCISCA = [("RPP", "érre pê pê"), ("MAV", "máv"), ("CSI", "cê ésse í"), ("pts", "pontos"),
                       ("Profit", "Prófit")]


VOZ_ENV = PASTA_DADOS / "voz.env"
MODELO_VOZ_ENV = """# Voz do Guardiao pela ElevenLabs. Este arquivo fica so no seu PC (nunca vai para o git).
# 1. Crie a conta gratis em elevenlabs.io
# 2. Chave: Developers > API Keys > Create (permissao Text to Speech basta)
# 3. Voz: Voices > Voice Library, escolha ouvindo, "Add to my voices", copie o Voice ID
# Salve o arquivo: o Guardiao percebe sozinho em ate 5 s e regrava as frases na voz nova.
ELEVENLABS_API_KEY=
ELEVENLABS_VOICE_ID=
# opcionais
ELEVENLABS_MODEL=eleven_multilingual_v2
ELEVENLABS_STABILITY=0.5
"""
MENTOR_TXT = PASTA_DADOS / "frases_mentor.txt"


def ler_config_eleven() -> dict | None:
    """Chave e voz da ElevenLabs do voz.env, ou None se nao configurado."""
    if not VOZ_ENV.exists():
        return None
    valores = {}
    for linha in VOZ_ENV.read_text(encoding="utf-8-sig", errors="ignore").splitlines():  # -sig: aceita BOM
        if "=" in linha and not linha.lstrip().startswith("#"):
            k, _, v = linha.partition("=")
            valores[k.strip()] = v.strip().strip('"').strip("'")
    chave, voz_id = valores.get("ELEVENLABS_API_KEY", ""), valores.get("ELEVENLABS_VOICE_ID", "")
    if not chave or not voz_id:
        return None
    try:
        estab = min(1.0, max(0.0, float(valores.get("ELEVENLABS_STABILITY", "0.5"))))
    except ValueError:
        estab = 0.5
    return {"chave": chave, "voz": voz_id, "modelo": valores.get("ELEVENLABS_MODEL") or "eleven_multilingual_v2",
            "estabilidade": estab}


def ler_mentor() -> list[str]:
    """Frases do mentor, uma por linha (# comenta). Cria o arquivo com a lista inicial na 1a vez."""
    if not MENTOR_TXT.exists():
        PASTA_DADOS.mkdir(parents=True, exist_ok=True)
        MENTOR_TXT.write_text(
            "# Frases do mentor: uma por linha. Tocam as 08:50, depois de cada stop e na trava.\n"
            "# Salve o arquivo: o Guardiao percebe sozinho e grava a voz das frases novas.\n\n"
            + "\n".join(R.MENTOR_PADRAO) + "\n", encoding="utf-8")
    return [l.strip() for l in MENTOR_TXT.read_text(encoding="utf-8-sig", errors="ignore").splitlines()
            if l.strip() and not l.lstrip().startswith("#")]


PASTA_BAIXADA = PASTA_DADOS / "voz_baixada"
MAPA_BAIXADA = PASTA_BAIXADA / "numeros.json"  # frase -> numero (fixo: frase nova ganha o proximo)
EXTENSOES_AUDIO = (".mp3", ".wav", ".m4a", ".ogg")


def arquivo_baixado(n: int) -> Path | None:
    for nome in (f"{n:02d}", str(n)):
        for ext in EXTENSOES_AUDIO:
            p = PASTA_BAIXADA / (nome + ext)
            if p.exists():
                return p
    return None


def atualizar_lista_baixada(frases: list[str]) -> dict[str, int]:
    """
    Numera as frases e escreve LISTA.txt na pasta voz_baixada: o operador grava cada uma no site
    da ElevenLabs (ou onde quiser), baixa e salva como 01.mp3, 02.mp3... O numero de uma frase
    nunca muda; frase nova entra no fim.
    """
    PASTA_BAIXADA.mkdir(parents=True, exist_ok=True)
    try:
        mapa = json.loads(MAPA_BAIXADA.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        mapa = {}
    usadas = list(dict.fromkeys(" ".join(f.split()) for f in frases))
    prox = max(mapa.values(), default=0) + 1
    for f in usadas:
        if f not in mapa:
            mapa[f], prox = prox, prox + 1
    MAPA_BAIXADA.write_text(json.dumps(mapa, ensure_ascii=False, indent=1), encoding="utf-8")
    feitas = sum(1 for f in usadas if arquivo_baixado(mapa[f]))
    linhas = [
        "VOZ GRAVADA NO SITE - Guardiao",
        "",
        "1. No site da ElevenLabs (Text to Speech), escolha a voz e use SEMPRE a mesma.",
        "2. Cole uma frase por vez, gere, baixe o MP3.",
        "3. Salve nesta pasta com o numero da frase: 01.mp3, 02.mp3 ... (o nome que o site da nao serve).",
        "4. Pronto: o Guardiao percebe sozinho. Frase sem arquivo continua com a voz automatica.",
        "",
        f"Gravadas: {feitas} de {len(usadas)}",
        "",
    ] + [f"{mapa[f]:02d}  {'[OK]' if arquivo_baixado(mapa[f]) else '[  ]'}  {f}" for f in sorted(usadas, key=lambda x: mapa[x])]
    (PASTA_BAIXADA / "LISTA.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return mapa


def fala_francisca(texto: str) -> str:
    import re
    texto = re.sub(r"[+−-]?R\$\s?([\d.]+)", lambda m: m.group(1).replace(".", "") + " reais", texto)
    for termo, fala in PRONUNCIA_FRANCISCA:
        texto = re.sub(rf"(?<![\wÀ-ÿ]){re.escape(termo)}(?![\wÀ-ÿ])", fala, texto)
    return texto


def configurar_log():
    PASTA_DADOS.mkdir(parents=True, exist_ok=True)
    h = RotatingFileHandler(LOG, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(h)
    log.setLevel(logging.INFO)


def comando_proprio(*args: str) -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, *args]
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    return [str(pythonw if pythonw.exists() else exe), str(Path(__file__).resolve()), *args]


# ======================================================================================
# Vigia: reabre o painel se ele cair. Saida normal (Sair no menu) devolve 0 e encerra.
# ======================================================================================
def vigia():
    configurar_log()
    quedas: list[float] = []
    while True:
        log.info("vigia: abrindo o painel")
        rc = subprocess.call(comando_proprio("--painel"))
        if rc == 0:
            log.info("vigia: painel saiu normalmente")
            return
        agora = time.time()
        quedas = [q for q in quedas if agora - q < 600] + [agora]
        log.error("vigia: painel caiu (codigo %s), queda %d em 10 min", rc, len(quedas))
        if len(quedas) >= 5:
            ctypes.windll.user32.MessageBoxW(
                None, f"O Guardião caiu 5 vezes em 10 minutos e parou.\n\nLog: {LOG}", "Guardião", 0x10)
            return
        time.sleep(3)


# ======================================================================================
# Painel (Qt)
# ======================================================================================
def painel():
    configurar_log()
    from PySide6.QtCore import (QEasingCurve, QObject, QPoint, QPointF, QPropertyAnimation, QRectF, QSettings, Qt,
                                QTimer, QUrl, Signal)
    from PySide6.QtGui import (QAction, QColor, QDesktopServices, QFont, QFontDatabase, QIcon, QPainter,
                               QPainterPath, QPalette, QPen, QPixmap)
    from PySide6.QtNetwork import QLocalServer, QLocalSocket
    from PySide6.QtWidgets import (QApplication, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QLayout,
                                   QLineEdit, QMenu, QPushButton, QSizePolicy, QSystemTrayIcon, QVBoxLayout,
                                   QWidget)

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName(APP)

    # ---- uma instancia so ----
    sock = QLocalSocket()
    sock.connectToServer(NOME_SERVIDOR)
    if "--icone" not in sys.argv and sock.waitForConnected(400):
        sock.write(b"mostrar")
        sock.waitForBytesWritten(400)
        sock.disconnectFromServer()
        log.info("painel: ja havia um aberto, pedi para mostrar")
        return 0

    def erro_nao_tratado(tipo, valor, tb):
        log.error("erro nao tratado", exc_info=(tipo, valor, tb))

    sys.excepthook = erro_nao_tratado

    # ---- paleta (cockpit, tema escuro) ----
    BG, S1, S2, BD, LN = "#000000", "#0A0E10", "#121A1E", "#1B252A", "#141C20"
    TX, TX2, TX3, AC = "#EAF7FA", "#9DB2B9", "#657A81", "#22D3EE"
    COR = {"verde": "#34D399", "amarelo": "#F5B53D", "vermelho": "#F87171"}
    POS, NEG = "#34D399", "#F87171"

    familias = set(QFontDatabase.families())
    SANS = next((f for f in ("Segoe UI Variable Text", "Segoe UI") if f in familias), "Arial")
    MONO = next((f for f in ("Cascadia Mono", "Cascadia Code", "Consolas") if f in familias), "Courier New")

    def fonte(tam: float, peso=QFont.Weight.Normal, mono=False) -> QFont:
        f = QFont(MONO if mono else SANS)
        f.setPointSizeF(tam)
        f.setWeight(peso)
        return f

    def rotulo(texto="", tam=9.0, cor=TX, peso=QFont.Weight.Normal, mono=False) -> QLabel:
        lb = QLabel(texto)
        lb.setFont(fonte(tam, peso, mono))
        lb.setStyleSheet(f"color:{cor}; background:transparent;")
        return lb

    def hhmmss(seg: int) -> str:
        return f"{seg // 3600:d}:{(seg % 3600) // 60:02d}:{seg % 60:02d}"

    config = QSettings(APP, "Prova")

    # ---------------------------------------------------------------- fonte de dados
    class FonteSimulada:
        """Trades e relogio de mentira. A Fase 1 troca por leitura do Profit + Supabase."""
        nome = "simulação"

        def __init__(self):
            # relogio = hora de verdade (o "+15 min" so adianta para teste). Comecava sempre em
            # 09:05: aberto as 08:00, o Guardiao chegava as "12:00" as 10:55 e travava o Profit
            # no meio do pregao.
            self.base_real = datetime.now()
            self.base_sim = self.base_real
            self.trades: list[R.Trade] = []
            self.destravado = False

        def agora(self) -> datetime:
            return self.base_sim + (datetime.now() - self.base_real)

        def avancar(self, minutos: int):
            self.base_sim += timedelta(minutes=minutos)

        def _trade(self, rs: float):
            agora = self.agora()
            h = R.hora_do_pregao(agora)
            self.trades.append(R.Trade(agora, rs, h.setup if h else "—", rs / R.RS_POR_PONTO))

        def gain(self):
            self._trade(900)

        def stop(self):
            # stop de 200 pts (R$ 400), ou menor se a margem do dia nao comportar
            self._trade(-min(400, R.margem_stop(self.trades)))

        def zerar(self):
            self.trades.clear()
            self.destravado = False

    fonte_dados = FonteSimulada()

    # ---------------------------------------------------------------- icone
    def desenhar_icone(cor: str, tam=64) -> QIcon:
        pm = QPixmap(tam, tam)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        s = tam / 64
        escudo = QPainterPath()
        escudo.moveTo(32 * s, 3 * s)
        escudo.lineTo(57 * s, 12 * s)
        escudo.cubicTo(57 * s, 36 * s, 48 * s, 52 * s, 32 * s, 61 * s)
        escudo.cubicTo(16 * s, 52 * s, 7 * s, 36 * s, 7 * s, 12 * s)
        escudo.closeSubpath()
        p.fillPath(escudo, QColor(COR[cor]))
        p.setPen(QPen(QColor(BG), 2.5 * s))
        p.drawPath(escudo)
        p.setPen(QColor(BG))
        f = QFont(SANS)
        f.setPixelSize(int(30 * s))
        f.setWeight(QFont.Weight.Black)
        p.setFont(f)
        p.drawText(QRectF(0, 4 * s, tam, tam), Qt.AlignmentFlag.AlignCenter, "G")
        p.end()
        return QIcon(pm)

    if "--icone" in sys.argv:  # usado pelo build: grava o escudo em PNG para o .exe
        desenhar_icone("verde", 256).pixmap(256, 256).save(sys.argv[sys.argv.index("--icone") + 1])
        return 0

    # ---------------------------------------------------------------- widgets desenhados
    class Pontos(QWidget):
        """Bolinhas de x/y (trades usados, stops seguidos)."""

        def __init__(self, total: int, cor_cheia: str):
            super().__init__()
            self.total, self.cheias, self.cor = total, 0, cor_cheia
            self.setFixedSize(total * 16, 14)

        def definir(self, n: int):
            self.cheias = n
            self.update()

        def paintEvent(self, _):
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            for i in range(self.total):
                r = QRectF(i * 16 + 1, 1, 12, 12)
                if i < self.cheias:
                    p.setBrush(QColor(self.cor))
                    p.setPen(Qt.PenStyle.NoPen)
                else:
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.setPen(QPen(QColor(TX3), 1.4))
                p.drawEllipse(r)

    class BarraDia(QWidget):
        """Resultado do dia entre o corte (−800) e a meta (+1.700)."""

        def __init__(self):
            super().__init__()
            self.valor = 0.0
            self.setMinimumHeight(34)
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        def definir(self, v: float):
            self.valor = v
            self.update()

        def paintEvent(self, _):
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            w = self.width()
            lo, hi = -R.CORTE_PERDA_RS, R.META_DIA_RS
            x = lambda v: 2 + (min(max(v, lo), hi) - lo) / (hi - lo) * (w - 4)  # noqa: E731
            trilho = QRectF(2, 6, w - 4, 8)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(S2))
            p.drawRoundedRect(trilho, 4, 4)
            x0, xv = x(0), x(self.valor)
            if self.valor:
                cor = QColor(POS if self.valor > 0 else NEG)
                p.setBrush(cor)
                p.drawRoundedRect(QRectF(min(x0, xv), 6, abs(xv - x0), 8), 4, 4)
            p.setPen(QPen(QColor(TX2), 1.5))
            p.drawLine(QPointF(x0, 3), QPointF(x0, 17))
            p.setFont(fonte(7.5, mono=True))
            p.setPen(QColor(NEG))
            p.drawText(QRectF(2, 18, 80, 14), Qt.AlignmentFlag.AlignLeft, "−800")
            p.setPen(QColor(TX3))
            p.drawText(QRectF(x0 - 20, 18, 40, 14), Qt.AlignmentFlag.AlignCenter, "0")
            p.setPen(QColor(POS))
            p.drawText(QRectF(w - 82, 18, 80, 14), Qt.AlignmentFlag.AlignRight, "+1.700")

    class ChipHora(QFrame):
        def __init__(self, h: R.Hora):
            super().__init__()
            self.h = h
            lay = QVBoxLayout(self)
            lay.setContentsMargins(8, 5, 8, 5)
            lay.setSpacing(0)
            self.l1 = rotulo(f"{h.chave}  {h.setup}", 9, TX, QFont.Weight.DemiBold)
            self.l2 = rotulo("", 7.5, TX3, mono=True)
            lay.addWidget(self.l1)
            lay.addWidget(self.l2)

        def definir(self, estado: str, usados: int):
            self.l2.setText(f"{usados}/{self.h.max_trades} trade{'s' if self.h.max_trades > 1 else ''}")
            borda, fundo, cor = {
                "atual": (AC, "rgba(34,211,238,0.10)", TX),
                "passada": (LN, "transparent", TX3),
                "futura": (BD, "transparent", TX2),
            }[estado]
            self.setStyleSheet(f"ChipHora{{border:1px solid {borda}; border-radius:8px; background:{fundo};}}")
            self.l1.setStyleSheet(f"color:{cor}; background:transparent;")

    def botao(texto: str, primario=False, perigo=False) -> QPushButton:
        b = QPushButton(texto)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setFont(fonte(9, QFont.Weight.DemiBold if primario else QFont.Weight.Normal))
        if primario:
            cor_fundo, cor_texto, hover = (NEG if perigo else AC), BG, ("#FCA5A5" if perigo else "#67E8F9")
            b.setStyleSheet(
                f"QPushButton{{background:{cor_fundo}; color:{cor_texto}; border:none; border-radius:8px; padding:8px 16px;}}"
                f"QPushButton:hover{{background:{hover};}}")
        else:
            b.setStyleSheet(
                f"QPushButton{{background:{S2}; color:{TX}; border:1px solid {BD}; border-radius:8px; padding:6px 12px;}}"
                f"QPushButton:hover{{border-color:{AC};}}")
        return b

    def mini_botao(texto: str) -> QPushButton:
        b = QPushButton(texto)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setFont(fonte(8))
        b.setStyleSheet(
            f"QPushButton{{background:{S2}; color:{TX2}; border:1px solid {BD}; border-radius:6px; padding:3px 8px;}}"
            f"QPushButton:hover{{color:{TX}; border-color:{AC};}}")
        return b

    def icone_botao(texto: str, dica: str) -> QPushButton:
        b = QPushButton(texto)
        b.setToolTip(dica)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setFixedSize(24, 22)
        b.setFont(fonte(10))
        b.setStyleSheet(
            f"QPushButton{{background:transparent; color:{TX3}; border:none; border-radius:5px;}}"
            f"QPushButton:hover{{background:{S2}; color:{TX};}}")
        return b

    # ---------------------------------------------------------------- painel flutuante
    class Painel(QWidget):
        simular = Signal(str)

        def __init__(self):
            super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                             | Qt.WindowType.Tool)
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            self.setWindowTitle("Guardião")
            self._arraste: QPoint | None = None
            self.compacto = config.value("compacto", False, type=bool)

            fora = QVBoxLayout(self)
            fora.setContentsMargins(14, 14, 14, 14)
            self.cartao = QFrame()
            self.cartao.setObjectName("cartao")
            self.cartao.setStyleSheet(f"#cartao{{background:{S1}; border:1px solid {BD}; border-radius:14px;}}")
            sombra = QGraphicsDropShadowEffect(self)
            sombra.setBlurRadius(28)
            sombra.setOffset(0, 6)
            sombra.setColor(QColor(0, 0, 0, 170))
            self.cartao.setGraphicsEffect(sombra)
            fora.addWidget(self.cartao)

            lay = QVBoxLayout(self.cartao)
            lay.setContentsMargins(14, 10, 14, 12)
            lay.setSpacing(10)

            # topo
            topo = QHBoxLayout()
            topo.setSpacing(6)
            self.icone = QLabel()
            self.icone.setFixedSize(18, 18)
            topo.addWidget(self.icone)
            topo.addWidget(rotulo("GUARDIÃO", 9.5, TX, QFont.Weight.Bold))
            self.tag = rotulo(fonte_dados.nome.upper(), 7, AC, QFont.Weight.Bold)
            self.tag.setStyleSheet(f"color:{AC}; background:rgba(34,211,238,0.10); border-radius:4px; padding:1px 5px;")
            topo.addWidget(self.tag)
            topo.addStretch()
            self.relogio = rotulo("", 9.5, TX2, mono=True)
            topo.addWidget(self.relogio)
            b_comp = icone_botao("▭", "Modo compacto (ou duplo clique no topo)")
            b_comp.clicked.connect(self.alternar_compacto)
            b_esc = icone_botao("–", "Esconder (volta pelo ícone da bandeja)")
            b_esc.clicked.connect(self.hide)
            topo.addWidget(b_comp)
            topo.addWidget(b_esc)
            lay.addLayout(topo)

            # faixa de estado
            self.faixa = QFrame()
            fl = QVBoxLayout(self.faixa)
            fl.setContentsMargins(12, 8, 12, 9)
            fl.setSpacing(1)
            self.l_titulo = rotulo("", 13, TX, QFont.Weight.Bold)
            self.l_motivo = rotulo("", 9, TX)
            self.l_motivo.setWordWrap(True)
            fl.addWidget(self.l_titulo)
            fl.addWidget(self.l_motivo)
            lay.addWidget(self.faixa)

            # corpo (some no compacto)
            self.corpo = QWidget()
            corpo = QVBoxLayout(self.corpo)
            corpo.setContentsMargins(0, 0, 0, 0)
            corpo.setSpacing(12)

            linha_hora = QHBoxLayout()
            col = QVBoxLayout()
            col.setSpacing(0)
            self.l_hora = rotulo("", 17, TX, QFont.Weight.Bold)
            self.l_detalhe = rotulo("", 8.5, TX3)
            self.l_detalhe.setWordWrap(True)
            col.addWidget(self.l_hora)
            col.addWidget(self.l_detalhe)
            linha_hora.addLayout(col, 1)
            col2 = QVBoxLayout()
            col2.setSpacing(0)
            self.l_cont = rotulo("", 17, TX, QFont.Weight.DemiBold, mono=True)
            self.l_cont.setAlignment(Qt.AlignmentFlag.AlignRight)
            self.l_cont_txt = rotulo("", 8, TX3)
            self.l_cont_txt.setAlignment(Qt.AlignmentFlag.AlignRight)
            col2.addWidget(self.l_cont)
            col2.addWidget(self.l_cont_txt)
            linha_hora.addLayout(col2)
            corpo.addLayout(linha_hora)

            chips = QHBoxLayout()
            chips.setSpacing(6)
            self.chips = [ChipHora(h) for h in R.HORAS]
            for c in self.chips:
                chips.addWidget(c)
            corpo.addLayout(chips)

            cont = QHBoxLayout()
            cont.setSpacing(18)
            for titulo, attr, total, cor in (("Trades", "p_trades", R.MAX_TRADES, AC),
                                             ("Stops seguidos", "p_stops", R.MAX_STOPS_SEGUIDOS, NEG)):
                c = QVBoxLayout()
                c.setSpacing(3)
                c.addWidget(rotulo(titulo.upper(), 7.5, TX3, QFont.Weight.DemiBold))
                l = QHBoxLayout()
                l.setSpacing(6)
                pts = Pontos(total, cor)
                setattr(self, attr, pts)
                lb = rotulo("", 9, TX2, mono=True)
                setattr(self, attr + "_txt", lb)
                l.addWidget(pts)
                l.addWidget(lb)
                l.addStretch()
                c.addLayout(l)
                cont.addLayout(c)
            cont.addStretch()
            c = QVBoxLayout()
            c.setSpacing(1)
            t = rotulo("STOP MÁXIMO AGORA", 7.5, TX3, QFont.Weight.DemiBold)
            t.setAlignment(Qt.AlignmentFlag.AlignRight)
            c.addWidget(t)
            self.l_margem = rotulo("", 11, TX, QFont.Weight.Bold, mono=True)
            self.l_margem.setAlignment(Qt.AlignmentFlag.AlignRight)
            c.addWidget(self.l_margem)
            cont.addLayout(c)
            corpo.addLayout(cont)

            dia = QVBoxLayout()
            dia.setSpacing(2)
            cab = QHBoxLayout()
            cab.addWidget(rotulo("RESULTADO DO DIA", 7.5, TX3, QFont.Weight.DemiBold))
            cab.addStretch()
            self.l_result = rotulo("", 11, TX, QFont.Weight.Bold, mono=True)
            cab.addWidget(self.l_result)
            dia.addLayout(cab)
            self.barra = BarraDia()
            dia.addWidget(self.barra)
            corpo.addLayout(dia)

            self.lista = QVBoxLayout()
            self.lista.setSpacing(3)
            corpo.addWidget(rotulo("TRADES DE HOJE", 7.5, TX3, QFont.Weight.DemiBold))
            corpo.addLayout(self.lista)

            rod = QHBoxLayout()
            rod.addWidget(rotulo(f"{R.CONTRATOS} contratos · stop até {R.brl(R.RISCO_MAX_TRADE_RS, False)} por trade", 8, TX3))
            rod.addStretch()
            self.l_ligacao = rotulo("", 8, TX3)
            rod.addWidget(self.l_ligacao)
            corpo.addLayout(rod)

            proposito = rotulo(f"“{R.FRASE_PROPOSITO}”", 8.5, TX2)
            proposito.setWordWrap(True)
            f = proposito.font()
            f.setItalic(True)
            proposito.setFont(f)
            proposito.setStyleSheet(f"color:{TX2}; background:transparent; border-left:2px solid {AC}; padding:2px 0 2px 8px;")
            corpo.addWidget(proposito)

            sim = QHBoxLayout()
            sim.setSpacing(4)
            sim.addWidget(rotulo("simular", 7.5, TX3))
            for texto, chave in (("+ gain", "gain"), ("+ stop", "stop"), ("+15 min", "tempo"),
                                 ("portão", "portao"), ("zerar", "zerar")):
                b = mini_botao(texto)
                b.clicked.connect(lambda _=False, k=chave: self.simular.emit(k))
                sim.addWidget(b)
            sim.addStretch()
            corpo.addLayout(sim)

            lay.addWidget(self.corpo)
            self.cartao.setFixedWidth(372)
            fora.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)  # a janela segue o conteudo
            self.aplicar_compacto()
            pos = config.value("posicao")
            if isinstance(pos, QPoint) and QApplication.screenAt(pos + QPoint(40, 20)) is not None:
                self.move(pos)
            else:
                tela = QApplication.primaryScreen().availableGeometry()
                self.move(tela.right() - 410, tela.top() + 40)

        # --- compacto / arraste ---
        def alternar_compacto(self):
            self.compacto = not self.compacto
            config.setValue("compacto", self.compacto)
            self.aplicar_compacto()

        def aplicar_compacto(self):
            self.corpo.setVisible(not self.compacto)
            self.adjustSize()

        def mousePressEvent(self, ev):
            if ev.button() == Qt.MouseButton.LeftButton:
                self._arraste = ev.globalPosition().toPoint() - self.frameGeometry().topLeft()

        def mouseMoveEvent(self, ev):
            if self._arraste is not None:
                self.move(ev.globalPosition().toPoint() - self._arraste)

        def mouseReleaseEvent(self, _):
            if self._arraste is not None:
                config.setValue("posicao", self.pos())
            self._arraste = None

        def mouseDoubleClickEvent(self, ev):
            if ev.position().y() < 50:
                self.alternar_compacto()

        # --- atualizar ---
        def mostrar(self, s: R.Situacao, agora: datetime, trades: list[R.Trade]):
            cor = COR[s.cor]
            self.icone.setPixmap(desenhar_icone(s.cor, 36).pixmap(18, 18))
            self.relogio.setText(agora.strftime("%H:%M:%S"))
            q = QColor(cor)
            self.faixa.setStyleSheet(
                f"QFrame{{background:rgba({q.red()},{q.green()},{q.blue()},0.13);"
                f"border:1px solid rgba({q.red()},{q.green()},{q.blue()},0.55); border-radius:10px;}}")
            self.l_titulo.setText(s.titulo)
            self.l_titulo.setStyleSheet(f"color:{cor}; background:transparent; border:none;")
            self.l_motivo.setText(s.motivo)
            self.l_motivo.setStyleSheet(f"color:{TX}; background:transparent; border:none;")

            if s.hora:
                self.l_hora.setText(f"{s.hora.chave} · só {s.hora.setup}")
                self.l_detalhe.setText(f"{s.hora.nome} · {s.hora.detalhe}")
            else:
                self.l_hora.setText("Fora da janela")
                self.l_detalhe.setText("opera das 09:00 às 12:00")
            self.l_cont.setText(hhmmss(s.contagem_seg))
            self.l_cont_txt.setText(s.contagem_texto)

            m = R.minuto(agora)
            for c in self.chips:
                usados = sum(1 for t in trades if c.h.inicio <= R.minuto(t.hora) < c.h.fim)
                estado = "atual" if c.h.inicio <= m < c.h.fim else "passada" if m >= c.h.fim else "futura"
                c.definir(estado, usados)

            self.p_trades.definir(len(trades))
            self.p_trades_txt.setText(f"{len(trades)}/{R.MAX_TRADES}")
            self.p_stops.definir(s.stops_seguidos)
            self.p_stops_txt.setText(f"{s.stops_seguidos}/{R.MAX_STOPS_SEGUIDOS}")
            if s.trava:
                self.l_margem.setText("—")
                self.l_margem.setStyleSheet(f"color:{TX3}; background:transparent;")
            else:
                pts = s.margem_stop_rs / R.RS_POR_PONTO
                self.l_margem.setText(f"{R.brl(s.margem_stop_rs, False)} · {pts:.0f} pts")
                cor_m = TX if s.margem_stop_rs >= R.RISCO_MAX_TRADE_RS else COR["amarelo"]
                self.l_margem.setStyleSheet(f"color:{cor_m}; background:transparent;")

            self.l_result.setText(R.brl(s.resultado_rs))
            self.l_result.setStyleSheet(
                f"color:{POS if s.resultado_rs > 0 else NEG if s.resultado_rs < 0 else TX}; background:transparent;")
            self.barra.definir(s.resultado_rs)

            assinatura = tuple((t.hora, t.resultado_rs) for t in trades)
            if assinatura != getattr(self, "_assinatura", None):
                self._assinatura = assinatura
                while self.lista.count():
                    w = self.lista.takeAt(0).widget()
                    if w:
                        w.deleteLater()
                if not trades:
                    self.lista.addWidget(rotulo("nenhum trade ainda", 8.5, TX3))
                for t in trades:
                    linha = QWidget()
                    hl = QHBoxLayout(linha)
                    hl.setContentsMargins(8, 4, 8, 4)
                    linha.setStyleSheet(f"background:{S2}; border-radius:6px;")
                    hl.addWidget(rotulo(t.hora.strftime("%H:%M"), 8.5, TX2, mono=True))
                    hl.addWidget(rotulo(t.setup, 8.5, TX, QFont.Weight.DemiBold))
                    hl.addStretch()
                    if t.pontos is not None:
                        hl.addWidget(rotulo(f"{t.pontos:+.0f} pts", 8.5, TX2, mono=True))
                    hl.addWidget(rotulo(R.brl(t.resultado_rs), 8.5, POS if t.resultado_rs > 0 else NEG,
                                        QFont.Weight.Bold, mono=True))
                    self.lista.addWidget(linha)
                self.adjustSize()

            self.l_ligacao.setText(f"● {fonte_dados.nome}")
            self.l_ligacao.setStyleSheet(f"color:{AC}; background:transparent;")

    # ---------------------------------------------------------------- telas cheias
    class TelaAlerta(QWidget):
        """Fundo escuro na tela inteira com um cartao no meio (trava, portao)."""

        def __init__(self, cor: str, titulo: str, linhas: list[tuple[str, float, str]]):
            super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                             | Qt.WindowType.Tool)
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            self.setGeometry(QApplication.primaryScreen().geometry())
            fora = QVBoxLayout(self)
            fora.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.cartao = QFrame()
            self.cartao.setObjectName("c")
            self.cartao.setFixedWidth(560)
            self.cartao.setStyleSheet(f"#c{{background:{S1}; border:2px solid {cor}; border-radius:18px;}}")
            fora.addWidget(self.cartao)
            self.lay = QVBoxLayout(self.cartao)
            self.lay.setContentsMargins(36, 30, 36, 28)
            self.lay.setSpacing(8)
            ic = QLabel()
            ic.setPixmap(desenhar_icone({COR["vermelho"]: "vermelho", COR["amarelo"]: "amarelo"}.get(cor, "verde"), 112)
                         .pixmap(56, 56))
            ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.lay.addWidget(ic)
            t = rotulo(titulo, 22, cor, QFont.Weight.Black)
            t.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.lay.addWidget(t)
            for texto, tam, c in linhas:
                lb = rotulo(texto, tam, c)
                lb.setWordWrap(True)
                lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self.lay.addWidget(lb)
            self.setWindowOpacity(0)

        def paintEvent(self, _):
            p = QPainter(self)
            p.fillRect(self.rect(), QColor(0, 0, 0, 185))

        def abrir(self):
            self.show()
            self.raise_()
            self.activateWindow()
            self._anim = QPropertyAnimation(self, b"windowOpacity")
            self._anim.setDuration(220)
            self._anim.setStartValue(0.0)
            self._anim.setEndValue(1.0)
            self._anim.start()

        def tremer(self):
            a = QPropertyAnimation(self.cartao, b"pos", self)
            p0 = self.cartao.pos()
            a.setDuration(320)
            for i, dx in enumerate((0, -12, 12, -8, 8, -4, 0)):
                a.setKeyValueAt(i / 6, p0 + QPoint(dx, 0))
            a.setEasingCurve(QEasingCurve.Type.Linear)
            a.start()
            self._tremor = a

    class TelaTrava(TelaAlerta):
        destravou = Signal()

        def __init__(self, motivo: str, ate: datetime):
            super().__init__(COR["vermelho"], "PROFIT TRAVADO", [
                (f"Motivo: {motivo}", 13, TX),
                (f"O Profit da prova não abre até 08:30 de {ate:%d/%m}.", 10, TX2),
                ("Profit aberto agora fecha na hora · trades de simulação" if config.value("trava_real", True, type=bool)
                 else "Trava real desligada: nada é fechado", 8.5, TX3),
                (f"“{R.FRASE_PROPOSITO}”", 11, AC),
            ])
            self.lay.addSpacing(14)
            self.senha = QLineEdit()
            self.senha.setEchoMode(QLineEdit.EchoMode.Password)
            self.senha.setPlaceholderText("senha para destravar")
            self.senha.setFont(fonte(11))
            self.senha.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.senha.setStyleSheet(
                f"QLineEdit{{background:{S2}; color:{TX}; border:1px solid {BD}; border-radius:8px; padding:8px;}}"
                f"QLineEdit:focus{{border-color:{AC};}}")
            pal = self.senha.palette()
            pal.setColor(QPalette.ColorRole.PlaceholderText, QColor(TX3))
            self.senha.setPalette(pal)
            self.senha.returnPressed.connect(self.tentar)
            self.lay.addWidget(self.senha)
            self.aviso = rotulo("destravar fica registrado na auditoria do dia", 8.5, TX3)
            self.aviso.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.lay.addWidget(self.aviso)
            self.lay.addSpacing(10)
            bts = QHBoxLayout()
            b1 = botao("Destravar")
            b1.clicked.connect(self.tentar)
            b2 = botao("Entendi, fecho o dia", primario=True, perigo=True)
            b2.clicked.connect(self.close)
            bts.addStretch()
            bts.addWidget(b1)
            bts.addWidget(b2)
            bts.addStretch()
            self.lay.addLayout(bts)

        def tentar(self):
            dig = hashlib.pbkdf2_hmac("sha256", self.senha.text().encode(), SAL, 200_000).hex()
            self.senha.clear()
            if dig == HASH_SENHA:
                log.warning("DESTRAVADO por senha")
                self.destravou.emit()
                self.close()
            else:
                log.warning("senha errada ao destravar")
                self.aviso.setText("senha errada · tentativa registrada")
                self.aviso.setStyleSheet(f"color:{NEG}; background:transparent;")
                self.tremer()

    class TelaPortao(TelaAlerta):
        def __init__(self):
            super().__init__(COR["amarelo"], "FAÇA A PRÉ-SESSÃO", [
                ("O Profit da prova foi fechado: a pré-sessão de hoje ainda não foi fechada no cockpit.", 12, TX),
                ("Fechou a pré-sessão, o Profit abre normalmente.", 10, TX2),
                ("Simulação: nada foi fechado de verdade.", 8.5, TX3),
            ])
            self.lay.addSpacing(16)
            bts = QHBoxLayout()
            b1 = botao("Abrir pré-sessão", primario=True)
            b1.clicked.connect(lambda: (QDesktopServices.openUrl(QUrl(COCKPIT + "/pre-sessao")), self.close()))
            b2 = botao("Fechar")
            b2.clicked.connect(self.close)
            bts.addStretch()
            bts.addWidget(b1)
            bts.addWidget(b2)
            bts.addStretch()
            self.lay.addLayout(bts)

    # ---------------------------------------------------------------- voz
    class _SinalVoz(QObject):
        pronto = Signal(str, str, bool)  # texto, arquivo, deu certo (vem da thread das vozes online)
        aviso = Signal(str)  # problema que o operador precisa ver (chave recusada, sem credito)

    class Voz:
        """
        Voz dos avisos, em camadas:
          0. ElevenLabs, se %LOCALAPPDATA%\\Guardiao\\voz.env tiver chave e voz (a voz escolhida pelo
             operador na biblioteca da ElevenLabs).
          1. Francisca (pt-BR-FranciscaNeural, voz neural da Microsoft pelo edge-tts): brasileira.
          Ambas precisam de internet so para gerar. Todas as frases faladas sao fixas
          (regras.frases_fixas) e ficam gravadas em MP3 no PC; depois tocam sem internet.
          2. Dora (Kokoro pf_dora, a voz do cockpit): so se a Francisca falhar (frase nova sem
             internet). O motor sobe sob demanda no venv do Kokoro.
          3. Voz do Windows: ultimo recurso.
        """
        VOZ, VELOCIDADE = "pf_dora", 1.0  # iguais ao voz_worker.py (entram na chave do cache)
        VOZ_FR = "pt-BR-FranciscaNeural"

        @property
        def nome_auto(self) -> str:
            return "ElevenLabs" if self.eleven and not self.eleven_bloqueada else "Francisca"

        @property
        def nome(self) -> str:
            feitas = sum(1 for n in self.baixadas.values() if arquivo_baixado(n)) if self.baixadas else 0
            if feitas and feitas >= len(self.baixadas):
                return "voz gravada"
            return f"voz gravada + {self.nome_auto}" if feitas else self.nome_auto

        def baixado(self, texto: str) -> Path | None:
            n = self.baixadas.get(texto)
            return arquivo_baixado(n) if n else None

        def recarregar(self):
            """Le de novo o voz.env (chave e voz da ElevenLabs)."""
            self.eleven = ler_config_eleven()
            self.eleven_bloqueada = False
            log.info("voz: principal = %s", self.nome)

        def __init__(self):
            self.baixadas: dict[str, int] = {}  # frase -> numero do arquivo em voz_baixada
            self.eleven: dict | None = None
            self.eleven_bloqueada = False
            self.recarregar()
            import queue
            import threading
            from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

            self.cache = PASTA_DADOS / "voz"
            self.cache.mkdir(parents=True, exist_ok=True)
            self.fila: list[str] = []  # arquivos esperando para tocar
            self.esperando: dict[str, float] = {}  # Dora: texto -> quando pediu
            self.esperando_fr: dict[str, float] = {}  # Francisca: texto -> quando pediu
            self.pronto = False
            self.reinicios = 0
            self.windows = None
            self.proc = None
            self._seq = 0

            self.saida = QAudioOutput()
            self.saida.setVolume(1.0)
            self.player = QMediaPlayer()
            self.player.setAudioOutput(self.saida)
            self.player.mediaStatusChanged.connect(self._status)

            self.sinal = _SinalVoz()
            self.sinal.pronto.connect(self._francisca_pronta)
            self.pedidos_fr: queue.PriorityQueue = queue.PriorityQueue()  # (prioridade, ordem, texto)
            threading.Thread(target=self._laco_online, daemon=True).start()

        # ---- vozes online (ElevenLabs, depois Francisca) ----
        def _hash(self, chave: str) -> str:
            return hashlib.sha1(chave.encode("utf-8")).hexdigest()[:16]

        def arquivo_fr(self, texto: str) -> Path:
            return self.cache / (self._hash(f"{self.VOZ_FR}|{texto}") + ".mp3")

        def arquivo_eleven(self, texto: str, cfg: dict) -> Path:
            return self.cache / ("el-" + self._hash(f"eleven|{cfg['voz']}|{cfg['modelo']}|{cfg['estabilidade']}|{texto}") + ".mp3")

        def arquivo_principal(self, texto: str) -> Path:
            cfg = self.eleven
            if cfg and not self.eleven_bloqueada:
                return self.arquivo_eleven(texto, cfg)
            return self.arquivo_fr(texto)

        def _pedir_fr(self, texto: str, prioridade: int):
            self._seq += 1
            self.pedidos_fr.put((prioridade, self._seq, texto))

        def _gerar_eleven(self, texto: str, cfg: dict, destino: Path) -> bool:
            import urllib.error
            import urllib.request
            corpo = {"text": fala_francisca(texto), "model_id": cfg["modelo"],
                     "voice_settings": {"stability": cfg["estabilidade"], "similarity_boost": 0.75}}
            req = urllib.request.Request(
                f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['voz']}?output_format=mp3_44100_128",
                data=json.dumps(corpo).encode("utf-8"),
                headers={"xi-api-key": cfg["chave"], "Content-Type": "application/json", "Accept": "audio/mpeg"})
            try:
                with urllib.request.urlopen(req, timeout=40) as r:
                    dados = r.read()
            except urllib.error.HTTPError as e:
                detalhe = e.read()[:300].decode("utf-8", errors="ignore")
                log.error("voz: ElevenLabs recusou (HTTP %s): %s", e.code, detalhe)
                if e.code in (401, 402, 403, 404, 422) or "quota" in detalhe.lower():
                    # chave errada, sem credito ou voz inexistente: nao adianta insistir hoje
                    self.eleven_bloqueada = True
                    self.sinal.aviso.emit(f"ElevenLabs recusou (HTTP {e.code}). Voz volta para a Francisca. Veja o log.")
                return False
            except Exception as e:
                log.warning("voz: ElevenLabs falhou (%s)", type(e).__name__)
                return False
            tmp = destino.with_suffix(".tmp")
            tmp.write_bytes(dados)
            os.replace(tmp, destino)
            return True

        def _laco_online(self):
            """Thread: grava os MP3 um por vez (o aviso pedido agora passa na frente)."""
            import asyncio

            try:
                import edge_tts
            except Exception:
                log.exception("voz: edge-tts indisponivel, Francisca desligada")
                edge_tts = None
            loop = asyncio.new_event_loop()
            falhas_seguidas = 0
            while True:
                _, _, texto = self.pedidos_fr.get()
                cfg = self.eleven if not self.eleven_bloqueada else None
                if cfg:
                    arq = self.arquivo_eleven(texto, cfg)
                    if arq.exists() or self._gerar_eleven(texto, cfg, arq):
                        self.sinal.pronto.emit(texto, str(arq), True)
                        continue
                arq = self.arquivo_fr(texto)
                ok = arq.exists()
                if not ok and edge_tts is not None:
                    tmp = arq.with_suffix(".tmp")
                    try:
                        com = edge_tts.Communicate(fala_francisca(texto), self.VOZ_FR)
                        loop.run_until_complete(asyncio.wait_for(com.save(str(tmp)), 20))
                        os.replace(tmp, arq)
                        ok, falhas_seguidas = True, 0
                    except Exception as e:
                        falhas_seguidas += 1
                        log.warning("voz: Francisca nao gerou (%s): %s", type(e).__name__, texto[:60])
                        if falhas_seguidas >= 3:
                            time.sleep(30)  # sem internet: nao martela, tenta de novo depois
                self.sinal.pronto.emit(texto, str(arq), ok)

        def _francisca_pronta(self, texto: str, arquivo: str, ok: bool):
            pedido = self.esperando_fr.pop(texto, None)
            if pedido is None:
                return
            if ok and time.time() - pedido < 90:  # aviso velho nao toca
                self._tocar(Path(arquivo))
            elif not ok:
                self._falar_dora(texto)

        # ---- Dora (reserva) ----
        def _iniciar_dora(self):
            from PySide6.QtCore import QProcess, QProcessEnvironment

            py = Path(config.value("kokoro_python", KOKORO_PYTHON))
            if not py.exists():
                log.warning("voz: Kokoro nao encontrado em %s", py)
                return False
            motor = PASTA_DADOS / "motor_voz"  # sem acento no caminho (eSpeak)
            motor.mkdir(parents=True, exist_ok=True)
            for origem in ARQUIVOS_MOTOR_VOZ:
                if origem.exists():
                    (motor / origem.name).write_bytes(origem.read_bytes())
            self.proc = QProcess()
            env = QProcessEnvironment.systemEnvironment()
            env.insert("HF_HUB_OFFLINE", "1")  # sem isso o Kokoro checa a internet e demora minutos
            env.insert("PYTHONIOENCODING", "utf-8")
            self.proc.setProcessEnvironment(env)
            self.proc.setWorkingDirectory(str(motor))
            self.proc.setProgram(str(py))
            self.proc.setArguments(["-u", "voz_worker.py", str(self.cache)])
            self.proc.readyReadStandardOutput.connect(self._ler)
            self.proc.finished.connect(self._caiu)
            self.proc.start()
            log.info("voz: Francisca falhou, motor da Dora iniciando como reserva")
            return True

        def arquivo(self, texto: str) -> Path:
            chave = f"{self.VOZ}|{self.VELOCIDADE}|{texto}"
            return self.cache / (hashlib.sha1(chave.encode("utf-8")).hexdigest()[:16] + ".wav")

        def _falar_dora(self, texto: str):
            arq = self.arquivo(texto)
            if arq.exists():
                self._tocar(arq)
                return
            if self.proc is None and (self.reinicios >= 3 or not self._iniciar_dora()):
                self._windows(texto)
                return
            self.esperando[texto] = time.time()
            self._pedir(texto)

        # ---- entrada ----
        def preparar(self, frases: list[str]):
            """Grava em segundo plano as frases que ainda nao tem audio na voz principal."""
            for f in frases:
                f = " ".join(f.split())
                if not self.baixado(f) and not self.arquivo_principal(f).exists():
                    self._pedir_fr(f, 1)

        def falar(self, texto: str):
            texto = " ".join(texto.split())
            gravada = self.baixado(texto)
            if gravada:
                self._tocar(gravada)
                return
            arq = self.arquivo_principal(texto)
            if arq.exists():
                self._tocar(arq)
            elif self.arquivo_fr(texto).exists() and (not self.eleven or self.eleven_bloqueada):
                self._tocar(self.arquivo_fr(texto))
            else:
                self.esperando_fr[texto] = time.time()
                self._pedir_fr(texto, 0)

        def _pedir(self, texto: str):
            if self.proc is not None and self.proc.state() != self.proc.ProcessState.NotRunning:
                self.proc.write((json.dumps({"texto": texto}, ensure_ascii=False) + "\n").encode("utf-8"))

        def _ler(self):
            while self.proc.canReadLine():
                linha = bytes(self.proc.readLine()).decode("utf-8", errors="ignore").strip()
                try:
                    msg = json.loads(linha)
                except ValueError:
                    continue
                if msg.get("pronto"):
                    self.pronto = True
                    log.info("voz: Dora pronta")
                elif "erro" in msg:
                    log.error("voz: erro ao gerar %s: %s", msg.get("texto"), msg["erro"])
                    pedido = self.esperando.pop(msg.get("texto", ""), None)
                    if pedido is not None:
                        self._windows(msg["texto"])
                elif "arquivo" in msg:
                    pedido = self.esperando.pop(msg["texto"], None)
                    if pedido is not None and time.time() - pedido < 90:  # aviso velho nao toca
                        self._tocar(Path(msg["arquivo"]))

        def _caiu(self, codigo, _status):
            log.error("voz: motor da Dora saiu (codigo %s)", codigo)
            self.pronto = False
            for texto in list(self.esperando):
                self._windows(texto)
            self.esperando.clear()
            if self.reinicios < 3:
                self.reinicios += 1
                QTimer.singleShot(5000, self.proc.start)
            else:
                log.error("voz: desisti da Dora, fica a voz do Windows")
                self.proc = None

        def _tocar(self, arq: Path):
            if os.environ.get("GUARDIAO_MUDO"):  # testes automaticos: registra e nao toca
                log.info("voz (mudo): %s", arq.name)
                return
            self.fila.append(str(arq))
            if self.player.playbackState() != self.player.PlaybackState.PlayingState:
                self._proximo()

        def _proximo(self):
            if self.fila:
                self.player.setSource(QUrl.fromLocalFile(self.fila.pop(0)))
                self.player.play()

        def _status(self, st):
            from PySide6.QtMultimedia import QMediaPlayer
            if st in (QMediaPlayer.MediaStatus.EndOfMedia, QMediaPlayer.MediaStatus.InvalidMedia):
                self._proximo()

        def _windows(self, texto: str):
            if os.environ.get("GUARDIAO_MUDO"):
                log.info("voz do Windows (mudo): %s", texto[:60])
                return
            try:
                if self.windows is None:
                    from PySide6.QtCore import QLocale
                    from PySide6.QtTextToSpeech import QTextToSpeech
                    self.windows = QTextToSpeech()
                    self.windows.setLocale(QLocale(QLocale.Language.Portuguese, QLocale.Country.Brazil))
                self.windows.say(texto)
            except Exception:
                log.exception("voz do Windows indisponivel")

        def encerrar(self):
            if self.proc is not None:
                self.proc.finished.disconnect()
                self.proc.kill()
                self.proc.waitForFinished(2000)

    voz = Voz()

    # ---------------------------------------------------------------- abrir com o Windows
    def autostart_ligado() -> bool:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CHAVE_RUN) as k:
                winreg.QueryValueEx(k, APP)
                return True
        except OSError:
            return False

    def definir_autostart(ligar: bool):
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CHAVE_RUN, 0, winreg.KEY_SET_VALUE) as k:
            if ligar:
                cmd = comando_proprio()
                winreg.SetValueEx(k, APP, 0, winreg.REG_SZ, " ".join(f'"{c}"' for c in cmd))
            else:
                try:
                    winreg.DeleteValue(k, APP)
                except OSError:
                    pass
        log.info("abrir com o Windows: %s", ligar)

    # ---------------------------------------------------------------- controle
    class Guardiao:
        def __init__(self):
            self.painel = Painel()
            self.painel.simular.connect(self.simular)
            self.ultimo_tick = fonte_dados.agora()
            self.ja_avisou: set[str] = set()
            self.cor = None
            self.trava_aberta = None
            self.trava_mostrada_para: str | None = None

            self.tray = QSystemTrayIcon(desenhar_icone("verde"))
            self.tray.setToolTip("Guardião")
            self.tray.activated.connect(self.clicou_bandeja)
            menu = QMenu()
            menu.setStyleSheet(
                f"QMenu{{background:{S1}; color:{TX}; border:1px solid {BD}; padding:4px;}}"
                f"QMenu::item{{padding:6px 22px 6px 14px; border-radius:4px;}}"
                f"QMenu::item:selected{{background:{S2};}}"
                f"QMenu::item:disabled{{color:{TX3};}}"
                f"QMenu::separator{{height:1px; background:{BD}; margin:4px 6px;}}")
            self.m_estado = menu.addAction("")
            self.m_estado.setEnabled(False)
            menu.addSeparator()
            menu.addAction("Mostrar / esconder painel", self.alternar_painel)
            menu.addAction("Modo compacto", self.painel.alternar_compacto)
            self.a_voz = menu.addAction("Aviso por voz")
            self.a_voz.setCheckable(True)
            self.a_voz.setChecked(config.value("voz", True, type=bool))
            self.a_voz.toggled.connect(lambda v: config.setValue("voz", v))
            self.a_testar = menu.addAction("", lambda: voz.falar(R.FRASE_TESTE))
            menu.addAction("Ouvir a sequência das 08:50", self.tocar_pre_pregao)
            menu.addAction("Editar frases do mentor", lambda: os.startfile(MENTOR_TXT))
            menu.addAction("Voz gravada no site (pasta e lista)", self.abrir_voz_baixada)
            menu.addAction("Configurar voz (ElevenLabs por chave)", self.abrir_config_voz)
            self.a_auto = menu.addAction("Abrir com o Windows")
            self.a_auto.setCheckable(True)
            self.a_auto.setChecked(autostart_ligado())
            self.a_auto.toggled.connect(definir_autostart)
            self.a_trava = menu.addAction("Travar o Profit de verdade")
            self.a_trava.setCheckable(True)
            self.a_trava.setChecked(config.value("trava_real", True, type=bool))
            self.a_trava.toggled.connect(self.mudou_trava_real)
            menu.addSeparator()
            menu.addAction("Abrir Checklist no cockpit", lambda: QDesktopServices.openUrl(QUrl(COCKPIT + "/checklist")))
            menu.addAction("Abrir Pré-sessão", lambda: QDesktopServices.openUrl(QUrl(COCKPIT + "/pre-sessao")))
            menu.addSeparator()
            sim = menu.addMenu("Simulação")
            sim.setStyleSheet(menu.styleSheet())
            for texto, chave in (("+ gain (R$ 900)", "gain"), ("+ stop (R$ 400)", "stop"), ("+15 minutos", "tempo"),
                                 ("Profit aberto sem pré-sessão", "portao"), ("Zerar o dia", "zerar")):
                sim.addAction(texto, lambda k=chave: self.simular(k))
            menu.addAction("Abrir pasta do log", lambda: os.startfile(PASTA_DADOS))
            menu.addSeparator()
            menu.addAction("Sair", self.sair)
            self.menu = menu
            self.tray.setContextMenu(menu)
            self.tray.show()

            # frases do mentor e configuracao da voz: arquivos que o operador edita; vigiados a cada 5 s
            self.mentor = ler_mentor()
            voz.baixadas = atualizar_lista_baixada(R.frases_fixas(self.mentor))
            self._marcas = self._marcas_arquivos()
            voz.sinal.aviso.connect(lambda txt: self.tray.showMessage("Guardião", txt,
                                                                      QSystemTrayIcon.MessageIcon.Warning, 8000))
            voz.preparar(R.frases_fixas(self.mentor))
            self.a_testar.setText(f"Testar a voz ({voz.nome})")
            self.timer_arquivos = QTimer()
            self.timer_arquivos.timeout.connect(self.vigiar_arquivos)
            self.timer_arquivos.start(5000)

            self.servidor = QLocalServer()
            QLocalServer.removeServer(NOME_SERVIDOR)
            self.servidor.listen(NOME_SERVIDOR)
            self.servidor.newConnection.connect(self.pedido_de_fora)

            self.sit: R.Situacao | None = None
            self.trava_desde: float | None = None  # quando o dia travou (time.time)
            self.avisou_aberto: set[int] = set()  # Profits abertos antes da trava, ja avisados
            self.timer = QTimer()
            self.timer.timeout.connect(self.tick)
            self.timer.start(250)
            self.tick()
            self.timer_profit = QTimer()
            self.timer_profit.timeout.connect(self.vigiar_profit)
            self.timer_profit.start(700)
            if config.value("painel_visivel", True, type=bool):
                self.painel.show()
            log.info("painel aberto (fonte: %s)", fonte_dados.nome)
            # ao abrir, a frase do proposito: uma vez por dia, mesmo que o Guardiao reabra (vigia,
            # reinicio, teste). Sem isso cada reabertura repetia a frase.
            hoje = f"{datetime.now():%Y-%m-%d}"
            if config.value("abertura_falada", "") != hoje:
                config.setValue("abertura_falada", hoje)
                QTimer.singleShot(1500, lambda: self.avisar(f"{hoje}-proposito-abertura", R.FRASE_PROPOSITO))

        def pedido_de_fora(self):
            c = self.servidor.nextPendingConnection()
            def ler():
                msg = bytes(c.readAll()).decode(errors="ignore").strip()
                if msg.startswith("simular:") and msg[8:] in ("gain", "stop", "tempo", "portao", "zerar"):
                    self.simular(msg[8:])  # so existe enquanto a fonte e a simulada
                elif msg == "pre-pregao":
                    self.tocar_pre_pregao()
                else:
                    self.mostrar_painel()

            c.readyRead.connect(ler)

        def mostrar_painel(self):
            self.painel.show()
            self.painel.raise_()
            config.setValue("painel_visivel", True)

        def alternar_painel(self):
            if self.painel.isVisible():
                self.painel.hide()
                config.setValue("painel_visivel", False)
            else:
                self.mostrar_painel()

        def clicou_bandeja(self, motivo):
            if motivo in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
                self.alternar_painel()

        def avisar(self, chave: str, texto: str, critico=False):
            if chave in self.ja_avisou:
                return
            self.ja_avisou.add(chave)
            log.info("aviso: %s", texto)
            icone = QSystemTrayIcon.MessageIcon.Critical if critico else QSystemTrayIcon.MessageIcon.Information
            self.tray.showMessage("Guardião", texto, icone, 6000)
            if self.a_voz.isChecked():
                voz.falar(texto)

        def simular(self, k: str):
            log.info("simulacao: %s", k)
            if k == "portao":
                self.portao = TelaPortao()
                self.portao.abrir()
                self.avisar(f"portao-{time.time()}", R.FRASE_PORTAO)
                return
            s = R.avaliar(fonte_dados.trades, fonte_dados.agora(), fonte_dados.destravado)
            if k in ("gain", "stop") and s.trava:
                self.tray.showMessage("Guardião", "Dia travado: trade simulado recusado.",
                                      QSystemTrayIcon.MessageIcon.Warning, 3000)
                return
            {"gain": fonte_dados.gain, "stop": fonte_dados.stop, "tempo": lambda: fonte_dados.avancar(15),
             "zerar": fonte_dados.zerar}[k]()
            if k == "zerar":
                self.ja_avisou.clear()
                self.trava_mostrada_para = None
                self.ultimo_tick = fonte_dados.agora()
            self.tick()

        def tick(self):
            agora = fonte_dados.agora()
            trades = fonte_dados.trades
            s = R.avaliar(trades, agora, fonte_dados.destravado)
            self.painel.mostrar(s, agora, trades)

            for chave, texto in R.avisos_de_hora(self.ultimo_tick, agora):
                if chave.endswith(f"-marco-{R.MARCO_MENTOR}"):
                    if chave not in self.ja_avisou:
                        self.ja_avisou.add(chave)
                        self.tocar_pre_pregao()
                else:
                    self.avisar(chave, texto)
            for chave, texto in R.avisos_de_estado(trades, agora, fonte_dados.destravado, self.mentor):
                self.avisar(chave, texto, critico="trava" in chave)
            self.ultimo_tick = agora

            if s.cor != self.cor:
                log.info("estado: %s · %s", s.titulo, s.motivo)
                self.cor = s.cor
                self.tray.setIcon(desenhar_icone(s.cor))
            self.tray.setToolTip(f"Guardião · {s.titulo}\n{s.motivo}")
            self.m_estado.setText(f"{s.titulo} · {s.motivo}")

            self.sit = s
            if s.trava and self.trava_desde is None:
                self.trava_desde = time.time()
            elif not s.trava:
                self.trava_desde = None
                self.avisou_aberto.clear()

            if s.trava and s.trava != self.trava_mostrada_para:
                self.trava_mostrada_para = s.trava
                log.warning("TRAVA: %s", s.trava)
                self.abrir_tela_trava()

        def abrir_tela_trava(self):
            if self.trava_aberta is not None or self.sit is None or not self.sit.trava:
                return
            agora = fonte_dados.agora()
            ate = agora + timedelta(days=1) if R.minuto(agora) >= R.DESTRAVA_MIN else agora
            self.trava_aberta = TelaTrava(self.sit.trava, ate)
            self.trava_aberta.destravou.connect(self.destravou)
            self.trava_aberta.destroyed.connect(lambda *_: setattr(self, "trava_aberta", None))
            self.trava_aberta.abrir()

        def tocar_pre_pregao(self):
            """08:50: duas frases do mentor e o proposito, em sequencia."""
            seq = R.sequencia_pre_pregao(self.mentor, f"{fonte_dados.agora():%Y-%m-%d}")
            log.info("pre-pregao: %d frases do mentor", len(seq))
            self.tray.showMessage("Guardião", "Antes do pregão: " + seq[0], QSystemTrayIcon.MessageIcon.Information, 10000)
            if self.a_voz.isChecked():
                for frase in seq:
                    voz.falar(frase)

        def abrir_voz_baixada(self):
            voz.baixadas = atualizar_lista_baixada(R.frases_fixas(self.mentor))
            os.startfile(PASTA_BAIXADA)
            os.startfile(PASTA_BAIXADA / "LISTA.txt")

        def abrir_config_voz(self):
            if not VOZ_ENV.exists():
                VOZ_ENV.write_text(MODELO_VOZ_ENV, encoding="utf-8")
            os.startfile(VOZ_ENV)

        def _marcas_arquivos(self):
            audios = sorted((p.name, p.stat().st_mtime) for p in PASTA_BAIXADA.glob("*")
                            if p.suffix.lower() in EXTENSOES_AUDIO) if PASTA_BAIXADA.exists() else []
            return tuple(p.stat().st_mtime if p.exists() else 0 for p in (MENTOR_TXT, VOZ_ENV)) + (tuple(audios),)

        def vigiar_arquivos(self):
            marcas = self._marcas_arquivos()
            if marcas == self._marcas:
                return
            self._marcas = marcas
            self.mentor = ler_mentor()
            antes = voz.nome
            voz.recarregar()
            voz.baixadas = atualizar_lista_baixada(R.frases_fixas(self.mentor))
            voz.preparar(R.frases_fixas(self.mentor))
            self.a_testar.setText(f"Testar a voz ({voz.nome})")
            self._marcas = self._marcas_arquivos()  # a LISTA.txt reescrita nao conta como mudanca
            log.info("arquivos mudaram: %d frases do mentor, voz %s", len(self.mentor), voz.nome)
            if voz.nome != antes:
                self.tray.showMessage("Guardião", f"Voz agora: {voz.nome}. Gravando as frases (uns 2 min).",
                                      QSystemTrayIcon.MessageIcon.Information, 6000)

        def mudou_trava_real(self, ligada: bool):
            config.setValue("trava_real", ligada)
            log.warning("trava real do Profit: %s", "LIGADA" if ligada else "DESLIGADA")

        def vigiar_profit(self):
            """
            Com o dia travado, fecha na hora todo profitchart.exe aberto DEPOIS da trava (os dois
            Profits, pela pasta Nelogica). Um Profit que ja estava aberto quando travou NAO e fechado:
            sem leitura da posicao (Fase 1) nao ha como garantir que esta zerado. So avisa.
            """
            if self.trava_desde is None or not self.a_trava.isChecked():
                return
            import psutil
            for p in psutil.process_iter(["name", "exe", "create_time"]):
                try:
                    if (p.info["name"] or "").lower() != "profitchart.exe" or "nelogica" not in (p.info["exe"] or "").lower():
                        continue
                    if p.info["create_time"] >= self.trava_desde - 1:
                        pasta = Path(p.info["exe"]).parent.name
                        p.kill()
                        log.warning("TRAVA: fechei o Profit aberto depois da trava (pid %s, %s)", p.pid, pasta)
                        self.tray.showMessage("Guardião", f"Profit travado ({pasta}). Só abre amanhã às 08:30.",
                                              QSystemTrayIcon.MessageIcon.Critical, 5000)
                        self.avisar(f"bloqueou-{int(time.time() // 20)}", R.FRASE_PROFIT_BLOQUEADO, critico=True)
                        self.abrir_tela_trava()
                    elif p.pid not in self.avisou_aberto:
                        self.avisou_aberto.add(p.pid)
                        log.warning("TRAVA: Profit aberto antes da trava (pid %s), nao fecho: posicao desconhecida", p.pid)
                        self.avisar(f"feche-{p.pid}", R.FRASE_FECHE_PROFIT, critico=True)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                except Exception:
                    log.exception("erro ao vigiar o Profit")

        def destravou(self):
            fonte_dados.destravado = True
            self.avisar(f"destravou-{time.time()}", R.FRASE_DESTRAVOU)
            self.tick()

        def sair(self):
            if self.trava_desde is not None and self.a_trava.isChecked():
                # travado, sair do Guardiao seria o jeito facil de destravar: so com a senha
                self.tray.showMessage("Guardião", "Dia travado: destrave com a senha antes de sair.",
                                      QSystemTrayIcon.MessageIcon.Warning, 4000)
                self.abrir_tela_trava()
                return
            log.info("saiu pelo menu")
            config.setValue("posicao", self.painel.pos())
            self.tray.hide()
            voz.encerrar()
            app.exit(0)

    g = Guardiao()  # noqa: F841
    return app.exec()


if __name__ == "__main__":
    if "--painel" in sys.argv:
        sys.exit(painel())
    vigia()
