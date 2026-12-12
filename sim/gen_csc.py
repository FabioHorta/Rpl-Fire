#!/usr/bin/env python3
"""
Gera uma simulacao do Cooja (.csc) para o rpl-fire: uma floresta em grelha
com a raiz do DODAG num dos lados.

Disposicao (vista de cima, rows=3, cols=4):

             x=0      x=s      x=2s     x=3s     x=4s
    y=0               [2]      [5]      [8]      [11]
    y=s     (1)       [3]      [6]      [9]      [12]
    y=2s              [4]      [7]      [10]     [13]

    (1) = raiz (border router); [n] = sensor com ID n.
    Os IDs crescem coluna a coluna a partir da raiz, por isso os nos
    mais afastados (mais saltos) tem os IDs mais altos.

Com --layout serra, cada sensor e deslocado aleatoriamente a volta da sua
posicao na grelha (--jitter, com distancia minima entre nos) e ganha uma
altitude z: a raiz fica no cimo (como uma antena na Torre) e os sensores
descem a encosta ate ao vale. O UDGM do Cooja mede a distancia a 3D, por
isso a altitude conta para o alcance do radio. O gerador confirma que todos
os sensores tem caminho ate a raiz; se nao tiverem, tenta outra disposicao.

O script pode ter parametros {{NOME}}, preenchidos com --param NOME=valor.

Exemplos:
    python3 gen_csc.py --rows 4 --cols 5 --script scripts/val5a.js \
        --title "rpl-fire 20 sensores" --out val5a.csc
    python3 gen_csc.py --layout serra --rows 4 --cols 5 --spacing 45 \
        --range 60 --script scripts/fogo.js --param VELOCIDADE=0.5 \
        --param ARDE_S=60 --title "rpl-fire serra" --out demo.csc
"""
import argparse
import math
import random
import re
import sys
from collections import deque
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent / "topologias"))
import rede   # noqa: E402

MOTE_INTERFACES = [
    "org.contikios.cooja.interfaces.Position",
    "org.contikios.cooja.interfaces.Battery",
    "org.contikios.cooja.contikimote.interfaces.ContikiVib",
    "org.contikios.cooja.contikimote.interfaces.ContikiMoteID",
    "org.contikios.cooja.contikimote.interfaces.ContikiRS232",
    "org.contikios.cooja.contikimote.interfaces.ContikiBeeper",
    "org.contikios.cooja.interfaces.RimeAddress",
    "org.contikios.cooja.interfaces.IPAddress",
    "org.contikios.cooja.contikimote.interfaces.ContikiRadio",
    "org.contikios.cooja.contikimote.interfaces.ContikiButton",
    "org.contikios.cooja.contikimote.interfaces.ContikiPIR",
    "org.contikios.cooja.contikimote.interfaces.ContikiClock",
    "org.contikios.cooja.contikimote.interfaces.ContikiLED",
    "org.contikios.cooja.contikimote.interfaces.ContikiCFS",
    "org.contikios.cooja.interfaces.Mote2MoteRelations",
    "org.contikios.cooja.interfaces.MoteAttributes",
]


def mote_xml(mote_id, x, y, z=0.0):
    return f"""      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="{x:.1f}" y="{y:.1f}" z="{z:.1f}" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>{mote_id}</id>
        </interface_config>
      </mote>
"""


def motetype_xml(description, source, target, motes, make_args, clean=False):
    interfaces = "".join(f"      <moteinterface>{i}</moteinterface>\n"
                         for i in MOTE_INTERFACES)
    extra = (" " + make_args) if make_args else ""
    # clean: as variantes (OF, MOP) mudam a configuracao; nao reaproveitar
    # objetos compilados com outra variante
    commands = (f"$(MAKE) TARGET=cooja clean\n" if clean else "") + \
        f"$(MAKE) -j$(CPUS) {target} TARGET=cooja{extra}"
    return f"""    <motetype>
      org.contikios.cooja.contikimote.ContikiMoteType
      <description>{description}</description>
      <source>[CONTIKI_DIR]/examples/rpl-fire/{source}</source>
      <commands>{commands}</commands>
{interfaces}{"".join(motes)}    </motetype>
"""


def layout(rows, cols, spacing):
    """Grelha regular. Devolve a raiz e a lista de sensores, como (id, x, y, z)."""
    root = (1, 0.0, (rows - 1) * spacing / 2, 0.0)
    sensors = []
    next_id = 2
    for c in range(cols):
        for r in range(rows):
            sensors.append((next_id, (c + 1) * spacing, r * spacing, 0.0))
            next_id += 1
    return root, sensors


def layout_serra(rows, cols, spacing, jitter, height, rng):
    """Encosta irregular: grelha com deslocamentos aleatorios (no maximo
    jitter * spacing em cada eixo), distancia minima de 0.5 * spacing entre
    nos, e altitude que desce linearmente da raiz (cimo) ate ao vale."""
    root_x, root_y = 0.0, (rows - 1) * spacing / 2
    max_dist = math.hypot(cols * spacing, (rows - 1) * spacing / 2)
    placed = [(root_x, root_y)]
    sensors = []
    next_id = 2
    for c in range(cols):
        for r in range(rows):
            for _ in range(100):
                x = (c + 1) * spacing + rng.uniform(-jitter, jitter) * spacing
                y = r * spacing + rng.uniform(-jitter, jitter) * spacing
                if all(math.hypot(x - px, y - py) >= 0.5 * spacing for px, py in placed):
                    break
            placed.append((x, y))
            z = height * (1 - math.hypot(x - root_x, y - root_y) / max_dist)
            sensors.append((next_id, x, y, z))
            next_id += 1
    root = (1, root_x, root_y, height)
    return root, sensors


def layout_file(path):
    """Posicoes lidas de um ficheiro: uma linha "id x y [z]" por no; o no 1 e
    a raiz. Linhas vazias e comecadas por # sao ignoradas."""
    root, sensors = None, []
    for line in Path(path).read_text().splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        f = line.split()
        node = (int(f[0]), float(f[1]), float(f[2]), float(f[3]) if len(f) > 3 else 0.0)
        if node[0] == 1:
            root = node
        else:
            sensors.append(node)
    if root is None:
        sys.exit(f"{path}: falta a raiz (no 1)")
    return root, sensors


def hops_from_root(root, sensors, radio_range):
    """Saltos minimos de cada sensor ate a raiz (pesquisa em largura com o
    alcance do UDGM, a 3D). Devolve {id: saltos}; falta o id se nao houver
    caminho."""
    nodes = [root] + sensors
    hops = {root[0]: 0}
    queue = deque([root])
    while queue:
        a = queue.popleft()
        for b in nodes:
            if b[0] not in hops and math.dist(a[1:], b[1:]) <= radio_range:
                hops[b[0]] = hops[a[0]] + 1
                queue.append(b)
    del hops[root[0]]
    return hops


def read_links(path):
    """Ligacoes para o DGRM: uma linha "origem destino taxa_sucesso rssi_dBm"
    por ligacao dirigida. Linhas vazias e comecadas por # sao ignoradas."""
    links = []
    for line in Path(path).read_text().splitlines():
        line = line.split("#")[0].strip()
        if line:
            f = line.split()
            links.append((int(f[0]), int(f[1]), float(f[2]), float(f[3])))
    return links


def hops_from_links(root, links):
    """Como hops_from_root, mas pelas ligacoes do DGRM com margem (taxa >=
    rede.TAXA_BOA) nos dois sentidos."""
    ratio = {(s, d): r for s, d, r, _ in links}
    return rede.saltos(((s, d) for (s, d), r in ratio.items()
                        if min(r, ratio.get((d, s), 0)) >= rede.TAXA_BOA), root[0])


def dgrm_xml(links):
    edges = ""
    for s, d, r, rssi in links:
        edges += f"""      <edge>
        <source>{s}</source>
        <dest>
          org.contikios.cooja.radiomediums.DGRMDestinationRadio
          <radio>{d}</radio>
          <ratio>{r:.3f}</ratio>
          <signal>{rssi:.1f}</signal>
          <lqi>105</lqi>
          <delay>0</delay>
          <channel>-1</channel>
        </dest>
      </edge>
"""
    return f"""    <radiomedium>
      org.contikios.cooja.radiomediums.DirectedGraphMedium
{edges}    </radiomedium>
"""


def plugins_xml(nodes, script, radio_skin="UDGMVisualizerSkin"):
    # Janela Network grande; escala calculada para todos os nos caberem,
    # com margem para os textos por baixo de cada no
    width, height = 1250, 820
    xs = [n[1] for n in nodes]
    ys = [n[2] for n in nodes]
    world_w = max(max(xs) - min(xs), 1.0)
    world_h = max(max(ys) - min(ys), 1.0)
    scale = min((width - 160) / world_w, (height - 200) / world_h)
    tx = 70 - min(xs) * scale
    ty = 50 - min(ys) * scale
    log_w = 650
    return f"""  <plugin>
    org.contikios.cooja.plugins.Visualizer
    <plugin_config>
      <moterelations>true</moterelations>
      <skin>org.contikios.cooja.plugins.skins.IDVisualizerSkin</skin>
      <skin>org.contikios.cooja.plugins.skins.{radio_skin}</skin>
      <skin>org.contikios.cooja.plugins.skins.TrafficVisualizerSkin</skin>
      <skin>org.contikios.cooja.plugins.skins.AttributeVisualizerSkin</skin>
      <viewport>{scale:.4f} 0.0 0.0 {scale:.4f} {tx:.1f} {ty:.1f}</viewport>
    </plugin_config>
    <bounds x="0" y="0" height="{height}" width="{width}" z="1" />
  </plugin>
  <plugin>
    org.contikios.cooja.plugins.LogListener
    <plugin_config>
      <filter>EV </filter>
      <formatted_time />
      <coloring />
    </plugin_config>
    <bounds x="{width}" y="0" height="{height}" width="{log_w}" z="2" />
  </plugin>
  <plugin>
    org.contikios.cooja.plugins.ScriptRunner
    <plugin_config>
      <script>{escape(script)}</script>
      <active>true</active>
    </plugin_config>
    <bounds x="0" y="{height}" height="260" width="{width + log_w}" z="3" />
  </plugin>
"""


def fill_params(script, params):
    """Substitui {{NOME}} no script pelos valores de --param NOME=valor."""
    values = {}
    for item in params:
        name, sep, value = item.partition("=")
        if not sep:
            sys.exit(f"--param {item}: use NOME=valor")
        values[name] = value
    script = re.sub(r"\{\{(\w+)\}\}",
                    lambda m: values.get(m.group(1), m.group(0)), script)
    missing = sorted(set(re.findall(r"\{\{(\w+)\}\}", script)))
    if missing:
        sys.exit("faltam parametros do script: "
                 + ", ".join(f"--param {m}=..." for m in missing))
    return script


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--layout", choices=["grelha", "serra", "ficheiro"], default="grelha",
                   help="grelha regular, encosta irregular com altitude, ou posicoes de --positions")
    p.add_argument("--positions", help="ficheiro com as posicoes (--layout ficheiro)")
    p.add_argument("--rows", type=int, default=4, help="linhas de sensores")
    p.add_argument("--cols", type=int, default=5, help="colunas de sensores")
    p.add_argument("--spacing", type=float, default=30.0,
                   help="distancia entre sensores vizinhos (m)")
    p.add_argument("--jitter", type=float, default=0.3,
                   help="serra: deslocamento maximo, em fracao do espacamento")
    p.add_argument("--height", type=float, default=30.0,
                   help="serra: desnivel entre a raiz (cimo) e o vale (m)")
    p.add_argument("--layout-seed", type=int, default=1,
                   help="serra: semente da disposicao dos nos")
    p.add_argument("--range", type=float, default=50.0,
                   help="alcance de transmissao do UDGM (m)")
    p.add_argument("--interference", type=float, default=100.0,
                   help="alcance de interferencia do UDGM (m)")
    p.add_argument("--rx-ratio", type=float, default=1.0,
                   help="success_ratio_rx do UDGM (probabilidade no limite do alcance)")
    p.add_argument("--links", help="ficheiro de ligacoes: usa o DGRM (rede por ligacoes, "
                   "com taxa de sucesso e RSSI por ligacao) em vez do UDGM")
    p.add_argument("--seed", type=int, default=1, help="semente aleatoria da simulacao")
    p.add_argument("--make-args", default="",
                   help="argumentos extra do make (ex.: OF=of0 MOP=storing)")
    p.add_argument("--script", required=True, help="ficheiro .js do ScriptRunner")
    p.add_argument("--param", action="append", default=[],
                   help="parametro do script, NOME=valor (pode repetir)")
    p.add_argument("--title", default="rpl-fire")
    p.add_argument("--out", required=True, help="ficheiro .csc a gerar")
    a = p.parse_args()

    comum = Path(__file__).resolve().parent / "scripts" / "comum.js"
    script = fill_params(comum.read_text() + Path(a.script).read_text(), a.param)
    # O Cooja retira os comentários /* */ com uma expressao regular recursiva
    # que rebenta a pilha (StackOverflowError) com comentarios longos; por
    # isso retiramo-los aqui. O ficheiro .js continua comentado.
    script = re.sub(r"/\*.*?\*/", "", script, flags=re.S)
    # O parser do Cooja apaga tudo depois de "//" numa linha
    for line in script.splitlines():
        if "//" in line:
            sys.exit(f"{a.script} (ou comum.js): o Cooja nao aceita '//', use /* */: {line.strip()}")

    # Disposicao dos nos; na serra, repete ate todos terem caminho ate a raiz
    if a.links and a.layout != "ficheiro":
        sys.exit("--links so funciona com --layout ficheiro (os IDs tem de bater certo)")
    if a.layout == "grelha":
        root, sensors = layout(a.rows, a.cols, a.spacing)
        hops = hops_from_root(root, sensors, a.range)
    elif a.layout == "ficheiro":
        if not a.positions:
            sys.exit("--layout ficheiro precisa de --positions")
        root, sensors = layout_file(a.positions)
        if a.links:
            links = read_links(a.links)
            hops = hops_from_links(root, links)
        else:
            hops = hops_from_root(root, sensors, a.range)
    else:
        rng = random.Random(a.layout_seed)
        for attempt in range(200):
            root, sensors = layout_serra(a.rows, a.cols, a.spacing,
                                         a.jitter, a.height, rng)
            hops = hops_from_root(root, sensors, a.range)
            if len(hops) == len(sensors):
                break
        else:
            sys.exit("nao encontrei uma disposicao ligada: aumente --range "
                     "ou reduza --spacing/--jitter")
    if len(hops) < len(sensors):
        sys.exit(f"{len(sensors) - len(hops)} sensores sem caminho ate a raiz")

    root_type = motetype_xml("root", "root-node.c", "root-node.cooja",
                             [mote_xml(*root)], a.make_args, clean=True)
    sensor_type = motetype_xml("sensor", "sensor-node.c", "sensor-node.cooja",
                               [mote_xml(*s) for s in sensors], a.make_args)

    csc = f"""<?xml version="1.0" encoding="UTF-8"?>
<simconf version="2022112801">
  <simulation>
    <title>{escape(a.title)}</title>
    <randomseed>{a.seed}</randomseed>
    <motedelay_us>1000000</motedelay_us>
{dgrm_xml(links) if a.links else f"""    <radiomedium>
      org.contikios.cooja.radiomediums.UDGM
      <transmitting_range>{a.range}</transmitting_range>
      <interference_range>{a.interference}</interference_range>
      <success_ratio_tx>1.0</success_ratio_tx>
      <success_ratio_rx>{a.rx_ratio}</success_ratio_rx>
    </radiomedium>
"""}    <events>
      <logoutput>40000</logoutput>
    </events>
{root_type}{sensor_type}  </simulation>
{plugins_xml([root] + sensors, script, "DGRMVisualizerSkin" if a.links else "UDGMVisualizerSkin")}</simconf>
"""
    Path(a.out).write_text(csc)
    hist = {}
    for h in hops.values():
        hist[h] = hist.get(h, 0) + 1
    print(f"{a.out}: {a.layout}, raiz + {len(sensors)} sensores, "
          + (f"DGRM com {len(links)} ligacoes ({a.links}), " if a.links else
             f"alcance {a.range:g} m, rx {a.rx_ratio}, ")
          + f"semente {a.seed}"
          + (f", make {a.make_args}" if a.make_args else ""))
    print("  saltos minimos (saltos:nos): "
          + " ".join(f"{h}:{hist[h]}" for h in sorted(hist)))


if __name__ == "__main__":
    main()
