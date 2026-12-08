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

Exemplo:
    python3 gen_csc.py --rows 4 --cols 5 --script scripts/val5a.js \
        --title "rpl-fire 20 sensores" --out val5a.csc
"""
import argparse
import sys
from pathlib import Path
from xml.sax.saxutils import escape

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


def mote_xml(mote_id, x, y):
    return f"""      <mote>
        <interface_config>
          org.contikios.cooja.interfaces.Position
          <pos x="{x:.1f}" y="{y:.1f}" />
        </interface_config>
        <interface_config>
          org.contikios.cooja.contikimote.interfaces.ContikiMoteID
          <id>{mote_id}</id>
        </interface_config>
      </mote>
"""


def motetype_xml(description, source, target, motes, make_args):
    interfaces = "".join(f"      <moteinterface>{i}</moteinterface>\n"
                         for i in MOTE_INTERFACES)
    extra = (" " + make_args) if make_args else ""
    return f"""    <motetype>
      org.contikios.cooja.contikimote.ContikiMoteType
      <description>{description}</description>
      <source>[CONTIKI_DIR]/examples/rpl-fire/{source}</source>
      <commands>$(MAKE) -j$(CPUS) {target} TARGET=cooja{extra}</commands>
{interfaces}{"".join(motes)}    </motetype>
"""


def layout(rows, cols, spacing):
    """Devolve a posicao da raiz e a lista (id, x, y) dos sensores."""
    root = (1, 0.0, (rows - 1) * spacing / 2)
    sensors = []
    next_id = 2
    for c in range(cols):
        for r in range(rows):
            sensors.append((next_id, (c + 1) * spacing, r * spacing))
            next_id += 1
    return root, sensors


def plugins_xml(rows, cols, spacing, script):
    # Janela Network: escala para a floresta ocupar a janela, com margem
    width, height = 900, 620
    world_w = (cols + 1) * spacing
    world_h = max((rows - 1) * spacing, spacing)
    scale = min((width - 120) / world_w, (height - 160) / world_h)
    tx = 60
    ty = (height - 40 - world_h * scale) / 2
    return f"""  <plugin>
    org.contikios.cooja.plugins.Visualizer
    <plugin_config>
      <moterelations>true</moterelations>
      <skin>org.contikios.cooja.plugins.skins.IDVisualizerSkin</skin>
      <skin>org.contikios.cooja.plugins.skins.UDGMVisualizerSkin</skin>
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
    <bounds x="{width}" y="0" height="{height}" width="700" z="2" />
  </plugin>
  <plugin>
    org.contikios.cooja.plugins.ScriptRunner
    <plugin_config>
      <script>{escape(script)}</script>
      <active>true</active>
    </plugin_config>
    <bounds x="0" y="{height}" height="300" width="{width + 700}" z="3" />
  </plugin>
"""


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--rows", type=int, default=4, help="linhas de sensores")
    p.add_argument("--cols", type=int, default=5, help="colunas de sensores")
    p.add_argument("--spacing", type=float, default=30.0,
                   help="distancia entre sensores vizinhos (m)")
    p.add_argument("--range", type=float, default=50.0,
                   help="alcance de transmissao do UDGM (m)")
    p.add_argument("--interference", type=float, default=100.0,
                   help="alcance de interferencia do UDGM (m)")
    p.add_argument("--rx-ratio", type=float, default=1.0,
                   help="success_ratio_rx do UDGM (probabilidade no limite do alcance)")
    p.add_argument("--seed", type=int, default=1, help="semente aleatoria")
    p.add_argument("--make-args", default="",
                   help="argumentos extra do make (ex.: MAKE_ROUTING=MAKE_ROUTING_RPL_CLASSIC)")
    p.add_argument("--script", required=True, help="ficheiro .js do ScriptRunner")
    p.add_argument("--title", default="rpl-fire")
    p.add_argument("--out", required=True, help="ficheiro .csc a gerar")
    a = p.parse_args()

    script = Path(a.script).read_text()
    # O parser do Cooja apaga tudo depois de "//" numa linha
    for n, line in enumerate(script.splitlines(), 1):
        if "//" in line:
            sys.exit(f"{a.script}:{n}: o Cooja nao aceita '//'; use /* */")

    root, sensors = layout(a.rows, a.cols, a.spacing)
    root_type = motetype_xml("root", "root-node.c", "root-node.cooja",
                             [mote_xml(*root)], a.make_args)
    sensor_type = motetype_xml("sensor", "sensor-node.c", "sensor-node.cooja",
                               [mote_xml(*s) for s in sensors], a.make_args)

    csc = f"""<?xml version="1.0" encoding="UTF-8"?>
<simconf version="2022112801">
  <simulation>
    <title>{escape(a.title)}</title>
    <randomseed>{a.seed}</randomseed>
    <motedelay_us>1000000</motedelay_us>
    <radiomedium>
      org.contikios.cooja.radiomediums.UDGM
      <transmitting_range>{a.range}</transmitting_range>
      <interference_range>{a.interference}</interference_range>
      <success_ratio_tx>1.0</success_ratio_tx>
      <success_ratio_rx>{a.rx_ratio}</success_ratio_rx>
    </radiomedium>
    <events>
      <logoutput>40000</logoutput>
    </events>
{root_type}{sensor_type}  </simulation>
{plugins_xml(a.rows, a.cols, a.spacing, script)}</simconf>
"""
    Path(a.out).write_text(csc)
    print(f"{a.out}: raiz + {len(sensors)} sensores "
          f"({a.rows}x{a.cols}, {a.spacing:g} m), alcance {a.range:g} m, "
          f"rx {a.rx_ratio}, semente {a.seed}")


if __name__ == "__main__":
    main()
