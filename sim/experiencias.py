#!/usr/bin/env python3
"""
Corre todas as experiencias do rpl-fire no Cooja sem interface grafica, com
varias sementes, e guarda os logs em results/raw/<experiencia>/s<semente>/.

Cada corrida: gera o .csc com o gen_csc.py, corre o Cooja no contentor
contiker/contiki-ng e guarda o COOJA.testlog (as linhas EV, NO, CTRL, ...
que os scripts escrevem). As corridas sao sequenciais: o Cooja compila na
pasta build/ do projeto (com make clean), por isso nao podem correr duas ao
mesmo tempo. Uma corrida que ja tenha COOJA.testlog e saltada, por isso o
script pode ser interrompido e retomado.

O Cooja com interface grafica tem de estar fechado (partilha a cache do
Gradle com o Cooja sem interface).

Uso (a partir de examples/rpl-fire):
    python3 sim/experiencias.py                 # todas, sementes 1..5
    python3 sim/experiencias.py --so fogo-ns    # so as que comecam por "fogo-ns"
    python3 sim/experiencias.py --sementes 1 2  # so estas sementes
    python3 sim/experiencias.py --listar        # mostra as experiencias
    python3 sim/experiencias.py --gerar         # volta a gerar os sim/*.csc
    python3 sim/experiencias.py --verificar     # algum sim/*.csc esta desatualizado?
"""
import argparse
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import contentor
from contentor import PROJETO

RAW = PROJETO / "results" / "raw"

# Floresta em serra usada nas experiencias da frente de fogo
SERRA = ["--layout", "serra", "--layout-seed", "1", "--rows", "4", "--cols", "5",
         "--spacing", "45", "--range", "60"]


def fogo(fogo=1, repair=0, velocidade=0.5, arde=60, inicio=180, nevoeiro="", nevoeiro_s=0):
    return ["--script", "sim/scripts/fogo.js",
            "--param", f"FOGO={fogo}", "--param", f"REPAIR_S={repair}",
            "--param", f"VELOCIDADE={velocidade}", "--param", f"ARDE_S={arde}",
            "--param", f"INICIO_S={inicio}",
            "--param", f"NEVOEIRO={nevoeiro}", "--param", f"NEVOEIRO_S={nevoeiro_s}"]


REPARACAO_S = 300          # instante da reparacao global (experiencia repair-*)


def reparacao(cenario):
    return ["--layout", "ficheiro", "--positions", "sim/topologias/losango.txt",
            "--script", "sim/scripts/reparacao.js", "--param", f"CENARIO={cenario}"]


ESCOLHA = ["--layout", "ficheiro", "--positions", "sim/topologias/escolha.txt",
           "--rx-ratio", "0.5", "--script", "sim/scripts/escolha_pai.js"]

# nome -> (descricao, argumentos do gen_csc.py)
EXPERIENCIAS = {
    # Frente de fogo na serra, ligacoes com perdas (rx 0.8)
    "ref-ns-mrhof":     ("referencia sem fogo, non-storing, MRHOF",
                         SERRA + ["--rx-ratio", "0.8"] + fogo(fogo=0)),
    "fogo-ns-mrhof":    ("frente de fogo, non-storing (Lite), MRHOF",
                         SERRA + ["--rx-ratio", "0.8"] + fogo()),
    "fogo-ns-of0":      ("frente de fogo, non-storing (Lite), OF0 (passo pelo ETX)",
                         SERRA + ["--rx-ratio", "0.8", "--make-args", "OF=of0"] + fogo()),
    "fogo-st-mrhof":    ("frente de fogo, storing (Classic), MRHOF",
                         SERRA + ["--rx-ratio", "0.8", "--make-args", "MOP=storing"] + fogo()),
    "fogo-st-of0fixo":  ("frente de fogo, storing (Classic), OF0 de passo fixo (so saltos)",
                         SERRA + ["--rx-ratio", "0.8", "--make-args", "MOP=storing OF=of0fixo"] + fogo()),
    "fogo-ns-sair60":   ("frente de fogo, non-storing, sai da DAG 60 s depois de perder o pai",
                         SERRA + ["--rx-ratio", "0.8", "--make-args", "SAIR=60"] + fogo()),
    # F: reparacao global sem fogo
    "repair-ns-mrhof":  (f"reparacao global aos {REPARACAO_S} s, sem fogo, non-storing",
                         SERRA + ["--rx-ratio", "0.8"] + fogo(fogo=0, repair=REPARACAO_S)),
    # Cenarios de reparacao na topologia em losango
    "cenA":             ("A: o pai morre", reparacao("A")),
    "cenB":             ("B: a ligacao ao pai parte-se", reparacao("B")),
    "cenD":             ("D: isolado e volta (saida da DAG por omissao, 5 min)", reparacao("D")),
    "cenD-sair60":      ("D com saida da DAG aos 60 s",
                         reparacao("D") + ["--make-args", "SAIR=60"]),
    "cenE-ns":          ("E: ACK depois de mudar de pai, non-storing", reparacao("E")),
    "cenE-st":          ("E: ACK depois de mudar de pai, storing",
                         reparacao("E") + ["--make-args", "MOP=storing"]),
    # C: escolha do pai com perdas
    "cenC-ns-mrhof":    ("C: escolha do pai, Lite MRHOF", ESCOLHA),
    "cenC-ns-of0":      ("C: escolha do pai, Lite OF0", ESCOLHA + ["--make-args", "OF=of0"]),
    "cenC-st-mrhof":    ("C: escolha do pai, Classic MRHOF",
                         ESCOLHA + ["--make-args", "MOP=storing"]),
    "cenC-st-of0fixo":  ("C: escolha do pai, Classic OF0 de passo fixo",
                         ESCOLHA + ["--make-args", "MOP=storing OF=of0fixo"]),
}


# grelha 4x5 das validacoes
GRELHA = ["--rows", "4", "--cols", "5"]


def covilha(variante):
    topologia = f"sim/topologias/{variante}"
    return (["--layout", "ficheiro", "--positions", f"{topologia}.txt",
             "--links", f"{topologia}-ligacoes.txt"]
            + fogo(velocidade=0.3, nevoeiro="9,12", nevoeiro_s=150))


def cenario_c(variante, make_args=""):
    return (f"rpl-fire cenario C ({variante})",
            ESCOLHA + (["--make-args", make_args] if make_args else []))


# Simulacoes guardadas em sim/*.csc, para abrir no Cooja:
# ficheiro -> (titulo, argumentos do gen_csc.py). "--gerar" volta a cria-las.
# (val3, val4a e val4b foram escritas a mao e nao estao aqui.)
SIMULACOES = {
    "demo":            ("rpl-fire DEMO: frente de fogo na serra",
                        SERRA + fogo(nevoeiro="7,11", nevoeiro_s=150)),
    "fogo-serra":      ("rpl-fire frente de fogo (serra)", SERRA + fogo()),
    "demo-covilha":             ("rpl-fire covilha", covilha("covilha")),
    "demo-covilha-redundante":  ("rpl-fire covilha-redundante", covilha("covilha-redundante")),
    "cenario-A":       ("rpl-fire cenario A", reparacao("A")),
    "cenario-B":       ("rpl-fire cenario B", reparacao("B")),
    "cenario-D":       ("rpl-fire cenario D", reparacao("D")),
    "cenario-E":       ("rpl-fire cenario E", reparacao("E")),
    "cenario-E-storing": ("rpl-fire cenario E (storing)",
                          reparacao("E") + ["--make-args", "MOP=storing"]),
    "cenario-C-lite-mrhof":      cenario_c("lite-mrhof"),
    "cenario-C-lite-of0":        cenario_c("lite-of0", "OF=of0"),
    "cenario-C-storing-mrhof":   cenario_c("storing-mrhof", "MOP=storing"),
    "cenario-C-storing-of0fixo": cenario_c("storing-of0fixo", "MOP=storing OF=of0fixo"),
    "val4c":     ("rpl-fire validacao passo 4c (alarme e ACK)",
                  GRELHA + ["--script", "sim/scripts/val4c.js"]),
    "val5a":     ("rpl-fire validacao passo 5a (20 sensores)",
                  GRELHA + ["--script", "sim/scripts/val5a.js"]),
    "valfusao":  ("rpl-fire fusao de sensores (fogo vs nevoeiro)",
                  GRELHA + ["--script", "sim/scripts/valfusao.js"]),
}


def gerar_csc(args, titulo, saida, semente=1):
    subprocess.run([sys.executable, "sim/gen_csc.py", *args, "--seed", str(semente),
                    "--title", titulo, "--out", str(saida)],
                   cwd=PROJETO, check=True, stdout=subprocess.DEVNULL)


def verificar():
    """Os sim/*.csc levam uma copia dos scripts: confirma que sao os de agora."""
    with tempfile.TemporaryDirectory() as temp:
        velhas = []
        for nome, (titulo, args) in SIMULACOES.items():
            novo = Path(temp) / f"{nome}.csc"
            gerar_csc(args, titulo, novo)
            atual = PROJETO / "sim" / f"{nome}.csc"
            if not atual.exists() or atual.read_bytes() != novo.read_bytes():
                velhas.append(nome)
    if velhas:
        sys.exit(f"desatualizadas (correr --gerar): {', '.join(velhas)}")
    print(f"as {len(SIMULACOES)} simulacoes em sim/ estao em dia")


def correr(nome, args, semente):
    pasta = RAW / nome / f"s{semente}"
    if (pasta / "COOJA.testlog").exists():
        print(f"  {nome} s{semente}: ja feito")
        return True
    pasta.mkdir(parents=True, exist_ok=True)
    os.chmod(pasta, 0o777)
    csc = pasta / "sim.csc"
    gerar_csc(args, f"{nome} s{semente}", csc, semente)
    logs_em = contentor.dentro(pasta)
    inicio = time.time()
    with open(pasta / "cooja.out", "w") as out:
        contentor.correr("contiker/contiki-ng",
                         f"cd {contentor.dentro(PROJETO)} && "
                         f"cooja --args='--no-gui --contiki=/home/user/contiki-ng "
                         f"--logdir={logs_em} {logs_em}/sim.csc'",
                         stdout=out, stderr=subprocess.STDOUT)
    texto = (pasta / "cooja.out").read_text(errors="replace")
    ok = "TEST OK" in texto
    print(f"  {nome} s{semente}: {'OK' if ok else 'FALHOU'} ({time.time() - inicio:.0f} s)")
    if not ok:
        # sem COOJA.testlog valido, para a corrida ser repetida da proxima vez
        log = pasta / "COOJA.testlog"
        if log.exists():
            log.rename(pasta / "COOJA.testlog.falhou")
    return ok


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sementes", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    p.add_argument("--so", default="", help="so as experiencias cujo nome comeca por isto")
    p.add_argument("--listar", action="store_true")
    p.add_argument("--gerar", action="store_true",
                   help="volta a gerar os sim/*.csc da tabela SIMULACOES (nao corre nada)")
    p.add_argument("--verificar", action="store_true",
                   help="confirma que os sim/*.csc estao em dia (nao altera nada)")
    a = p.parse_args()

    if a.verificar:
        verificar()
        return
    if a.gerar:
        for nome, (titulo, args) in SIMULACOES.items():
            gerar_csc(args, titulo, PROJETO / "sim" / f"{nome}.csc")
        print(f"{len(SIMULACOES)} simulacoes geradas em sim/")
        return

    escolhidas = {n: e for n, e in EXPERIENCIAS.items() if n.startswith(a.so)}
    if a.listar or not escolhidas:
        for n, (desc, _) in EXPERIENCIAS.items():
            print(f"{n:18} {desc}")
        return
    total = len(escolhidas) * len(a.sementes)
    print(f"{len(escolhidas)} experiencias x {len(a.sementes)} sementes = {total} corridas")
    falhas = 0
    for nome, (desc, args) in escolhidas.items():
        print(f"{nome}: {desc}")
        for s in a.sementes:
            if not correr(nome, args, s):
                falhas += 1
    print(f"fim: {total - falhas}/{total} corridas OK")


if __name__ == "__main__":
    main()
