#!/usr/bin/env python3
"""
Animacao da demonstracao do rpl-fire, feita a partir do log de uma corrida
real no Cooja: posicoes, pais, alarmes, ACKs e nos que ardem vem todos do
COOJA.testlog e do sim.csc da corrida; o mapa (relevo, casas, vegetacao,
bombeiros) vem dos ficheiros gerados por sim/topologias/covilha.py.

Cada fotograma tem 1920x1080, com as tres vistas ao mesmo tempo:
  - em cima, a esquerda: a janela da rede do Cooja (gravar_cooja.py, --gravacao);
  - em cima, a direita: o mapa, os nos com as cores do Cooja, as setas
    filho -> pai do RPL, a frente de fogo e um pulso a subir (alarme) e a
    descer (ACK);
  - ao meio: o que passa no radio na fase que a legenda explica (dados de
    gravar_wireshark.py, --wireshark): o caminho salto a salto, a mensagem
    traduzida e o recorte do Wireshark que o prova;
  - em baixo: a legenda. O tempo simulado e os contadores ficam no titulo.

O tempo do video nao e linear: a formacao da arvore (0 s ate ao inicio do
fogo) e o fogo tem duracoes de video fixas, e no fim o resumo fica parado.

Uso (a partir de examples/rpl-fire):
    python3 animacao/animar.py results/raw/demo-covilha-redundante/r2 \\
        --mapa sim/topologias/covilha-redundante --imagens 100 200 3000 fim
    python3 animacao/animar.py ... --gravacao animacao/saida/gravacao \\
        --wireshark animacao/saida/wireshark --video animacao/saida/video-final.mp4
"""
import argparse
import json
import math
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                   # noqa: E402
from matplotlib.colors import LightSource                         # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle  # noqa: E402
import numpy as np                                                # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analise"))
import logs                                                       # noqa: E402

DUR_FORMACAO = 16.0    # s de video: 0 s -> inicio do fogo
DUR_FOGO = 36.0        # s de video: inicio do fogo -> fim da simulacao
DUR_RESUMO = 8.0       # s de video: resumo final parado
FPS = 30
# A rede leva ~0,1-0,5 s a levar o alarme: invisivel a esta velocidade. O
# pulso e ilustrativo e dura PULSO_V segundos DE VIDEO; os numeros mostrados
# sao os reais, tirados do log.
PULSO_V = 1.2
LEGENDA_MIN = 7.0      # s de video que cada legenda fica, no minimo, no ecra
# Zonas do fotograma (fracao da altura), de cima para baixo: titulo, Cooja e
# mapa, Wireshark, legenda
TITULO, CIMA, MEIO = 0.945, 0.465, 0.1
PASSO = 0.9            # s de video que cada salto leva a desenhar no painel do radio
# Recorte de cada ecra do Wireshark: largura (px), linhas do detalhe a marcar
# (px do PNG) e o que dizer sobre a marca
PROVA = {
    "dio": (990, 349, 366, "Marcado: código 1 = DIO. Destino ff02::1a = todos os vizinhos."),
    "nevoa": (780, 366, 383, "Marcado: o texto da mensagem (D = leitura)."),
    "alarme": (780, 366, 383, "Marcado: o texto da mensagem (A = alarme)."),
    "ack": (780, 264, 349, "Marcado: o caminho que a raiz escreveu, nó a nó."),
    "reparar": (990, 366, 383, "Marcado: o endereço do novo pai (acaba no n.º, em hexadecimal)."),
    "isolado": (990, 349, 366, "Marcado: código 0 = DIS, enviado a todos os vizinhos."),
}

COR = {"raiz": "#257de0", "verde": "#2e9d4f", "amarelo": "#f2c200",
       "cinzento": "#9aa0a6", "laranja": "#f47230", "vermelho": "#d62828"}
TINTA = "#1f2328"
TINTA_2 = "#5f6670"
FUNDO = "#f7f6f2"


# ---------------------------------------------------------------- leitura
def ler_posicoes(csc):
    """Posicoes (x, y) de cada no, lidas do sim.csc (os motes estao por
    ordem de ID, a raiz primeiro)."""
    return {i: (float(p.get("x")), float(p.get("y")))
            for i, p in enumerate(ET.parse(csc).getroot().iter("pos"), start=1)}


def ler_log(testlog):
    """Devolve (parametros do fogo, eventos, resumo). Cada evento e um tuplo
    (t_s, no, tipo, campos)."""
    fogo, resumo, eventos = {}, {}, []
    for tipo, t, no, d in logs.ler(testlog):
        if tipo == "FOGO":
            fogo = {k: float(d[k]) for k in ("velocidade", "arde_s", "inicio_s", "fim_s")}
            fogo["ignicao"] = (float(d["x"]), float(d["y"]))
        elif tipo == "RESUMO_FOGO":
            resumo = d
        elif t is not None and no is not None:
            eventos.append((t, no, tipo, d))
    eventos.sort(key=lambda e: e[0])
    return fogo, eventos, resumo


# ---------------------------------------------------------------- estado
class Estado:
    """Estado da rede no instante t, reconstruido a partir dos eventos. As
    cores seguem a prioridade do update_color() do sensor: vermelho (ACK) >
    laranja (alarme pendente) > cinzento (nevoeiro) > verde (tem rota) >
    amarelo (sem rota)."""

    def __init__(self, eventos, t):
        self.pai, self.alcance, self.nevoeiro = {}, {}, set()
        self.pendente, self.confirmado, self.ardeu = set(), set(), set()
        self.txa, self.rxa, self.ack = {}, {}, {}
        for (te, n, tipo, a) in eventos:
            if te > t:
                break
            if tipo == "PARENT":
                self.pai[n] = int(a["pai"])
            elif tipo == "REACH":
                self.alcance[n] = a["alcance"] == "1"
            elif tipo == "S_FOG":
                self.nevoeiro.add(n)
            elif tipo == "TXA" and n not in self.txa:
                self.txa[n] = te
                self.pendente.add(n)
            elif tipo == "RXA":
                s = int(a["id"])
                if s not in self.rxa:
                    self.rxa[s] = te
            elif tipo == "ACK" and n not in self.ack:
                self.ack[n] = te
                self.pendente.discard(n)
                self.confirmado.add(n)
            elif tipo == "S_ARDEU":
                self.ardeu.add(n)

    def cor(self, n):
        if n == 1:
            return COR["raiz"]
        if n in self.confirmado:
            return COR["vermelho"]
        if n in self.pendente:
            return COR["laranja"]
        if n in self.nevoeiro:
            return COR["cinzento"]
        if self.alcance.get(n):
            return COR["verde"]
        return COR["amarelo"]

    def caminho(self, n):
        """Caminho n -> ... -> raiz pelos pais atuais (vazio se nao houver)."""
        cam, vistos = [n], {n}
        while cam[-1] != 1:
            p = self.pai.get(cam[-1], 0)
            if p == 0 or p in vistos or p in self.ardeu:
                return []
            cam.append(p)
            vistos.add(p)
        return cam


# ---------------------------------------------------------------- tempo
class Relogio:
    """Converte tempo de video (s) em tempo simulado (s), por fases, e o
    contrario."""

    def __init__(self, inicio_fogo, fim):
        self.fases = [(0.0, inicio_fogo, DUR_FORMACAO), (inicio_fogo, fim, DUR_FOGO)]
        self.fim = fim
        self.duracao = DUR_FORMACAO + DUR_FOGO + DUR_RESUMO

    def sim(self, tv):
        base = 0.0
        for (s0, s1, dur) in self.fases:
            if tv <= base + dur:
                return s0 + (tv - base) / dur * (s1 - s0)
            base += dur
        return self.fim

    def video(self, ts):
        base = 0.0
        for (s0, s1, dur) in self.fases:
            if ts <= s1:
                return base + (ts - s0) / (s1 - s0) * dur
            base += dur
        return DUR_FORMACAO + DUR_FOGO

    def vezes(self, tv):
        base = 0.0
        for (s0, s1, dur) in self.fases:
            if tv <= base + dur:
                return (s1 - s0) / dur
            base += dur
        return 0.0


def pt(x):
    """Numero com virgula decimal."""
    return f"{x:g}".replace(".", ",")


def hms(t):
    return f"{int(t // 60):3d} min {int(t % 60):02d} s"


# ---------------------------------------------------------------- gravacao do Cooja
class Gravacao:
    """Fotogramas da janela da rede gravados por gravar_cooja.py, procurados
    pelo tempo simulado atraves do relogio.txt."""
    FPS = 10
    RECORTE = "948:664:6:98"      # so o desenho da rede, sem menus

    def __init__(self, pasta):
        pasta = Path(pasta)
        linhas = [ln.split() for ln in (pasta / "relogio.txt").read_text().splitlines()]
        relogio = [(int(c[0]) / 1e6, int(c[1]) / 1000) for c in linhas if len(c) == 2]
        self.sim, self.real = map(np.array, zip(*relogio))
        self.inicio = float(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=start_time", "-of",
             "csv=p=0", pasta / "cooja.mkv"], capture_output=True, text=True, check=True).stdout)
        self.temp = tempfile.TemporaryDirectory()
        subprocess.run(["ffmpeg", "-loglevel", "error", "-i", pasta / "cooja.mkv",
                        "-vf", f"fps={self.FPS},crop={self.RECORTE}", "-q:v", "2",
                        f"{self.temp.name}/%06d.jpg"], check=True)
        self.n = len(list(Path(self.temp.name).glob("*.jpg")))
        self.ultimo = (None, None)

    def fotograma(self, t):
        """Imagem da rede no instante simulado t (s)."""
        real = np.interp(t, self.sim, self.real)
        i = min(max(int(round((real - self.inicio) * self.FPS)) + 1, 1), self.n)
        if i != self.ultimo[0]:
            self.ultimo = (i, plt.imread(f"{self.temp.name}/{i:06d}.jpg"))
        return self.ultimo[1]


# ---------------------------------------------------------------- desenho
class Animacao:
    def __init__(self, pasta, mapa, gravacao=None, wireshark=None):
        self.gravacao = Gravacao(gravacao) if gravacao else None
        pasta = Path(pasta)
        self.pos = ler_posicoes(pasta / "sim.csc")
        self.fogo, self.eventos, self.resumo = ler_log(pasta / "COOJA.testlog")
        self.nos = sorted(self.pos)
        self.relogio = Relogio(self.fogo["inicio_s"], self.fogo["fim_s"])
        self.mapa = json.loads(Path(f"{mapa}-mapa.json").read_text())
        self.pontes = set(self.mapa["pontes"])
        self.bomb = (self.mapa["bombeiros"]["x"], self.mapa["bombeiros"]["y"])
        r = np.load(f"{mapa}-relevo.npz")
        self.z = r["z"]
        h, w = self.z.shape
        m = float(r["m_px"])
        self.ext = (float(r["x0"]), float(r["x0"]) + w * m, float(r["y0"]) + h * m, float(r["y0"]))
        self.sombra = LightSource(azdeg=315, altdeg=45).hillshade(self.z, vert_exag=2, dx=m, dy=m)
        xs = [p[0] for p in self.pos.values()] + [self.bomb[0]]
        ys = [p[1] for p in self.pos.values()] + [self.bomb[1]]
        self.lim = (min(xs) - 150, max(xs) + 150, min(ys) - 420, max(ys) + 150)
        self.r_no = (self.lim[1] - self.lim[0]) / 110        # raio dos nos no mapa (m)
        # Quando o fogo chega a primeira casa (frente circular a velocidade constante)
        ig = self.fogo["ignicao"]
        casas = np.array(self.mapa["edificios"])
        self.d_casa = float(np.min(np.hypot(casas[:, 0] - ig[0], casas[:, 1] - ig[1])))
        self.t_casas = self.fogo["inicio_s"] + self.d_casa / self.fogo["velocidade"]
        # falsos alarmes: detecoes num no a que o fogo ainda nao tinha chegado
        fogo_em = {}
        self.falsos = 0
        for (te, n, tipo, _) in self.eventos:
            if tipo == "S_FIRE":
                fogo_em.setdefault(n, te)
            elif tipo == "DETECT" and n not in fogo_em:
                self.falsos += 1
        self.legendas = self._legendas()
        self.radio, self.ecras = {}, {}
        if wireshark:
            self.radio = json.loads((Path(wireshark) / "explicacao.json").read_text())
            self.ecras = {nome: plt.imread(Path(wireshark) / f"{nome}.png") for nome in PROVA}
        self.fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor=FUNDO)

    def _legendas(self):
        """[(s de video em que aparece, ecra do Wireshark, texto)]. Os instantes
        vem dos acontecimentos do log; cada uma fica pelo menos LEGENDA_MIN."""
        def primeiro(tipo, por_omissao):
            return next((t for t, _, k, _ in self.eventos if k == tipo), por_omissao)
        v = self.relogio.video
        inicio = v(self.fogo["inicio_s"])
        textos = [
            (0.0, "dio", "A raiz anuncia-se com mensagens DIO e cada sensor escolhe um pai (as setas):\n"
                         "é a árvore do RPL (DODAG). As leituras sobem por ela, de pai em pai."),
            (inicio - LEGENDA_MIN, "nevoa",
             "Nevoeiro em dois sensores (cinzento): há “fumo”, mas não há calor nem ar seco.\n"
             "A fusão dos três sensores não dá alarme."),
            (inicio, "alarme", "Começa o fogo, longe da raiz. O sensor que o deteta envia um alarme (A),\n"
                               "que sobe pela árvore."),
            (v(primeiro("RXA", self.fogo["inicio_s"])), "ack",
             "A raiz avisa os bombeiros (Internet não simulada) e responde com um ACK,\n"
             "com o caminho completo escrito no pacote (modo non-storing)."),
            (v(primeiro("RECONV", self.fogo["fim_s"])), "reparar",
             "Quando um nó arde, os filhos perdem o pai. O RPL escolhe outro e avisa\n"
             "a raiz (DAO): a árvore repara-se sozinha."),
            (inicio + 0.6 * DUR_FOGO, "isolado",
             "Limite: se o fogo cortar todos os caminhos, os sensores para lá da frente\n"
             "ficam isolados. Pedem vizinhos (DIS), mas os alarmes não chegam."),
            (DUR_FORMACAO + DUR_FOGO, "resumo",
             "O RPL organiza e repara a rede sozinho e leva o alarme à raiz em cerca de um décimo de segundo.\n"
             "Os sensores isolados pelo fogo continuam a ser o ponto fraco."),
        ]
        saida, livre = [], 0.0
        for t, nome, texto in sorted(textos):
            t = max(t, livre)
            saida.append((t, nome, texto))
            livre = t + LEGENDA_MIN
        return saida

    def _legenda_baixo(self, tv):
        _, _, texto = [x for x in self.legendas if x[0] <= tv][-1]
        ax = self.fig.add_axes([0, 0, 1, MEIO])
        ax.set_axis_off()
        ax.add_patch(Rectangle((0, 0), 1, 1, color=TINTA))
        ax.text(0.5, 0.5, texto, ha="center", va="center", color="white", fontsize=23,
                linespacing=1.35)

    def _radio(self, tv):
        """Painel do meio: o que passa no radio na fase da legenda atual."""
        t0, fase, _ = [x for x in self.legendas if x[0] <= tv][-1]
        if fase not in self.radio:
            return
        f = self.radio[fase]
        larg, alt = 1920, round((CIMA - MEIO - 0.006) * 1080)     # coordenadas em pixeis
        ax = self.fig.add_axes([0, MEIO, 1, CIMA - MEIO - 0.006])
        ax.set_axis_off()
        ax.add_patch(Rectangle((0, 0), larg, alt, color="white"))

        def texto(x, y, s, **k):
            ax.text(x, y, s, va="center", **{"color": TINTA, "fontsize": 15, **k})

        texto(30, 30, f["titulo"], fontsize=24, weight="bold")
        cor = {"dio": COR["raiz"], "nevoa": COR["cinzento"], "alarme": COR["laranja"],
               "ack": COR["vermelho"], "reparar": COR["verde"], "isolado": COR["amarelo"],
               "resumo": TINTA}[fase]

        # o caminho: os saltos aparecem um a um, na ordem em que aconteceram
        nos = f["nos"]
        passo = min(235, 940 / max(len(nos) - 1, 1))
        feito = (tv - t0 - 0.6) / PASSO
        for i, no in enumerate(nos):
            x = 80 + i * passo
            aceso = 1.0 if feito >= i else 0.2
            fundo = (COR["raiz"] if no == "raiz" else COR["cinzento"] if no == "?"
                     else cor if i == 0 else COR["verde"])
            ax.add_patch(Circle((x, 130), 36, color=fundo, alpha=aceso, zorder=3))
            texto(x, 130, no, ha="center", color="white", weight="bold", fontsize=17, zorder=4)
            if "debaixo" in f and feito >= i:
                texto(x, 182, f["debaixo"][i], ha="center", fontsize=14)
            if i == len(nos) - 1:
                break
            a, b, parte = x + 42, x + passo - 42, min(max(feito - i, 0), 1)
            sem_resposta = nos[i + 1] == "?"
            ax.plot([a, b], [130, 130], color="#d8d6cf", lw=3, zorder=1,
                    ls="--" if sem_resposta else "-")
            if parte > 0 and not sem_resposta:
                ax.annotate("", xy=(a + (b - a) * parte, 130), xytext=(a, 130), zorder=2,
                            arrowprops=dict(arrowstyle="-|>", lw=4, color=cor, shrinkA=0,
                                            shrinkB=0, mutation_scale=22))
            if f["notas"][i] and parte > 0:
                texto(x + passo / 2, 88, f["notas"][i], ha="center", fontsize=13,
                      color=COR["vermelho"])
        rodape_y = 215 if nos else 110
        texto(30, rodape_y, f["rodape"], color=TINTA_2)

        # o que vai dentro da mensagem, campo a campo
        campos = f["campos"]
        total = 1080 if fase in PROVA else larg - 60
        cada = total / len(campos)
        topo = 265 if nos else 170
        texto(30, topo - 22, "O que vai dentro:" if nos else "Por tipo:", weight="bold",
              fontsize=16)
        for i, (valor, significa) in enumerate(campos):
            x = 30 + i * cada
            ax.add_patch(FancyBboxPatch((x + 8, topo + 2), cada - 24, 46,
                                        boxstyle="round,pad=4", fc=FUNDO, ec=cor))
            texto(x + cada / 2 - 4, topo + 25, valor, ha="center", fontsize=21, weight="bold")
            texto(x + cada / 2 - 4, topo + 75, significa, ha="center", fontsize=14)

        # a prova: as primeiras linhas do Wireshark e a parte do pacote que interessa
        if fase in PROVA:
            w, y0, y1, legenda = PROVA[fase]
            img = self.ecras[fase]
            recorte = np.vstack([img[92:180, :w], img[y0:y1, :w]])
            px, py, pw = 1140, 90, 750
            ph = pw * recorte.shape[0] / recorte.shape[1]
            texto(px, 66, f"No Wireshark (pacote {f['pacote']} desta simulação):", weight="bold")
            ax.imshow(recorte, extent=(px, px + pw, py + ph, py), aspect="auto", zorder=2)
            ax.add_patch(Rectangle((px, py), pw, ph, fill=False, ec="#d8d6cf", lw=2, zorder=3))
            marca = ph * (y1 - y0) / recorte.shape[0]
            ax.add_patch(Rectangle((px + 2, py + ph - marca), pw * 345 / w, marca, fill=False,
                                   ec=COR["vermelho"], lw=3, zorder=4))
            texto(px, py + ph + 28, legenda, color=TINTA_2, fontsize=14)
        ax.set_xlim(0, larg)
        ax.set_ylim(alt, 0)

    def desenhar(self, tv):
        t = self.relogio.sim(tv)
        e = Estado(self.eventos, t)
        self.fig.clear()
        self._cooja(t)
        self._titulo(tv, t, e)
        self._mapa(tv, t, e)
        self._radio(tv)
        self._legenda_baixo(tv)
        if tv > DUR_FORMACAO + DUR_FOGO:
            self._resumo(e)

    def _cooja(self, t):
        ax = self.fig.add_axes([0, CIMA, 0.5, TITULO - CIMA])
        ax.set_axis_off()
        if self.gravacao is None:
            ax.add_patch(Rectangle((0, 0), 1, 1, color="#e4e2dc"))
            ax.text(0.5, 0.5, "Cooja (gravação)", ha="center", va="center",
                    color=TINTA_2, fontsize=20)
            return
        ax.imshow(self.gravacao.fotograma(t), aspect="equal", interpolation="antialiased")
        ax.text(0.015, 0.975, "Cooja: simulador do Contiki-NG (gravação)", transform=ax.transAxes,
                va="top", fontsize=13, weight="bold", color=TINTA)

    def _titulo(self, tv, t, e):
        ax = self.fig.add_axes([0, TITULO, 1, 1 - TITULO])
        ax.set_axis_off()
        ax.text(0.012, 0.5, "RPL na deteção de incêndios  ·  Covilhã",
                va="center", fontsize=21, weight="bold", color=TINTA)
        v = self.relogio.vezes(tv)
        ax.text(0.988, 0.5, f"{hms(t)} simulados {f'(×{v:.0f})' if v else '(fim)'}   ·   "
                f"{len(e.rxa)}/{len(self.nos) - 1} alarmes na raiz   ·   {len(e.ardeu)} nós ardidos",
                va="center", ha="right", fontsize=16, color=TINTA)

    def _mapa(self, tv, t, e):
        ax = self.fig.add_axes([0.5, CIMA, 0.5, TITULO - CIMA])
        ax.text(0.015, 0.975, "Python: mapa desenhado a partir do log do Cooja",
                transform=ax.transAxes, va="top", fontsize=13, weight="bold", color=TINTA,
                zorder=12, bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="none"))
        ax.text(0.015, 0.015, "© OpenStreetMap (ODbL); relevo SRTM", transform=ax.transAxes,
                fontsize=9, color=TINTA_2, zorder=12)
        ax.set_facecolor(FUNDO)
        ax.imshow(self.sombra, cmap="Greys_r", extent=self.ext, alpha=0.45, zorder=0)
        cs = ax.contour(np.linspace(self.ext[0], self.ext[1], self.z.shape[1]),
                        np.linspace(self.ext[3], self.ext[2], self.z.shape[0]), self.z,
                        levels=range(500, 1400, 50), colors="#8a7a60", linewidths=0.5,
                        alpha=0.7, zorder=1)
        ax.clabel(cs, fontsize=8, fmt="%d m")
        for v in self.mapa["vegetacao"]:
            ax.add_patch(Polygon(v["pontos"], closed=True, fc="#4f9d5d", ec="none",
                                 alpha=0.35, zorder=1))
        casas = np.array(self.mapa["edificios"])
        ax.scatter(casas[:, 0], casas[:, 1], s=5, marker="s", color="#8c6d62", alpha=0.6,
                   linewidths=0, zorder=2)
        r = self.r_no

        # Bombeiros e a ligacao pela Internet (nao simulada)
        x0, y0 = self.pos[1]
        ax.plot([x0, self.bomb[0]], [y0, self.bomb[1]], "--", color=COR["raiz"], lw=2, zorder=3)
        ax.text((x0 + self.bomb[0]) / 2, (y0 + self.bomb[1]) / 2 - r * 1.6,
                "Internet / 4G (não simulado)", ha="center", fontsize=10, color=COR["raiz"], zorder=9)
        ax.plot(*self.bomb, marker="*", ms=26, color="#c0392b", mec="white", mew=1.5, zorder=8)
        ax.text(self.bomb[0], self.bomb[1] + r * 2.2, "Bombeiros", ha="center", va="top",
                fontsize=12, weight="bold", color="#c0392b", zorder=9)

        # Nevoeiro
        for n in e.nevoeiro - e.ardeu:
            ax.add_patch(Circle(self.pos[n], r * 3, color="#ffffff", alpha=0.7, zorder=4))

        # Frente de fogo: zona ardida (escura) e frente (laranja)
        f = self.fogo
        if t >= f["inicio_s"]:
            raio = f["velocidade"] * (t - f["inicio_s"])
            ardido = f["velocidade"] * (t - f["inicio_s"] - f["arde_s"])
            ax.add_patch(Circle(f["ignicao"], raio, color="#f47230", alpha=0.20, zorder=3))
            ax.add_patch(Circle(f["ignicao"], raio, fill=False, ec="#e8590c", lw=3, alpha=0.9, zorder=5))
            if ardido > 0:
                ax.add_patch(Circle(f["ignicao"], ardido, color="#3b2f2a", alpha=0.30, zorder=3))

        # Ligacoes filho -> pai
        for n in self.nos:
            p = e.pai.get(n, 0)
            if n == 1 or n in e.ardeu or p == 0 or p in e.ardeu:
                continue
            ax.annotate("", xy=self.pos[p], xytext=self.pos[n], zorder=6,
                        arrowprops=dict(arrowstyle="-|>", color="#3d4852", lw=1.6,
                                        shrinkA=9, shrinkB=9, mutation_scale=16))

        # Pulsos ilustrativos: alarme a subir, depois ACK a descer
        for n, t0 in e.txa.items():
            cam = e.caminho(n)
            if len(cam) < 2:
                continue
            v0 = self.relogio.video(t0)
            if v0 <= tv < v0 + PULSO_V:
                self._pulso(ax, cam, (tv - v0) / PULSO_V, COR["laranja"])
            elif n in e.ack and v0 + PULSO_V <= tv < v0 + 2 * PULSO_V:
                self._pulso(ax, cam[::-1], (tv - v0 - PULSO_V) / PULSO_V, COR["vermelho"])

        # Nos: raiz (quadrado), pontes (losango), sensores (circulo)
        for n in self.nos:
            x, y = self.pos[n]
            if n in e.ardeu:
                ax.plot(x, y, marker="x", ms=9, mew=2.2, color="#3b2f2a", zorder=7)
                continue
            forma, tam = ("s", 17) if n == 1 else ("D", 11) if n in self.pontes else ("o", 12)
            ax.plot(x, y, marker=forma, ms=tam, color=e.cor(n), mec="white", mew=1.8, zorder=8)
            if n == 1:
                ax.text(x, y + r * 2.2, "raiz (border router)", ha="center", va="top",
                        fontsize=11, weight="bold", color=COR["raiz"], zorder=9)

        # Primeiro alarme: aviso aos bombeiros
        if e.rxa:
            t1 = min(e.rxa.values())
            if t >= t1 and tv <= DUR_FORMACAO + DUR_FOGO:
                ax.text(0.5, 0.9, f"ALARME → bombeiros  ·  fogo na 1.ª casa ~"
                        f"{(self.t_casas - t1) / 60:.0f} min depois (a {pt(self.fogo['velocidade'])} m/s)",
                        transform=ax.transAxes, ha="center", va="top", fontsize=14, weight="bold",
                        color="white", zorder=10,
                        bbox=dict(boxstyle="round,pad=0.4", fc="#d62828", ec="none"))

        ax.set_xlim(self.lim[0], self.lim[1])
        ax.set_ylim(self.lim[3], self.lim[2])          # y para baixo, como no Cooja
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
        self._escala(ax)
        self._legenda(ax)

    def _pulso(self, ax, cam, frac, cor):
        """Ponto que percorre o caminho cam (lista de nos) com fracao frac."""
        seg = frac * (len(cam) - 1)
        i = min(int(seg), len(cam) - 2)
        (ax_, ay), (bx, by) = self.pos[cam[i]], self.pos[cam[i + 1]]
        u = seg - i
        x, y = ax_ + (bx - ax_) * u, ay + (by - ay) * u
        xs = [self.pos[k][0] for k in cam[:i + 1]] + [x]
        ys = [self.pos[k][1] for k in cam[:i + 1]] + [y]
        ax.plot(xs, ys, color=cor, lw=5, alpha=0.85, zorder=7, solid_capstyle="round")
        ax.add_patch(Circle((x, y), self.r_no * 1.3, color=cor, zorder=9))

    def _escala(self, ax):
        x0 = self.lim[0] + (self.lim[1] - self.lim[0]) * 0.40
        y0 = self.lim[3] - (self.lim[3] - self.lim[2]) * 0.04
        ax.plot([x0, x0 + 500], [y0, y0], color=TINTA, lw=4, zorder=10)
        ax.text(x0 + 250, y0 - self.r_no * 1.2, "500 m", ha="center", fontsize=11,
                color=TINTA, zorder=10)
        ax.text(self.lim[1] - self.r_no, self.lim[2] + self.r_no * 4, "N ↑", ha="right",
                fontsize=13, weight="bold", color=TINTA, zorder=10)

    def _legenda(self, ax):
        itens = [("s", "raiz", "raiz (orla da cidade)"), ("D", "verde", "ponte"),
                 ("o", "verde", "sensor ligado"), ("o", "cinzento", "nevoeiro (sem alarme)"),
                 ("o", "laranja", "alarme enviado"), ("o", "vermelho", "ACK recebido")]
        # canto inferior direito (so tem casas), com fundo branco
        x0, y0, dy = 0.765, 0.035, 0.038
        ax.add_patch(FancyBboxPatch((x0 - 0.015, y0 - 0.025), 0.235, dy * len(itens) + 0.02,
                                    boxstyle="round,pad=0.005", transform=ax.transAxes,
                                    fc="white", ec="#d8d6cf", alpha=0.92, zorder=10))
        for i, (forma, k, txt) in enumerate(itens):
            y = y0 + i * dy
            ax.plot(x0, y, marker=forma, ms=10, color=COR[k], mec="white",
                    transform=ax.transAxes, zorder=11)
            ax.text(x0 + 0.02, y, txt, transform=ax.transAxes, va="center", fontsize=11,
                    color=TINTA, zorder=11)

    def _resumo(self, e):
        r = self.resumo
        ax = self.fig.add_axes([0.575, 0.48, 0.365, 0.45])   # sobre o mapa
        ax.set_axis_off()
        ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.02",
                                    fc="#ffffff", ec="#d8d6cf", lw=2))
        ax.text(0.06, 0.89, "Resultado desta simulação", fontsize=22, weight="bold", color=TINTA)
        t1 = min(e.rxa.values()) if e.rxa else None
        espera = t1 - self.fogo["inicio_s"] if t1 else None
        linhas = [
            (f"{espera:.0f} s" if t1 else "–",
             "do fogo chegar ao sensor até o alarme\nchegar à raiz (medido)"),
            (f"{r.get('lat_raiz_media_ms', '–').replace('.', ',')} ms",
             "dos quais é a rede: latência média\ndeteção → raiz (medido)"),
            (f"~{(self.t_casas - t1) / 60:.0f} min" if t1 else "–",
             f"de aviso antes da 1.ª casa, a {self.d_casa:.0f} m,\n"
             f"com a frente a {pt(self.fogo['velocidade'])} m/s (hipótese)"),
            (f"{r.get('entregues_antes_arder', '–')}/{r.get('sensores', '–')}",
             "alarmes entregues antes de o nó arder"),
            (f"{self.falsos}", "falsos alarmes com nevoeiro"),
        ]
        for i, (v, txt) in enumerate(linhas):
            y = 0.74 - i * 0.135
            ax.text(0.05, y, v, fontsize=20, weight="bold", color=TINTA, va="center")
            ax.text(0.33, y, txt, fontsize=12.5, color=TINTA_2, va="center", linespacing=1.2)
        if t1:
            outras = "  ·  ".join(f"{pt(v)} m/s → {(self.d_casa / v - espera) / 60:.0f} min"
                                  for v in (0.1, 0.5, 1.0, 2.0))
            ax.text(0.05, 0.05, f"aviso ≈ distância ÷ velocidade − {espera:.0f} s; com outras "
                    f"velocidades:\n{outras}", fontsize=11, color=TINTA_2, linespacing=1.4)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("corrida", help="pasta com COOJA.testlog e sim.csc")
    p.add_argument("--mapa", required=True,
                   help="prefixo dos ficheiros do mapa (ex.: sim/topologias/covilha-redundante)")
    p.add_argument("--imagens", nargs="+", help="tempos SIMULADOS (s) a desenhar; 'fim' = resumo")
    p.add_argument("--gravacao", help="pasta do gravar_cooja.py (janela do Cooja)")
    p.add_argument("--wireshark", help="pasta do gravar_wireshark.py (um PNG por fase)")
    p.add_argument("--video", help="ficheiro MP4 de saida (precisa do ffmpeg)")
    p.add_argument("--saida", default="animacao/saida", help="pasta das imagens")
    a = p.parse_args()

    anim = Animacao(a.corrida, a.mapa, a.gravacao, a.wireshark)
    rel = anim.relogio
    print(f"video: {rel.duracao:.0f} s; fogo de {anim.fogo['inicio_s']:.0f} s a "
          f"{anim.fogo['fim_s']:.0f} s simulados; fogo chega as casas aos {anim.t_casas:.0f} s")

    if a.imagens:
        Path(a.saida).mkdir(parents=True, exist_ok=True)
        for x in a.imagens:
            tv = rel.duracao - 0.1 if x == "fim" else rel.video(float(x))
            anim.desenhar(tv)
            f = Path(a.saida) / f"imagem_{x}.png"
            anim.fig.savefig(f, facecolor=FUNDO)
            print(f"  {f}")

    if a.video:
        from matplotlib.animation import FFMpegWriter
        Path(a.video).parent.mkdir(parents=True, exist_ok=True)
        escritor = FFMpegWriter(fps=FPS, codec="libx264", bitrate=8000,
                                extra_args=["-pix_fmt", "yuv420p"])
        total = int(rel.duracao * FPS)
        with escritor.saving(anim.fig, a.video, dpi=100):
            for i in range(total):
                anim.desenhar(i / FPS)
                escritor.grab_frame(facecolor=FUNDO)
                if i % FPS == 0:
                    print(f"\r  {i // FPS}/{int(rel.duracao)} s", end="", flush=True)
        print(f"\n  {a.video}")


if __name__ == "__main__":
    main()
