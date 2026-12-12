#!/usr/bin/env python3
"""
Ecras do Wireshark para o video: corre a simulacao da demonstracao no Cooja
(ecra virtual, dentro do Docker), guarda os pacotes radio num .pcap e abre-o no
Wireshark com um filtro por cada fase do video. Os filtros saem do log da
corrida (nos e instantes), por isso cada ecra e do momento que o video mostra.

Alem dos ecras, traduz os mesmos pacotes para o video: quem enviou a quem,
por que nos passou e o que la vai dentro.

Saidas em animacao/saida/wireshark/: radio.pcap, um PNG por fase e
explicacao.json.

Uso (a partir de examples/rpl-fire, com a imagem do gravar_cooja.py):
    python3 animacao/gravar_wireshark.py results/raw/demo-covilha-redundante/r2
    python3 animacao/gravar_wireshark.py ... --so-ecras    # sem voltar a capturar
"""
import argparse
import json
import shlex
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analise"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sim"))
import contentor                                                   # noqa: E402
import logs                                                        # noqa: E402
from contentor import PROJETO                                      # noqa: E402

SIMULACAO = "demo-covilha-redundante"
SAIDA = PROJETO / "animacao" / "saida" / "wireshark"
DENTRO = contentor.dentro(SAIDA)
ECRA = (1600, 420)          # janela larga e baixa: a faixa de baixo do video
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


def momentos(corrida):
    """Nos e instantes da demonstracao, lidos do log da corrida."""
    ev = list(logs.ler(Path(corrida) / "COOJA.testlog"))
    inicio = next(float(d["inicio_s"]) for k, _, _, d in ev if k == "FOGO")
    nevoa = next(n for k, _, n, _ in ev if k == "S_FOG")
    t_rxa, no = next((t, int(d["id"])) for k, t, _, d in ev
                     if k == "RXA" and int(d["saltos"]) > 2)
    reconv, filho, pai = next((t, n, int(d["novo"])) for k, t, n, d in ev if k == "RECONV")
    return inicio, nevoa, t_rxa, no, reconv, filho, pai


def ecras(corrida):
    """{fase: (filtro do Wireshark, teclas no painel dos detalhes)}."""
    inicio, nevoa, t_rxa, no, reconv, filho, _ = momentos(corrida)
    # os tempos do pcap contam desde o 1.o pacote (uns segundos depois do 0 s
    # da simulacao), por isso os filtros dao folga
    dados = "udp.dstport == 5678 && data.data contains "
    abre = "End shift+Right"
    return {
        "dio":     ("icmpv6.type == 155 && icmpv6.code == 1", abre),
        "nevoa":   (f'{dados}"D {nevoa} " && frame.time_relative > {inicio - 30}', abre),
        "alarme":  (f'{dados}"A {no} "', abre),
        "ack":     (f"udp.srcport == 5678 && ipv6.routing.type == 3 && "
                    f"frame.time_relative > {t_rxa - 6:.0f}", "End Up Up shift+Right End"),
        "reparar": (f"icmpv6.type == 155 && icmpv6.code == 2 && ipv6.src == {endereco(filho)} && "
                    f"frame.time_relative > {reconv - 20:.0f}", "End shift+Right End"),
        "isolado": (f"icmpv6.type == 155 && icmpv6.code == 0 && "
                    f"frame.time_relative > {inicio + 600}", abre),
    }


def endereco(n):
    """Endereco IPv6 global do no n no Cooja (ex.: 26 -> fd00::21a:1a:1a:1a)."""
    return f"fd00::2{n:02x}:{n:x}:{n:x}:{n:x}"


def numero(end):
    """Numero do no a partir de um endereco MAC ou IPv6: o ultimo grupo."""
    return int(end.split(":")[-1], 16)


CAMPOS = ["frame.number", "frame.time_relative", "wpan.src64", "wpan.dst64", "ipv6.src",
          "ipv6.dst", "icmpv6.code", "udp.dstport", "data.data", "icmpv6.rpl.dio.rank",
          "icmpv6.rpl.opt.transit.parent", "ipv6.routing.rpl.full_address"]


def ler_pacotes():
    """Todos os pacotes do radio.pcap, como dicionarios campo -> texto."""
    comando = (f"tshark -r {DENTRO}/radio.pcap -o 6lowpan.context0:fd00::/64 -T fields "
               "-E 'separator=;' " + " ".join("-e " + c for c in CAMPOS))
    saida = no_contentor(comando, capture_output=True, text=True).stdout
    pacotes = [dict(zip(CAMPOS, linha.split(";"))) for linha in saida.splitlines()]
    for p in pacotes:
        p["t"] = float(p["frame.time_relative"])
        # data.data pode trazer antes os bytes do cabecalho de encaminhamento
        p["texto"] = (bytes.fromhex(p["data.data"].split(",")[-1]).decode("ascii", "replace")
                      if p["udp.dstport"] else "")
    return pacotes


def viagem(pacotes, primeiro, mesma):
    """Saltos de uma mensagem, a partir do seu primeiro pacote: [[de, para,
    envios]] e o tempo que levou. `mesma` diz se um pacote e a mesma mensagem."""
    saltos, fim = [], primeiro["t"]
    for p in pacotes:
        if not (0 <= p["t"] - primeiro["t"] < 2 and p["wpan.dst64"] and mesma(p)):
            continue
        de, para = numero(p["wpan.src64"]), numero(p["wpan.dst64"])
        if saltos and saltos[-1][:2] == [de, para]:
            saltos[-1][2] += 1              # o mesmo salto repetido
        elif not saltos or saltos[-1][1] == de:
            saltos.append([de, para, 1])
        else:
            continue
        fim = p["t"]
    return saltos, fim - primeiro["t"]


def nome(n):
    return "raiz" if n == 1 else str(n)


def virgula(x, casas):
    return f"{x:.{casas}f}".replace(".", ",")


def caminho(saltos, segundos):
    """Os campos do desenho do caminho: nos, notas sobre cada salto e resumo."""
    nos = [nome(saltos[0][0])] + [nome(s[1]) for s in saltos]
    notas = ["" if n == 1 else f"enviado {n} vezes" for _, _, n in saltos]
    return {"nos": nos, "notas": notas,
            "rodape": f"{len(saltos)} saltos em {virgula(segundos, 2)} s: "
                      "cada sensor entrega ao seguinte."}


def medicao(texto):
    """Caixas de uma leitura ou alarme: "<tipo> <id> <seq> <temp> <fumo> <hum>"."""
    tipo, n, seq, temp, fumo, hum = texto.split()
    return [[tipo, "é um alarme" if tipo == "A" else "é uma leitura"], [n, f"do sensor {n}"],
            [seq, "n.º de ordem"], [temp, f"{virgula(int(temp) / 10, 1)} °C"],
            [fumo, f"{fumo} % de fumo"], [hum, f"{hum} % de humidade"]]


def explicar(corrida):
    """{fase: o que o video desenha}, com tudo lido dos pacotes."""
    inicio, nevoa, t_rxa, no, reconv, filho, pai = momentos(corrida)
    pacotes = ler_pacotes()

    def primeiro(condicao):
        return next(p for p in pacotes if condicao(p))

    def mensagem(comeco, depois=0.0):
        p = primeiro(lambda p: p["texto"].startswith(comeco) and p["t"] > depois)
        return p, viagem(pacotes, p, lambda q: q["texto"] == p["texto"])

    fases = {}
    p, v = mensagem(f"D {nevoa} ", inicio - 30)
    fases["nevoa"] = dict(titulo=f"Uma leitura normal do sensor {nevoa}: há fumo, mas está "
                                 "frio e húmido, não é fogo",
                          campos=medicao(p["texto"]), pacote=p, **caminho(*v))
    p, v = mensagem(f"A {no} ")
    fases["alarme"] = dict(titulo=f"Um ALARME sobe do sensor {no} até à raiz",
                           campos=medicao(p["texto"]), pacote=p, **caminho(*v))

    # ACK: o 1.o pacote traz o caminho escrito pela raiz (source routing)
    p = primeiro(lambda p: p["texto"].startswith("K ") and p["t"] > t_rxa - 6
                 and p["ipv6.routing.rpl.full_address"])
    v = viagem(pacotes, p, lambda q: q["texto"] == p["texto"] and numero(q["ipv6.src"]) == 1)
    escrito = [str(numero(e)) for e in p["ipv6.routing.rpl.full_address"].split(",")]
    fases["ack"] = dict(titulo=f"A raiz responde ao sensor {no}: “recebi o teu alarme” (ACK)",
                        campos=[["K", "é a confirmação"], [p["texto"].split()[1], "do alarme n.º"],
                                [" → ".join(escrito), "caminho escrito no pacote"]],
                        pacote=p, **caminho(*v))

    # DAO do no que mudou de pai
    p = primeiro(lambda p: p["icmpv6.code"] == "2" and p["ipv6.src"] == endereco(filho)
                 and p["t"] > reconv - 20)
    assert numero(p["icmpv6.rpl.opt.transit.parent"]) == pai, "o DAO nao bate com o log"
    v = viagem(pacotes, p, lambda q: q["icmpv6.code"] == "2" and q["ipv6.src"] == p["ipv6.src"])
    fases["reparar"] = dict(titulo=f"O pai do sensor {filho} ardeu: escolheu o {pai} e avisa "
                                   "a raiz (DAO)",
                            campos=[["DAO", "é um aviso de rota"], [str(filho), "“eu, o sensor”"],
                                    [str(pai), "“o meu pai agora é”"]],
                            pacote=p, **caminho(*v))

    # DIO: a distancia a raiz (rank) que os nos do caminho do ACK anunciam
    cadeia = [1] + [s[1] for s in viagem(
        pacotes, fases["ack"]["pacote"],
        lambda q: q["texto"] == fases["ack"]["pacote"]["texto"] and numero(q["ipv6.src"]) == 1)[0]]
    # o ultimo anuncio de cada um antes do fogo, com a arvore ja assente
    ranks = [[int(p["icmpv6.rpl.dio.rank"]) for p in pacotes
              if p["icmpv6.code"] == "1" and p["t"] < inicio - 3 and numero(p["ipv6.src"]) == n
              and p["icmpv6.rpl.dio.rank"] != "65535"][-1] for n in cadeia]
    assert ranks == sorted(set(ranks)), f"ranks fora de ordem no caminho: {ranks}"
    fases["dio"] = dict(titulo="A raiz diz “estou aqui” e o anúncio espalha-se de sensor "
                               "em sensor (DIO)",
                        nos=[nome(n) for n in cadeia], notas=[""] * (len(cadeia) - 1),
                        debaixo=[f"rank {r}" for r in ranks],
                        rodape="Rank = distância à raiz. Cada sensor escolhe para pai um "
                               "vizinho com rank menor.",
                        campos=[["DIO", "é um anúncio"], [str(ranks[0]), "rank da raiz"],
                                ["MRHOF", "regra de escolha"]],
                        pacote=primeiro(lambda p: p["icmpv6.code"] == "1"))

    # DIS do no que ficou sem pai, e as respostas que teve
    p = primeiro(lambda p: p["icmpv6.code"] == "0" and p["t"] > inicio + 600)
    isolado = numero(p["ipv6.src"])
    pedidos = [q for q in pacotes if q["icmpv6.code"] == "0" and q["ipv6.src"] == p["ipv6.src"]
               and q["t"] >= p["t"]]
    respostas = sum(q["icmpv6.code"] == "1" and q["ipv6.dst"] == p["ipv6.src"]
                    and q["t"] >= p["t"] for q in pacotes)
    assert respostas == 0, f"o no {isolado} teve {respostas} respostas: rever o texto"
    fases["isolado"] = dict(titulo=f"O sensor {isolado} ficou sem caminho e pede um pai (DIS)",
                            nos=[str(isolado), "?"], notas=["ninguém responde"],
                            rodape=f"Enviou {len(pedidos)} pedidos e não teve "
                                   "nenhuma resposta.",
                            campos=[["DIS", "“há algum vizinho?”"],
                                    [str(len(pedidos)), "pedidos"], ["0", "respostas"]],
                            pacote=p)

    def quantos(condicao):
        return f"{sum(map(condicao, pacotes)):,}".replace(",", " ")

    fases["resumo"] = dict(
        titulo=f"Tudo o que passou no rádio: {quantos(lambda p: True)} pacotes",
        nos=[], notas=[],
        rodape="Cada salto e cada repetição conta como um pacote.",
        campos=[[quantos(lambda p: p["icmpv6.code"] == "1"), "DIO: anúncios"],
                [quantos(lambda p: p["icmpv6.code"] in ("2", "3")), "DAO: rotas"],
                [quantos(lambda p: p["icmpv6.code"] == "0"), "DIS: pedidos"],
                [quantos(lambda p: p["texto"].startswith("D ")), "leituras"],
                [quantos(lambda p: p["texto"].startswith("A ")), "alarmes"],
                [quantos(lambda p: p["texto"].startswith("K ")), "ACK"]])
    for f in fases.values():
        if "pacote" in f:
            f["pacote"] = int(f["pacote"]["frame.number"])
    return fases


def csc_com_captura():
    """Copia da simulacao com o registo de radio a gravar o pcap."""
    arvore = ET.parse(PROJETO / "sim" / f"{SIMULACAO}.csc")
    raiz = arvore.getroot()
    script = next(p.find("plugin_config/script").text for p in raiz.findall("plugin")
                  if p.find("plugin_config/script") is not None)
    assert script.count("log.testOK();") == 1
    script = script.replace("log.testOK();",
                            f'new java.io.PrintWriter("{DENTRO}/FIM").close(); log.testOK();')
    for p in raiz.findall("plugin"):
        raiz.remove(p)
    for nome, config in (("ScriptRunner", [("script", script, {}), ("active", "true", {})]),
                         ("RadioLogger", [("split", "150", {}),
                                          ("analyzers", None, {"name": "6lowpan-pcap"}),
                                          ("pcap_file", f"{DENTRO}/radio.pcap", {})])):
        p = ET.SubElement(raiz, "plugin")
        p.text = "org.contikios.cooja.plugins." + nome
        c = ET.SubElement(p, "plugin_config")
        for etiqueta, texto, atributos in config:
            ET.SubElement(c, etiqueta, atributos).text = texto
        ET.SubElement(p, "bounds", x="0", y="0", height="300", width="600", z="0")
    arvore.write(SAIDA / "captura.csc", encoding="UTF-8", xml_declaration=True)


def no_contentor(comando, **opcoes):
    return contentor.correr("rpl-video", comando, check=True, **opcoes)


def capturar():
    (SAIDA / "FIM").unlink(missing_ok=True)
    csc_com_captura()
    largura, altura = ECRA
    no_contentor("\n".join([
        "set -e", "cd /home/user/contiki-ng/examples/rpl-fire",
        f"cp {DENTRO}/captura.csc sim/_captura.csc",
        f"Xvfb :99 -screen 0 {largura}x{altura}x24 >/dev/null 2>&1 &",
        "export DISPLAY=:99", "sleep 1",
        "cooja --args='--contiki=/home/user/contiki-ng --logdir=" + DENTRO
        + " --autostart /home/user/contiki-ng/examples/rpl-fire/sim/_captura.csc'"
        + f" > {DENTRO}/cooja.out 2>&1 &",
        f"for i in $(seq 1500); do test -f {DENTRO}/FIM && break; sleep 1; done",
        f"test -f {DENTRO}/FIM", "sleep 3", "pkill java || true", "rm -f sim/_captura.csc",
    ]))


def fotografar(corrida):
    largura, altura = ECRA
    linhas = ["set -e", f"Xvfb :99 -screen 0 {largura}x{altura}x24 >/dev/null 2>&1 &",
              "export DISPLAY=:99", "sleep 1"]
    for nome, (filtro, teclas) in ecras(corrida).items():
        f = shlex.quote(filtro)
        linhas += [
            f"n=$(tshark -r {DENTRO}/radio.pcap -o 6lowpan.context0:fd00::/64 -Y {f} "
            "-T fields -e frame.number | head -1)",
            f'test -n "$n" || {{ echo "sem pacotes para {nome}"; exit 1; }}',
            f"wireshark -r {DENTRO}/radio.pcap -Y {f} -g $n -o data.show_as_text:TRUE "
            "-o 6lowpan.context0:fd00::/64 -o gui.layout_type:5 "
            "-o gui.layout_content_3:NONE >/dev/null 2>&1 &",
            "w=$!", "sleep 9",
            "for j in $(xdotool search --onlyvisible --class wireshark); do "
            f"xdotool windowmove $j 0 0 windowsize $j {largura} {altura} || true; done",
            "sleep 2",
            # clicar no painel dos detalhes (a direita) e abrir o que interessa
            f"xdotool mousemove {largura - 40} {altura - 80} click 1", "sleep 1",
            f"xdotool key --delay 300 {teclas}", "sleep 2",
            f"ffmpeg -loglevel error -y -f x11grab -draw_mouse 0 -video_size {largura}x{altura} "
            f"-i :99 -frames:v 1 {DENTRO}/{nome}.png",
            "kill $w; wait $w || true",
        ]
    no_contentor("\n".join(linhas))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("corrida", help="pasta com o COOJA.testlog da demonstracao")
    p.add_argument("--so-ecras", action="store_true", help="usa o radio.pcap que ja existe")
    a = p.parse_args()
    SAIDA.mkdir(parents=True, exist_ok=True)
    if not a.so_ecras:
        capturar()
    fotografar(a.corrida)
    (SAIDA / "explicacao.json").write_text(
        json.dumps(explicar(a.corrida), ensure_ascii=False, indent=1))
    print(f"ecras em {SAIDA}")


if __name__ == "__main__":
    main()
