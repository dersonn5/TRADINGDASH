"""
Prototipo visual da interface do Guardiao (SPEC_GUARDIAO.md, FR-015, FR-016, FR-004a, FR-020).

So mostra a cara da interface com dados simulados: NAO le o Profit, NAO fecha programa nenhum,
NAO fala com o Supabase. Os botoes "simular" mudam o estado para ver cada tela.

Rodar:  pythonw guardiao/prototipo_interface.py   (ou python, para ver erros)
Precisa: pip install pystray pillow
"""
import queue
import threading
import tkinter as tk
import webbrowser
import winsound
from datetime import datetime, timedelta

import pystray
from PIL import Image, ImageDraw

COCKPIT = "https://tradingdash-psi.vercel.app"
SENHA_PROTOTIPO = "1234"

# Plano da prova desde 03/12/2026 (lib/prova.ts)
MAX_TRADES = 3
MAX_STOPS = 2
CORTE_PERDA = 800
META_DIA = 1700
GAIN_SIMULADO = 900
STOP_SIMULADO = 400

COR = {"verde": "#22C55E", "amarelo": "#EAB308", "vermelho": "#EF4444"}
FUNDO = "#0C0E10"
CARTAO = "#15181C"
TEXTO = "#E5E7EB"
APAGADO = "#8B929A"


def brl(v: float) -> str:
    s = f"{abs(v):,.0f}".replace(",", ".")
    return ("+" if v > 0 else "−" if v < 0 else "") + "R$ " + s


def janela(t: datetime):
    """Hora do pregao -> (nome, texto do setup, max trades na hora, minuto em que libera)."""
    m = t.hour * 60 + t.minute
    if 540 <= m < 600:
        return "9h", "só RPP · perna de 800 pts até 09:10", 1, 540
    if 600 <= m < 660:
        return "10h", "só MAV", 2, 600
    if 660 <= m < 720:
        return "11h", "só CSI · a partir das 11:30", 1, 690
    return None, "fora do horário de operar", 0, None


class Estado:
    def __init__(self):
        self.inicio_real = datetime.now()
        self.inicio_sim = datetime.now().replace(hour=9, minute=5, second=0, microsecond=0)
        self.trades = []  # (hora, resultado em R$)
        self.destravado = False

    def agora(self) -> datetime:
        return self.inicio_sim + (datetime.now() - self.inicio_real)

    def avancar(self, minutos: int):
        self.inicio_sim += timedelta(minutes=minutos)

    @property
    def resultado(self):
        return sum(r for _, r in self.trades)

    @property
    def stops_seguidos(self):
        n = 0
        for _, r in reversed(self.trades):
            if r < 0:
                n += 1
            else:
                break
        return n

    def trades_na_hora(self, t):
        return sum(1 for h, _ in self.trades if h.hour == t.hour)

    def trava(self):
        """Motivo da trava, ou None."""
        if self.destravado:
            return None
        t = self.agora()
        if len(self.trades) >= MAX_TRADES:
            return "3 trades no dia"
        if self.stops_seguidos >= MAX_STOPS:
            return "2 stops seguidos"
        if self.resultado <= -CORTE_PERDA:
            return f"perda do dia chegou a {brl(-CORTE_PERDA)}"
        if self.resultado >= META_DIA:
            return f"meta do dia de {brl(META_DIA)} batida"
        if t.hour >= 12:
            return "12:00, fim da janela de operar"
        return None

    def cor(self):
        if self.trava():
            return "vermelho"
        t = self.agora()
        nome, _, maxh, libera = janela(t)
        m = t.hour * 60 + t.minute
        fora = nome is None or (libera is not None and m < libera) or self.trades_na_hora(t) >= maxh
        ultimo = len(self.trades) == MAX_TRADES - 1 or self.stops_seguidos == MAX_STOPS - 1
        return "amarelo" if fora or ultimo else "verde"

    def contagem(self):
        """Texto da contagem regressiva: para a proxima janela, a liberacao ou a trava das 12:00."""
        t = self.agora()
        m = t.hour * 60 + t.minute
        alvos = [(540, "abre a 1ª hora"), (600, "abre a 2ª hora"), (660, "abre a 3ª hora"),
                 (690, "libera o CSI"), (720, "trava às 12:00")]
        for alvo, texto in alvos:
            if m < alvo:
                falta = timedelta(minutes=alvo) - timedelta(hours=t.hour, minutes=t.minute, seconds=t.second)
                s = int(falta.total_seconds())
                return f"{texto} em {s // 3600:d}:{(s % 3600) // 60:02d}:{s % 60:02d}"
        return "pregão encerrado para você"


def icone(cor: str) -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((4, 4, 60, 60), fill=COR[cor], outline="#0C0E10", width=3)
    d.text((24, 18), "G", fill="#0C0E10")
    return img


class App:
    def __init__(self):
        self.e = Estado()
        self.fila = queue.Queue()
        self.cor_atual = None
        self.trava_mostrada = None

        self.root = tk.Tk()
        self.root.withdraw()

        self.painel = tk.Toplevel(self.root)
        self.painel.overrideredirect(True)
        self.painel.attributes("-topmost", True)
        self.painel.configure(bg=FUNDO)
        larg = 330
        x = self.root.winfo_screenwidth() - larg - 24
        self.painel.geometry(f"{larg}x315+{x}+60")
        self.montar_painel()

        self.tray = pystray.Icon(
            "guardiao",
            icone("verde"),
            "Guardião (protótipo)",
            menu=pystray.Menu(
                pystray.MenuItem("Mostrar painel", lambda: self.fila.put("mostrar"), default=True),
                pystray.MenuItem("Esconder painel", lambda: self.fila.put("esconder")),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Simular Profit aberto sem pré-sessão", lambda: self.fila.put("portao")),
                pystray.MenuItem("Abrir cockpit", lambda: webbrowser.open(COCKPIT + "/checklist")),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Sair do protótipo", lambda: self.fila.put("sair")),
            ),
        )
        self.tray.run_detached()

        self.tick()

    # ---------- painel ----------
    def montar_painel(self):
        p = self.painel
        topo = tk.Frame(p, bg=FUNDO)
        topo.pack(fill="x", padx=12, pady=(10, 4))
        self.bolinha = tk.Canvas(topo, width=14, height=14, bg=FUNDO, highlightthickness=0)
        self.bolinha.pack(side="left")
        self.circ = self.bolinha.create_oval(2, 2, 13, 13, fill=COR["verde"], outline="")
        tk.Label(topo, text="GUARDIÃO", fg=TEXTO, bg=FUNDO, font=("Segoe UI Semibold", 10)).pack(side="left", padx=6)
        tk.Label(topo, text="PROTÓTIPO", fg="#0C0E10", bg="#8B929A", font=("Segoe UI", 7, "bold"), padx=4).pack(side="left")
        esconder = tk.Label(topo, text="–", fg=APAGADO, bg=FUNDO, font=("Segoe UI", 14), cursor="hand2")
        esconder.pack(side="right")
        esconder.bind("<Button-1>", lambda _: self.painel.withdraw())
        self.relogio = tk.Label(topo, text="", fg=APAGADO, bg=FUNDO, font=("Consolas", 10))
        self.relogio.pack(side="right", padx=8)

        cartao = tk.Frame(p, bg=CARTAO)
        cartao.pack(fill="both", expand=True, padx=12, pady=4)
        self.l_janela = tk.Label(cartao, text="", fg=TEXTO, bg=CARTAO, font=("Segoe UI Semibold", 15), anchor="w")
        self.l_janela.pack(fill="x", padx=12, pady=(10, 0))
        self.l_setup = tk.Label(cartao, text="", fg=APAGADO, bg=CARTAO, font=("Segoe UI", 9), anchor="w")
        self.l_setup.pack(fill="x", padx=12)
        self.l_trades = tk.Label(cartao, text="", fg=TEXTO, bg=CARTAO, font=("Segoe UI Semibold", 12), anchor="w")
        self.l_trades.pack(fill="x", padx=12, pady=(10, 0))
        self.l_dia = tk.Label(cartao, text="", fg=TEXTO, bg=CARTAO, font=("Segoe UI", 10), anchor="w")
        self.l_dia.pack(fill="x", padx=12)
        self.l_conta = tk.Label(cartao, text="", fg=APAGADO, bg=CARTAO, font=("Consolas", 9), anchor="w")
        self.l_conta.pack(fill="x", padx=12, pady=(8, 0))
        self.l_status = tk.Label(cartao, text="", fg=FUNDO, bg=COR["verde"], font=("Segoe UI Semibold", 10))
        self.l_status.pack(fill="x", padx=12, pady=(8, 10))

        sim = tk.Frame(p, bg=FUNDO)
        sim.pack(fill="x", padx=12, pady=(2, 10))
        tk.Label(sim, text="simular:", fg=APAGADO, bg=FUNDO, font=("Segoe UI", 8)).pack(side="left")
        for texto, acao in (("+ gain", self.sim_gain), ("+ stop", self.sim_stop),
                            ("+15 min", lambda: self.e.avancar(15)), ("zerar dia", self.sim_zerar)):
            b = tk.Label(sim, text=texto, fg=TEXTO, bg="#22272E", font=("Segoe UI", 8), padx=6, pady=2, cursor="hand2")
            b.pack(side="left", padx=2)
            b.bind("<Button-1>", lambda _e, a=acao: a())

        # arrastar
        for w in (p, topo, cartao):
            w.bind("<ButtonPress-1>", self._pega)
            w.bind("<B1-Motion>", self._arrasta)

    def _pega(self, ev):
        self._dx, self._dy = ev.x_root - self.painel.winfo_x(), ev.y_root - self.painel.winfo_y()

    def _arrasta(self, ev):
        self.painel.geometry(f"+{ev.x_root - self._dx}+{ev.y_root - self._dy}")

    # ---------- simulacao ----------
    def sim_gain(self):
        if not self.e.trava():
            self.e.trades.append((self.e.agora(), GAIN_SIMULADO))

    def sim_stop(self):
        if not self.e.trava():
            self.e.trades.append((self.e.agora(), -STOP_SIMULADO))

    def sim_zerar(self):
        self.e.trades.clear()
        self.e.destravado = False
        self.trava_mostrada = None

    # ---------- laco ----------
    def tick(self):
        while not self.fila.empty():
            msg = self.fila.get()
            if msg == "mostrar":
                self.painel.deiconify()
                self.painel.lift()
            elif msg == "esconder":
                self.painel.withdraw()
            elif msg == "portao":
                self.tela_portao()
            elif msg == "sair":
                self.tray.stop()
                self.root.destroy()
                return

        e = self.e
        t = e.agora()
        cor = e.cor()
        nome, setup, maxh, _ = janela(t)
        motivo = e.trava()
        stops = e.stops_seguidos

        self.relogio.config(text=t.strftime("%H:%M:%S"))
        self.l_janela.config(text=f"{nome} · {setup.split(' · ')[0]}" if nome else "Fora da janela")
        self.l_setup.config(text=setup if nome else "opera das 09:00 às 12:00")
        self.l_trades.config(text=f"Trades {len(e.trades)}/{MAX_TRADES}  ·  {stops} stop{'s' if stops != 1 else ''} seguido{'s' if stops != 1 else ''}")
        self.l_dia.config(text=f"Dia {brl(e.resultado)}   (corte −R$ 800 · meta +R$ 1.700)")
        self.l_conta.config(text=e.contagem())
        if motivo:
            status = f"TRAVADO · {motivo}"
        elif cor == "amarelo":
            status = "ATENÇÃO · último trade ou fora do setup"
        else:
            status = "PODE OPERAR · 10 contratos · stop ≤ 200 pts"
        self.l_status.config(text=status, bg=COR[cor])
        self.bolinha.itemconfig(self.circ, fill=COR[cor])

        if cor != self.cor_atual:
            self.cor_atual = cor
            self.tray.icon = icone(cor)
            self.tray.title = f"Guardião (protótipo) · {status}"
        if motivo and motivo != self.trava_mostrada:
            self.trava_mostrada = motivo
            self.tela_trava(motivo)

        self.root.after(250, self.tick)

    # ---------- telas ----------
    def _janela_alerta(self, titulo, cor):
        w = tk.Toplevel(self.root)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        w.configure(bg=cor)
        larg, alt = 520, 330
        x = (self.root.winfo_screenwidth() - larg) // 2
        y = (self.root.winfo_screenheight() - alt) // 3
        w.geometry(f"{larg}x{alt}+{x}+{y}")
        dentro = tk.Frame(w, bg=FUNDO)
        dentro.pack(fill="both", expand=True, padx=4, pady=4)
        tk.Label(dentro, text=titulo, fg=cor, bg=FUNDO, font=("Segoe UI Semibold", 18)).pack(pady=(22, 4))
        return w, dentro

    def tela_trava(self, motivo):
        winsound.MessageBeep(winsound.MB_ICONHAND)
        w, d = self._janela_alerta("PROFIT TRAVADO", COR["vermelho"])
        amanha = (self.e.agora() + timedelta(days=1)).strftime("%d/%m")
        tk.Label(d, text=f"Motivo: {motivo}", fg=TEXTO, bg=FUNDO, font=("Segoe UI", 12)).pack()
        tk.Label(d, text=f"O Profit da prova não abre até 08:30 de {amanha}.", fg=APAGADO, bg=FUNDO,
                 font=("Segoe UI", 10)).pack(pady=(4, 2))
        tk.Label(d, text="(protótipo: nada foi fechado de verdade)", fg=APAGADO, bg=FUNDO,
                 font=("Segoe UI", 8, "italic")).pack()

        linha = tk.Frame(d, bg=FUNDO)
        linha.pack(pady=(18, 4))
        tk.Label(linha, text="Senha para destravar:", fg=APAGADO, bg=FUNDO, font=("Segoe UI", 9)).pack(side="left")
        senha = tk.Entry(linha, show="•", width=12, bg=CARTAO, fg=TEXTO, insertbackground=TEXTO, relief="flat")
        senha.pack(side="left", padx=6)
        aviso = tk.Label(d, text="destravar fica registrado na auditoria do dia", fg=APAGADO, bg=FUNDO,
                         font=("Segoe UI", 8))
        aviso.pack()

        def destravar(_=None):
            if senha.get() == SENHA_PROTOTIPO:
                self.e.destravado = True
                w.destroy()
            else:
                aviso.config(text="senha errada · tentativa registrada", fg=COR["vermelho"])
                senha.delete(0, "end")

        senha.bind("<Return>", destravar)
        botoes = tk.Frame(d, bg=FUNDO)
        botoes.pack(pady=14)
        for texto, acao in (("Destravar", destravar), ("Entendi, fecho o dia", lambda _=None: w.destroy())):
            b = tk.Label(botoes, text=texto, fg=TEXTO, bg="#22272E", font=("Segoe UI", 10), padx=12, pady=5,
                         cursor="hand2")
            b.pack(side="left", padx=6)
            b.bind("<Button-1>", acao)

    def tela_portao(self):
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        w, d = self._janela_alerta("FAÇA A PRÉ-SESSÃO", COR["amarelo"])
        tk.Label(d, text="O Profit da prova foi fechado: a pré-sessão de hoje", fg=TEXTO, bg=FUNDO,
                 font=("Segoe UI", 11)).pack()
        tk.Label(d, text="ainda não foi fechada no cockpit.", fg=TEXTO, bg=FUNDO, font=("Segoe UI", 11)).pack()
        tk.Label(d, text="Fechou a pré-sessão, o Profit abre normalmente.", fg=APAGADO, bg=FUNDO,
                 font=("Segoe UI", 9)).pack(pady=(8, 0))
        tk.Label(d, text="(protótipo: nada foi fechado de verdade)", fg=APAGADO, bg=FUNDO,
                 font=("Segoe UI", 8, "italic")).pack()
        botoes = tk.Frame(d, bg=FUNDO)
        botoes.pack(pady=26)

        def abrir(_=None):
            webbrowser.open(COCKPIT + "/pre-sessao")
            w.destroy()

        for texto, acao in (("Abrir pré-sessão", abrir), ("Fechar", lambda _=None: w.destroy())):
            b = tk.Label(botoes, text=texto, fg=TEXTO, bg="#22272E", font=("Segoe UI", 10), padx=12, pady=5,
                         cursor="hand2")
            b.pack(side="left", padx=6)
            b.bind("<Button-1>", acao)

    def rodar(self):
        self.root.mainloop()


if __name__ == "__main__":
    App().rodar()
