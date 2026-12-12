"""
Codigo partilhado pelos geradores de topologia com relevo real
(covilha.py).

  - relevo: "terrain tiles" publicos da AWS (Mapzen/Tilezen, formato
    terrarium, zoom 14, cerca de 7 m por pixel; fonte principal SRTM),
    guardados em cache-terreno/;
  - ligacoes radio para o DGRM do Cooja: potencia recebida com
      * perda pela distancia: modelo log-distancia, expoente N_PERDA, com a
        perda em espaco livre a 1 m como referencia;
      * perda por difracao no relevo: gume de faca (knife-edge) no ponto do
        perfil do terreno que mais obstrui a linha entre as antenas, com a
        aproximacao da recomendacao ITU-R P.526 para J(v);
      * sombreamento log-normal (desvio SOMBRA_DB), igual nos dois sentidos;
    e taxa de sucesso em curva em S da margem acima da sensibilidade (a
    "zona de transicao" dos radios reais);
  - conectividade: saltos ate a raiz por ligacoes com pelo menos 90 % de
    sucesso nos dois sentidos (TAXA_BOA; com 50 % o ETX ja seria 4, o maximo do MRHOF).

Coordenadas locais: x para este, y para sul (m); o y cresce para baixo, como
no Visualizer do Cooja.
"""
import math
import random
import urllib.request
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt   # noqa: E402

import rede                         # noqa: E402
from rede import TAXA_BOA         # noqa: E402

AQUI = Path(__file__).resolve().parent
CACHE = AQUI / "cache-terreno"
URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
ZOOM = 14

# Radio: IEEE 802.15.4 a 2,4 GHz com amplificador
FREQ_HZ = 2.44e9
P_TX_DBM = 20.0          # maximo permitido na UE a 2,4 GHz (100 mW EIRP)
GANHO_DBI = 2.0          # antena omnidirecional, em cada ponta
SENSIB_DBM = -97.0       # sensibilidade do recetor
ALTURA_ANTENA_M = 2.0    # poste dos sensores
N_PERDA = 2.8            # expoente log-distancia (terreno aberto acidentado, vegetacao)
SOMBRA_DB = 4.0          # desvio do sombreamento log-normal
TRANSICAO_DB = 1.5       # largura da curva em S (dB)
MEIO_DB = 2.0            # margem com 50 % de sucesso
TAXA_MIN = 0.05          # ligacoes abaixo disto nao entram no DGRM


def mosaico_xy(lat, lon):
    """Coordenadas (fracionarias) do mosaico Web Mercator no zoom ZOOM."""
    n = 2 ** ZOOM
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return x, y


class Relevo:
    """Mosaico de altitudes que cobre o retangulo (lat_min, lon_min) -
    (lat_max, lon_max). Converte lat/lon em coordenadas locais (m) a partir
    de uma origem e da a altitude em qualquer ponto local."""

    def __init__(self, lat_min, lon_min, lat_max, lon_max):
        xa, ya = mosaico_xy(lat_max, lon_min)
        xb, yb = mosaico_xy(lat_min, lon_max)
        self.x0, self.y0 = int(xa), int(ya)
        CACHE.mkdir(exist_ok=True)
        linhas = []
        for y in range(self.y0, int(yb) + 1):
            blocos = []
            for x in range(self.x0, int(xb) + 1):
                f = CACHE / f"{ZOOM}_{x}_{y}.png"
                if not f.exists():
                    urllib.request.urlretrieve(URL.format(z=ZOOM, x=x, y=y), f)
                rgb = plt.imread(f)[:, :, :3] * 255
                # formato terrarium: altitude = R*256 + G + B/256 - 32768
                blocos.append(rgb[:, :, 0] * 256 + rgb[:, :, 1] + rgb[:, :, 2] / 256 - 32768)
            linhas.append(np.hstack(blocos))
        self.z = np.vstack(linhas)
        self.m_px = 40075016.686 * math.cos(math.radians((lat_min + lat_max) / 2)) / (2 ** ZOOM * 256)
        self.origem = (0.0, 0.0)          # pixel (coluna, linha) da origem local

    def pixel(self, lat, lon):
        x, y = mosaico_xy(lat, lon)
        return (x - self.x0) * 256, (y - self.y0) * 256

    def definir_origem(self, lat, lon):
        self.origem = self.pixel(lat, lon)

    def local(self, lat, lon):
        """lat/lon -> (x, y) locais em metros."""
        c, l = self.pixel(lat, lon)
        return (c - self.origem[0]) * self.m_px, (l - self.origem[1]) * self.m_px

    def alt(self, x, y):
        c = int(round(self.origem[0] + x / self.m_px))
        l = int(round(self.origem[1] + y / self.m_px))
        return float(self.z[l, c])

    def recorte(self, xs, ys, margem, ficheiro):
        """Guarda o relevo a volta dos pontos (xs, ys), para a animacao."""
        c0 = int(self.origem[0] + (min(xs) - margem) / self.m_px)
        c1 = int(self.origem[0] + (max(xs) + margem) / self.m_px)
        l0 = int(self.origem[1] + (min(ys) - margem) / self.m_px)
        l1 = int(self.origem[1] + (max(ys) + margem) / self.m_px)
        np.savez_compressed(ficheiro, z=self.z[l0:l1, c0:c1].astype(np.float32),
                            x0=(c0 - self.origem[0]) * self.m_px,
                            y0=(l0 - self.origem[1]) * self.m_px, m_px=self.m_px)
        return (l0, l1, c0, c1)


def difracao_db(v):
    """Perda por difracao em gume de faca, ITU-R P.526 (aproximacao de J(v))."""
    if v <= -0.78:
        return 0.0
    return 6.9 + 20 * math.log10(math.sqrt((v - 0.1) ** 2 + 1) + v - 0.1)


def ligacao(a, b, alt, sombra, ha=ALTURA_ANTENA_M, hb=ALTURA_ANTENA_M):
    """Potencia recebida (dBm) e taxa de sucesso entre os nos a e b (tuplos
    id, x, y, z) com antenas a ha e hb metros do chao."""
    lam = 3e8 / FREQ_HZ
    za, zb = a[3] + ha, b[3] + hb
    d = math.dist((a[1], a[2], za), (b[1], b[2], zb))
    perda = 20 * math.log10(4 * math.pi / lam) + 10 * N_PERDA * math.log10(d)
    # ponto do perfil que mais obstrui (maior parametro de Fresnel-Kirchhoff v)
    v_max = -10.0
    for k in range(1, 100):
        t = k / 100
        h = alt(a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t) - (za + (zb - za) * t)
        d1, d2 = d * t, d * (1 - t)
        v_max = max(v_max, h * math.sqrt(2 / lam * (d1 + d2) / (d1 * d2)))
    prx = P_TX_DBM + 2 * GANHO_DBI - perda - difracao_db(v_max) + sombra
    taxa = 1 / (1 + math.exp(-(prx - SENSIB_DBM - MEIO_DB) / TRANSICAO_DB))
    return prx, taxa


def todas_ligacoes(nos, alt, semente, alturas=None):
    """Ligacoes entre todos os pares de nos com taxa >= TAXA_MIN, como
    (a, b, taxa, prx), uma por par. alturas: {id: altura da antena}.
    O sombreamento de cada par depende so da semente e dos dois IDs, por
    isso acrescentar um no nao muda as ligacoes que ja existiam."""
    alturas = alturas or {}
    ligs = []
    for i, n in enumerate(nos):
        for m in nos[i + 1:]:
            sombra = random.Random(f"{semente}-{n[0]}-{m[0]}").gauss(0, SOMBRA_DB)
            prx, taxa = ligacao(n, m, alt, sombra,
                                   alturas.get(n[0], ALTURA_ANTENA_M),
                                   alturas.get(m[0], ALTURA_ANTENA_M))
            if taxa >= TAXA_MIN:
                ligs.append((n[0], m[0], taxa, prx))
    return ligs


def saltos_ate_raiz(ligs, raiz=1):
    """{id: saltos} pelas ligacoes com taxa >= TAXA_BOA (a raiz nao entra)."""
    return rede.saltos(((a, b) for a, b, taxa, _ in ligs if taxa >= TAXA_BOA), raiz)


def escrever(nos, ligs, ficheiro_pos, ficheiro_lig, cabecalho):
    """Posicoes "id x y z" e ligacoes dirigidas "origem destino taxa rssi"."""
    with open(ficheiro_pos, "w") as f:
        f.write(cabecalho)
        for n in nos:
            f.write(f"{n[0]} {n[1]:.1f} {n[2]:.1f} {n[3]:.1f}\n")
    with open(ficheiro_lig, "w") as f:
        f.write("# Ligacoes com relevo real (terreno.py): origem destino taxa rssi_dBm\n")
        for a, b, taxa, prx in ligs:
            f.write(f"{a} {b} {taxa:.3f} {prx:.1f}\n{b} {a} {taxa:.3f} {prx:.1f}\n")


def resumo(nos, ligs):
    saltos = saltos_ate_raiz(ligs)
    hist = {}
    for h in saltos.values():
        hist[h] = hist.get(h, 0) + 1
    taxas = [t for _, _, t, _ in ligs]
    print(f"{len(nos) - 1} nos alem da raiz, entre {min(n[3] for n in nos[1:]):.0f} e "
          f"{max(n[3] for n in nos[1:]):.0f} m; raiz a {nos[0][3]:.0f} m")
    print(f"saltos ate a raiz (ligacoes >= {100 * TAXA_BOA:.0f} %):", dict(sorted(hist.items())),
          f"; sem caminho: {len(nos) - 1 - len(saltos)}")
    print(f"{len(ligs)} ligacoes (>= 5 %): {sum(t >= TAXA_BOA for t in taxas)} boas (>= {100 * TAXA_BOA:.0f} %), "
          f"{sum(0.5 <= t < TAXA_BOA for t in taxas)} medias, {sum(t < 0.5 for t in taxas)} fracas")


def desenhar_ligacoes(ax, nos, ligs):
    pos = {n[0]: n for n in nos}
    for a, b, taxa, _ in ligs:
        ax.plot([pos[a][1], pos[b][1]], [pos[a][2], pos[b][2]], "-", lw=0.6 + 1.5 * taxa,
                color="#1b6e3a" if taxa >= TAXA_BOA else "#d98c00" if taxa >= 0.5 else "#b0b0b0")
