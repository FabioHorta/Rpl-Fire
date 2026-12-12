#!/usr/bin/env python3
"""
Animacao da demonstracao do rpl-fire, feita a partir do log de uma corrida
real no Cooja: posicoes, pais, alarmes, ACKs e nos que ardem vem todos do
COOJA.testlog e do sim.csc da corrida; o mapa (relevo, casas, vegetacao,
bombeiros) vem dos ficheiros gerados por sim/topologias/covilha.py.

Cada fotograma tem 1920x1080:
  - metade esquerda reservada para a gravacao do Cooja (junta-se depois com
    o ffmpeg);
  - metade direita: o mapa, os nos com as cores do Cooja, as setas
    filho -> pai do RPL, a frente de fogo e um pulso a subir (alarme) e a
    descer (ACK);
  - faixa em baixo: tempo simulado, ultimos eventos e contadores.

O tempo do video nao e linear: a formacao da arvore (0 s ate ao inicio do
fogo) e o fogo tem duracoes de video fixas, e no fim o resumo fica parado.

Uso (a partir de examples/rpl-fire):
    python3 animacao/animar.py results/raw/demo-covilha-redundante/r2 \\
        --mapa sim/topologias/covilha-redundante --imagens 100 200 3000 fim
    python3 animacao/animar.py ... --video animacao/saida/animacao.mp4
"""
import argparse
import json
import math
import sys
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

DUR_FORMACAO = 8.0     # s de video: 0 s -> inicio do fogo
DUR_FOGO = 32.0        # s de video: inicio do fogo -> fim da simulacao
DUR_RESUMO = 5.0       # s de video: resumo final parado
FPS = 30
# A rede leva ~0,1-0,5 s a levar o alarme: invisivel a esta velocidade. O
# pulso e ilustrativo e dura PULSO_V segundos DE VIDEO; os numeros mostrados
# sao os reais, tirados do log.
PULSO_V = 0.8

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
        self.recentes = []           # (t, texto, cor) para a faixa de baixo
        for (te, n, tipo, a) in eventos:
            if te > t:
                break
            if tipo == "PARENT":
                self.pai[n] = int(a["pai"])
            elif tipo == "REACH":
                self.alcance[n] = a["alcance"] == "1"
            elif tipo == "S_FOG":
                if not self.nevoeiro:
                    self.recentes.append([te, "", COR["cinzento"]])
                    self._nevoeiro_ev = self.recentes[-1]
                self.nevoeiro.add(n)
            elif tipo == "TXA" and n not in self.txa:
                self.txa[n] = te
                self.pendente.add(n)
            elif tipo == "RXA":
                s = int(a["id"])
                if s not in self.rxa:
                    self.rxa[s] = te
                    lat = (te - self.txa.get(s, te)) * 1000
                    self.recentes.append([te, f"Alarme do nó {s} chegou à raiz: "
                                              f"{lat:.0f} ms, {a['saltos']} saltos", COR["laranja"]])
            elif tipo == "ACK" and n not in self.ack:
                self.ack[n] = te
                self.pendente.discard(n)
                self.confirmado.add(n)
            elif tipo == "S_ARDEU":
                self.ardeu.add(n)
                self.recentes.append([te, f"Nó {n} ardeu", TINTA])
            elif tipo == "RECONV":
                self.recentes.append([te, f"Nó {n} perdeu o pai {a['perdeu']}: novo pai "
                                          f"{a['novo']} em {float(a['dt_s']):.0f} s", COR["verde"]])
        if self.nevoeiro:
            lista = " e ".join(str(n) for n in sorted(self.nevoeiro))
            self._nevoeiro_ev[1] = f"Nevoeiro nos nós {lista}: o fumo sobe, mas a fusão não dá alarme"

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


# ---------------------------------------------------------------- desenho
class Animacao:
    def __init__(self, pasta, mapa):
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
        self.lim = (min(xs) - 150, max(xs) + 150, min(ys) - 150, max(ys) + 150)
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
        self.fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor=FUNDO)

    def desenhar(self, tv):
        t = self.relogio.sim(tv)
        e = Estado(self.eventos, t)
        self.fig.clear()
        self._cooja_reservado()
        self._titulo()
        self._mapa(tv, t, e)
        self._faixa(tv, t, e)
        if tv > DUR_FORMACAO + DUR_FOGO:
            self._resumo(e)

    def _cooja_reservado(self):
        ax = self.fig.add_axes([0, 0.185, 0.5, 0.745])
        ax.set_axis_off()
        ax.add_patch(Rectangle((0, 0), 1, 1, color="#e4e2dc"))
        ax.text(0.5, 0.5, "Cooja (gravação)", ha="center", va="center", color=TINTA_2, fontsize=20)

    def _titulo(self):
        ax = self.fig.add_axes([0, 0.93, 1, 0.07])
        ax.set_axis_off()
        ax.text(0.012, 0.5, "RPL na deteção de incêndios: Covilhã, interface urbano-florestal",
                va="center", fontsize=22, weight="bold", color=TINTA)
        ax.text(0.988, 0.5, "esquerda: Cooja  ·  direita: reconstrução a partir do log",
                va="center", ha="right", fontsize=13, color=TINTA_2)

    def _mapa(self, tv, t, e):
        ax = self.fig.add_axes([0.5, 0.185, 0.5, 0.745])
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
            if t >= t1:
                ax.text(0.5, 0.97, f"ALARME → bombeiros  ·  fogo na 1.ª casa ~"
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

    def _faixa(self, tv, t, e):
        ax = self.fig.add_axes([0, 0, 1, 0.185])
        ax.set_axis_off()
        ax.add_patch(Rectangle((0, 0), 1, 1, color="#ffffff"))
        ax.plot([0, 1], [1, 1], color="#d8d6cf", lw=2)
        ax.text(0.012, 0.68, hms(t), fontsize=28, weight="bold", color=TINTA,
                family="monospace", va="center")
        v = self.relogio.vezes(tv)
        ax.text(0.012, 0.28, f"tempo simulado  ·  ×{v:.0f}" if v else "tempo simulado  ·  fim",
                fontsize=13, color=TINTA_2, va="center")
        ax.text(0.988, 0.06, "Mapa: © contribuidores do OpenStreetMap (ODbL); relevo SRTM",
                ha="right", fontsize=9, color=TINTA_2)
        # ultimos eventos: os dos ultimos ~2 s de video
        janela = 2.0 * self.relogio.vezes(tv) if v else 1e9
        ultimos = [r for r in e.recentes if t - r[0] < max(janela, 20)][-3:][::-1]
        for i, (te, txt, cor) in enumerate(ultimos):
            y = 0.75 - i * 0.27
            ax.add_patch(Rectangle((0.205, y - 0.09), 0.006, 0.18, color=cor))
            ax.text(0.218, y, txt, fontsize=15 if i == 0 else 13, va="center",
                    color=TINTA if i == 0 else TINTA_2, weight="bold" if i == 0 else "normal")
        sensores = len(self.nos) - 1
        lat = [(e.rxa[s] - e.txa[s]) * 1000 for s in e.rxa if s in e.txa]
        cont = [(f"{len(e.rxa)}/{sensores}", "alarmes na raiz"),
                (f"{np.median(lat):.0f} ms" if lat else "–", "latência mediana"),
                (f"{len(e.ardeu)}", "nós ardidos")]
        for i, (val, txt) in enumerate(cont):
            x = 0.72 + i * 0.095
            ax.text(x, 0.62, val, fontsize=24, weight="bold", color=TINTA, ha="center", va="center")
            ax.text(x, 0.28, txt, fontsize=12, color=TINTA_2, ha="center", va="center")

    def _resumo(self, e):
        r = self.resumo
        ax = self.fig.add_axes([0.52, 0.33, 0.345, 0.50])   # nao tapa a legenda
        ax.set_axis_off()
        ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.02",
                                    fc="#ffffff", ec="#d8d6cf", lw=2, alpha=0.97))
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
    p.add_argument("--video", help="ficheiro MP4 de saida (precisa do ffmpeg)")
    p.add_argument("--saida", default="animacao/saida", help="pasta das imagens")
    a = p.parse_args()

    anim = Animacao(a.corrida, a.mapa)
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
