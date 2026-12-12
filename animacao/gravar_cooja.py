#!/usr/bin/env python3
"""
Grava a janela da rede do Cooja durante uma simulacao, num ecra virtual dentro
do Docker (nao mexe no ecra do computador).

A partir de sim/<nome>.csc cria uma copia so com a janela Network e um script
que, alem de fazer o mesmo, anota em relogio.txt a hora real de cada instante
simulado. Com isso o animar.py sabe que fotograma mostrar em cada momento.

Saidas em animacao/saida/gravacao/: cooja.mkv (tempos = hora real) e
relogio.txt ("tempo_simulado_us hora_real_ms").

Uso (a partir de examples/rpl-fire):
    docker build -t rpl-video animacao
    python3 animacao/gravar_cooja.py demo-covilha-redundante
"""
import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sim"))
import contentor                                                   # noqa: E402
from contentor import PROJETO                                      # noqa: E402

SAIDA = PROJETO / "animacao" / "saida" / "gravacao"
DENTRO = contentor.dentro(SAIDA)
LARGURA, ALTURA = 960, 718           # tamanho da janela da rede do Cooja
ECRA = "1280x900"
# parte do ecra gravado que o video mostra (largura:altura:x:y): so o desenho
# da rede, sem menus. Depende de LARGURA, ALTURA e ECRA.
RECORTE = "948:664:6:98"
# a AttributeVisualizerSkin e a que pinta os nos com as cores do sensor
PELES = ["IDVisualizerSkin", "DGRMVisualizerSkin", "TrafficVisualizerSkin",
         "AttributeVisualizerSkin"]
# no 1.o evento espera que o ffmpeg esteja a gravar (ficheiro PRONTO), antes de
# a simulacao andar; depois uma linha do relogio por cada segundo simulado
RELOGIO = """var relogio = new java.io.PrintWriter("%s/relogio.txt");
var espera = true, anotado = -1;
function anota() {
  if(espera) {
    var pronto = new java.io.File("%s/PRONTO");
    while(!pronto.exists()) { java.lang.Thread.sleep(200); }
    espera = false;
  }
  if(time - anotado >= 1000000) {
    anotado = time;
    relogio.println(time + " " + java.lang.System.currentTimeMillis());
    relogio.flush();
  }
}
""" % (DENTRO, DENTRO)


def csc_de_gravacao(origem, destino, velocidade):
    arvore = ET.parse(origem)
    raiz = arvore.getroot()
    sim = raiz.find("simulation")
    limite = ET.Element("speedlimit")
    limite.text = str(float(velocidade))
    sim.insert(1, limite)

    xs = [float(p.get("x")) for p in sim.iter("pos")]
    ys = [float(p.get("y")) for p in sim.iter("pos")]
    escala = min((LARGURA - 90) / (max(xs) - min(xs)), (ALTURA - 130) / (max(ys) - min(ys)))
    tx = (LARGURA - (max(xs) - min(xs)) * escala) / 2 - min(xs) * escala
    ty = 35 - min(ys) * escala

    script = next(p.find("plugin_config/script").text for p in raiz.findall("plugin")
                  if p.find("plugin_config/script") is not None)
    ciclo = "while(true) {\n  YIELD();\n"
    assert script.count(ciclo) == 1
    script = RELOGIO + script.replace(ciclo, ciclo + "  anota();\n")
    assert script.count("log.testOK();") == 1
    script = script.replace("log.testOK();", 'relogio.println("FIM"); relogio.close(); log.testOK();')

    for p in raiz.findall("plugin"):
        raiz.remove(p)

    def plugin(nome, config, largura, altura, x, y, minimizado=False):
        p = ET.SubElement(raiz, "plugin")
        p.text = "org.contikios.cooja.plugins." + nome
        c = ET.SubElement(p, "plugin_config")
        for etiqueta, texto in config:
            ET.SubElement(c, etiqueta).text = texto
        b = ET.SubElement(p, "bounds", x=str(x), y=str(y), height=str(altura),
                          width=str(largura), z="0")
        if minimizado:
            b.set("minimized", "true")

    plugin("ScriptRunner", [("script", script), ("active", "true")], 400, 200, 0, 700, True)
    plugin("Visualizer",
           [("moterelations", "true")]
           + [("skin", "org.contikios.cooja.plugins.skins." + s) for s in PELES]
           + [("viewport", f"{escala:.4f} 0.0 0.0 {escala:.4f} {tx:.1f} {ty:.1f}")],
           LARGURA, ALTURA, 0, 0)
    arvore.write(destino, encoding="UTF-8", xml_declaration=True)


NO_CONTENTOR = """
set -e
cd /home/user/contiki-ng/examples/rpl-fire
cp {saida}/gravacao.csc sim/_gravacao.csc
Xvfb :99 -screen 0 {ecra}x24 >/dev/null 2>&1 &
export DISPLAY=:99
sleep 1
cooja --args='--contiki=/home/user/contiki-ng --logdir={saida} --autostart /home/user/contiki-ng/examples/rpl-fire/sim/_gravacao.csc' > {saida}/cooja.out 2>&1 &
# a simulacao comeca depois de compilar; o 1.o evento espera pelo ffmpeg
for i in $(seq 600); do
  janela=$(xdotool search --onlyvisible --name "Cooja" 2>/dev/null | tail -1)
  test -n "$janela" && break
  sleep 0.5
done
sleep 2      # a janela ainda se posiciona sozinha depois de aparecer
for j in $(xdotool search --onlyvisible --name "Cooja"); do
  xdotool windowmove $j 0 0 windowsize $j {ecra_x} {ecra_y} || true
done
ffmpeg -loglevel error -progress {saida}/progresso.txt -y -f x11grab -framerate 10 -draw_mouse 0 -use_wallclock_as_timestamps 1 \
  -video_size {ecra} -i :99 -copyts -c:v libx264 -preset veryfast -crf 16 -pix_fmt yuv420p \
  {saida}/cooja.mkv &
filme=$!
for i in $(seq 300); do
  grep -q "^frame=[1-9]" {saida}/progresso.txt 2>/dev/null && break
  sleep 0.2
done
grep -q "^frame=[1-9]" {saida}/progresso.txt
touch {saida}/PRONTO
for i in $(seq {limite}); do
  grep -q FIM {saida}/relogio.txt 2>/dev/null && break
  sleep 1
done
sleep {cauda}
kill -INT $filme
wait $filme || true
rm -f sim/_gravacao.csc
"""


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("nome", help="simulacao sim/<nome>.csc com o script fogo.js")
    p.add_argument("--velocidade", type=float, default=20.0, help="limite de velocidade do Cooja")
    p.add_argument("--max-segundos", type=int, default=900, help="para de gravar ao fim disto")
    a = p.parse_args()

    SAIDA.mkdir(parents=True, exist_ok=True)
    for antigo in ("relogio.txt", "progresso.txt", "PRONTO"):
        (SAIDA / antigo).unlink(missing_ok=True)
    csc_de_gravacao(PROJETO / "sim" / f"{a.nome}.csc", SAIDA / "gravacao.csc", a.velocidade)
    x, y = ECRA.split("x")
    comando = NO_CONTENTOR.format(saida=DENTRO, ecra=ECRA, ecra_x=x, ecra_y=y,
                                  limite=a.max_segundos, cauda=3)
    contentor.correr("rpl-video", comando, check=True)
    print(f"gravacao em {SAIDA}")


if __name__ == "__main__":
    main()
