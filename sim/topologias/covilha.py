#!/usr/bin/env python3
"""
Topologia da demonstracao na Covilha: interface urbano-florestal, com
relevo real e dados do OpenStreetMap (edificios, vegetacao, bombeiros).

  - Raiz (border router): no ultimo edificio da zona densa da cidade, na
    orla oeste (a subir para a serra), a latitude do quartel dos Bombeiros
    Voluntarios da Covilha. Tem energia e Internet (fibra/4G): o alarme sai
    da rede RPL pela raiz e segue pela Internet para os bombeiros (esse
    troco nao e simulado). Antena num mastro de ALTURA_RAIZ_M.
  - Sensores: dentro das manchas de vegetacao do OpenStreetMap (mata,
    floresta, mato, charneca), a mais de 40 m de edificios, os mais
    proximos da raiz, com pelo menos --espaco metros entre eles.
  - Pontes: nos com o mesmo firmware na encosta entre a floresta e a cidade,
    acrescentados um a um ate todos os sensores terem caminho ate a raiz
    por ligacoes com pelo menos 90 % de sucesso (margem de projeto).

As ligacoes radio usam o modelo de terreno.py (distancia + difracao no
relevo + sombreamento), para o DGRM do Cooja.

Dados OSM: (c) contribuidores do OpenStreetMap, licenca ODbL. Ficam em
covilha-osm.json (descarregados pela API Overpass na primeira vez).

Saidas (nesta pasta):
  (prefixo --nome, por omissao "covilha")
  covilha.txt            posicoes "id x y z" (--positions do gen_csc.py)
  covilha-ligacoes.txt   ligacoes para o DGRM (--links do gen_csc.py)
  covilha-relevo.npz     recorte do relevo, para a animacao
  covilha-mapa.json      edificios, vegetacao, bombeiros e pontes, em
                         coordenadas locais, para a animacao

Uso (a partir de examples/rpl-fire):
    python3 sim/topologias/covilha.py --preview /tmp/covilha.png
"""
import argparse
import json
import math
import time
import urllib.parse
import urllib.request

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib.path import Path as Caminho           # noqa: E402
from matplotlib.patches import Polygon                # noqa: E402

import terreno                                        # noqa: E402

AQUI = terreno.AQUI
BBOX = (40.26, -7.54, 40.31, -7.48)                   # lat_min, lon_min, lat_max, lon_max
OSM = AQUI / "covilha-osm.json"
OVERPASS = "https://overpass-api.de/api/interpreter"
VEGETACAO = ("wood", "forest", "scrub", "heath")
ALTURA_RAIZ_M = 6.0
LONGE_CASAS_M = 40.0


# ------------------------------------------------------------ OpenStreetMap
def overpass(consulta):
    """Consulta a API Overpass, com novas tentativas se estiver ocupada."""
    dados = urllib.parse.urlencode({"data": consulta}).encode()
    espera = 10
    for _ in range(6):
        try:
            pedido = urllib.request.Request(OVERPASS, data=dados,
                                            headers={"User-Agent": "rpl-fire-sim/1.0"})
            with urllib.request.urlopen(pedido, timeout=150) as r:
                return json.load(r)
        except Exception as e:              # servidor ocupado (502/504) ou resposta nao JSON
            print(f"  Overpass: {e}; nova tentativa em {espera} s")
            time.sleep(espera)
            espera *= 2
    raise SystemExit("a API Overpass nao respondeu")


def dados_osm():
    if OSM.exists():
        return json.loads(OSM.read_text())
    b = "({},{},{},{})".format(*BBOX)
    bomb = overpass(f'[out:json][timeout:60];nwr["amenity"="fire_station"]{b};out center tags;')
    edif = overpass(f'[out:json][timeout:120];way["building"]{b};out center;')
    veg = overpass('[out:json][timeout:120];(way["landuse"="forest"]' + b +
                   ';way["natural"~"^(wood|scrub|heath)$"]' + b + ';);out geom;')
    e = bomb["elements"][0]
    c = e.get("center", e)
    d = {"fonte": "(c) contribuidores do OpenStreetMap, ODbL",
         "bombeiros": {"nome": e["tags"].get("name", "bombeiros"), "lat": c["lat"], "lon": c["lon"]},
         "edificios": [[x["center"]["lat"], x["center"]["lon"]] for x in edif["elements"]],
         "vegetacao": [{"tipo": x["tags"].get("landuse") or x["tags"].get("natural"),
                        "pontos": [[g["lat"], g["lon"]] for g in x["geometry"]]}
                       for x in veg["elements"] if len(x.get("geometry", [])) > 2]}
    OSM.write_text(json.dumps(d))
    return d


# ------------------------------------------------------------ disposicao
def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sensores", type=int, default=25, help="sensores na vegetacao")
    p.add_argument("--espaco", type=float, default=150.0, help="distancia minima entre sensores (m)")
    p.add_argument("--ponte-passo", type=float, default=170.0,
                   help="distancia a que cada ponte e posta a partir da rede ja ligada (m)")
    p.add_argument("--max-pontes", type=int, default=25)
    p.add_argument("--redundancia", action="store_true",
                   help="nenhuma ponte sozinha pode isolar nos (corredores alternativos)")
    p.add_argument("--corredor", type=float, default=300.0,
                   help="distancia minima do corredor alternativo a ponte que substitui (m)")
    p.add_argument("--grupo", type=float, default=350.0,
                   help="redundancia: sensores a menos disto pertencem ao mesmo grupo (m)")
    p.add_argument("--nome", default="covilha", help="prefixo dos ficheiros de saida")
    p.add_argument("--seed", type=int, default=1, help="semente do sombreamento")
    p.add_argument("--preview", help="PNG com o mapa, os nos e as ligacoes")
    a = p.parse_args()

    osm = dados_osm()
    rel = terreno.Relevo(*BBOX)

    # Raiz: edificio mais a oeste com pelo menos 15 vizinhos a 150 m
    # (zona densa), numa faixa de 450 m a volta da latitude dos bombeiros
    rel.definir_origem(osm["bombeiros"]["lat"], osm["bombeiros"]["lon"])
    casas = np.array([rel.local(la, lo) for la, lo in osm["edificios"]])
    vizinhos = np.array([np.sum(np.hypot(casas[:, 0] - x, casas[:, 1] - y) < 150) for x, y in casas])
    cand = casas[(vizinhos >= 15) & (np.abs(casas[:, 1]) < 450)]
    rx, ry = cand[cand[:, 0].argmin()]
    bombeiros = (-rx, -ry)                            # na nova origem (a raiz)
    rel.origem = (rel.origem[0] + rx / rel.m_px, rel.origem[1] + ry / rel.m_px)
    casas = casas - [rx, ry]
    longe_casas = lambda x, y: np.min(np.hypot(casas[:, 0] - x, casas[:, 1] - y)) > LONGE_CASAS_M

    # Sensores: pontos de uma grelha de 30 m dentro da vegetacao, do mais
    # perto para o mais longe da raiz, com pelo menos --espaco entre eles
    poligonos = []
    for v in osm["vegetacao"]:
        if v["tipo"] in VEGETACAO:
            poligonos.append((v["tipo"], [rel.local(la, lo) for la, lo in v["pontos"]]))
    caminhos = [Caminho(pts) for _, pts in poligonos]
    grelha = [(x, y) for x in np.arange(-3000, 0, 30.0) for y in np.arange(-1500, 1500, 30.0)]
    dentro = [(x, y) for x, y in grelha
              if any(c.contains_point((x, y)) for c in caminhos) and longe_casas(x, y)]
    dentro.sort(key=lambda q: math.hypot(*q))
    sensores = []
    for x, y in dentro:
        if all(math.hypot(x - sx, y - sy) >= a.espaco for sx, sy in sensores):
            sensores.append((x, y))
        if len(sensores) == a.sensores:
            break

    nos = [(1, 0.0, 0.0, rel.alt(0, 0))]
    nos += [(i + 2, x, y, rel.alt(x, y)) for i, (x, y) in enumerate(sensores)]
    alturas = {1: ALTURA_RAIZ_M}

    pontes = []

    def por_ponte(pares):
        """Poe uma ponte a --ponte-passo do no ligado r, na direcao do no
        isolado u, para o primeiro par (r, u) (do mais curto para o mais
        longo) em que a ponte fica longe de casas e a pelo menos 60 m de
        outros nos. Desvia para o lado se cair em cima de casas."""
        for r, u in sorted(pares, key=lambda ru: math.dist(ru[0][1:3], ru[1][1:3])):
            d = math.dist(r[1:3], u[1:3])
            f = min(a.ponte_passo, d / 2) / d
            x, y = r[1] + (u[1] - r[1]) * f, r[2] + (u[2] - r[2]) * f
            for desvio in (0, 30, -30, 60, -60, 90, -90):
                px_, py_ = x - (u[2] - r[2]) / d * desvio, y + (u[1] - r[1]) / d * desvio
                if longe_casas(px_, py_) and all(math.dist((px_, py_), n[1:3]) >= 60 for n in nos):
                    if len(pontes) >= a.max_pontes:
                        raise SystemExit(f"limite de {a.max_pontes} pontes atingido")
                    nid = len(nos) + 1
                    nos.append((nid, px_, py_, rel.alt(px_, py_)))
                    pontes.append(nid)
                    return
        raise SystemExit("nao encontrei sitio para mais uma ponte")

    # Pontes: enquanto houver sensores sem caminho, poe uma ponte a
    # --ponte-passo do no ligado mais proximo, na direcao do sensor isolado
    while True:
        ligs = terreno.todas_ligacoes(nos, rel.alt, a.seed, alturas)
        ligados = set(terreno.saltos_ate_raiz(ligs)) | {1}
        isolados = [n for n in nos if n[0] not in ligados]
        if not isolados:
            break
        por_ponte([(r, u) for r in nos if r[0] in ligados for u in isolados])

    # Redundancia: cada grupo de sensores (mancha: sensores a menos de
    # --grupo m uns dos outros) tem o seu proprio corredor de pontes ate a
    # raiz, que nao passa por outros grupos nem pelas pontes ja existentes
    # (exceto as que ficam dentro da propria mancha). Assim o fogo num
    # grupo, ou no corredor partilhado, nao isola os outros.
    if a.redundancia:
        sens = nos[1:len(sensores) + 1]
        ids_sensores = {n[0] for n in sens}
        viz = {n[0]: {m[0] for m in sens if m is not n and math.dist(n[1:3], m[1:3]) <= a.grupo}
               for n in sens}
        grupos, vistos = [], set()
        for s0 in sorted(ids_sensores):
            if s0 in vistos:
                continue
            grupo, pilha = set(), [s0]
            while pilha:
                n = pilha.pop()
                if n not in grupo:
                    grupo.add(n)
                    pilha.extend(viz.get(n, ()))
            vistos |= grupo
            grupos.append(grupo)
        for grupo in grupos:
            corredor = set()
            internas = {b for b in pontes if any(
                math.dist(nos[b - 1][1:3], nos[g - 1][1:3]) <= 150 for g in grupo)}
            while True:
                permitidos = {1} | grupo | internas | corredor
                ligs_g = [l for l in ligs if l[0] in permitidos and l[1] in permitidos]
                ligados = set(terreno.saltos_ate_raiz(ligs_g)) | {1}
                if grupo <= ligados:
                    break
                por_ponte([(r, u) for r in nos if r[0] in ligados
                           for u in nos if u[0] in grupo])
                corredor.add(pontes[-1])
                ligs = terreno.todas_ligacoes(nos, rel.alt, a.seed, alturas)
            print(f"grupo de {len(grupo)} sensores: corredor proprio com {len(corredor)} pontes "
                  f"{sorted(corredor)}")

    # Saidas
    terreno.escrever(nos, ligs, AQUI / f"{a.nome}.txt", AQUI / f"{a.nome}-ligacoes.txt",
                     "# Covilha: raiz na orla oeste da cidade, sensores na vegetacao (OSM),\n"
                     f"# pontes {' '.join(map(str, pontes))}. Gerado por covilha.py; x para este,\n"
                     f"# y para sul (m), z = altitude (m). seed={a.seed}\n")
    xs, ys = [n[1] for n in nos], [n[2] for n in nos]
    xs.append(bombeiros[0])
    ys.append(bombeiros[1])
    l0, l1, c0, c1 = rel.recorte(xs, ys, 300, AQUI / f"{a.nome}-relevo.npz")
    caixa = (min(xs) - 300, max(xs) + 300, min(ys) - 300, max(ys) + 300)
    na_caixa = lambda x, y: caixa[0] <= x <= caixa[1] and caixa[2] <= y <= caixa[3]
    mapa = {"fonte": osm["fonte"],
            "bombeiros": {"nome": osm["bombeiros"]["nome"], "x": bombeiros[0], "y": bombeiros[1]},
            "raiz_altura_antena_m": ALTURA_RAIZ_M,
            "pontes": pontes,
            "edificios": [[round(x, 1), round(y, 1)] for x, y in casas if na_caixa(x, y)],
            "vegetacao": [{"tipo": t, "pontos": [[round(x, 1), round(y, 1)] for x, y in pts]}
                          for t, pts in poligonos if any(na_caixa(x, y) for x, y in pts)]}
    (AQUI / f"{a.nome}-mapa.json").write_text(json.dumps(mapa))

    terreno.resumo(nos, ligs)
    print(f"{len(sensores)} sensores na vegetacao + {len(pontes)} pontes {pontes}; "
          f"raiz a {math.hypot(*bombeiros):.0f} m dos bombeiros")

    if a.preview:
        fig, ax = plt.subplots(figsize=(12, 9))
        ext = ((c0 - rel.origem[0]) * rel.m_px, (c1 - rel.origem[0]) * rel.m_px,
               (l1 - rel.origem[1]) * rel.m_px, (l0 - rel.origem[1]) * rel.m_px)
        zc = rel.z[l0:l1, c0:c1]
        ax.imshow(zc, cmap="Greys_r", alpha=0.3, extent=ext)
        cs = ax.contour(zc, levels=range(400, 1500, 25), colors="#7a6a50", linewidths=0.4,
                        extent=(ext[0], ext[1], ext[3], ext[2]), origin="upper")
        ax.clabel(cs, fontsize=6, fmt="%d")
        for _, pts in poligonos:
            ax.add_patch(Polygon(pts, closed=True, fc="#2e9d4f", ec="none", alpha=0.35))
        ax.plot(casas[:, 0], casas[:, 1], ".", color="#c0392b", ms=2, alpha=0.5)
        terreno.desenhar_ligacoes(ax, nos, ligs)
        for n in nos:
            cor, forma = ("#257de0", "s") if n[0] == 1 else \
                         ("#8e44ad", "D") if n[0] in pontes else ("#f47230", "o")
            ax.plot(n[1], n[2], forma, color=cor, ms=8, zorder=5)
            ax.text(n[1] + 12, n[2] - 12, str(n[0]), fontsize=7, zorder=6)
        ax.plot(*bombeiros, "b*", ms=16)
        ax.text(bombeiros[0] + 20, bombeiros[1], osm["bombeiros"]["nome"], color="b", fontsize=8)
        ax.plot([0, bombeiros[0]], [0, bombeiros[1]], "--", color="#257de0", lw=1)
        ax.set_xlim(caixa[0], caixa[1])
        ax.set_ylim(caixa[3], caixa[2])
        ax.set_aspect("equal")
        ax.set_title("Covilha: raiz (quadrado), sensores (laranja), pontes (losango); "
                     "dados (c) OpenStreetMap")
        fig.savefig(a.preview, dpi=90)


if __name__ == "__main__":
    main()
