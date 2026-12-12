"""
Leitor dos COOJA.testlog escritos pelos scripts do Cooja (sim/scripts/*.js).
E o unico sitio em Python que conhece o formato das linhas; a analise e a
animacao usam-no.
"""
import re
from pathlib import Path

# nomes dos argumentos das linhas EV que sao lidos em Python (a ordem e a
# dos printf de sensor-node.c e root-node.c)
EV_CAMPOS = {
    "PARENT": ("pai",),
    "REACH": ("alcance",),
    "RXA": ("id", "seq", "saltos", "temp", "fumo", "hum"),
}


def chaves(campos):
    """['a=1', 'b=x', '->'] -> {'a': '1', 'b': 'x'}."""
    return dict(c.split("=", 1) for c in campos if "=" in c)


def ler(testlog):
    """Linhas reconhecidas, pela ordem do ficheiro, como (tipo, t, no, campos).
    t em segundos (None nas linhas de resumo), no = ID do no (ou None) e
    campos = dicionario de texto. Tipos:
      eventos dos nos:  o nome da linha EV (PARENT, TXA, RXA, ACK, ...)
      do script:        S_FIRE, S_ARDEU, S_FOG (um registo por no)
      resumos:          FOGO, NO, RECONV, CTRL (t = inicio do intervalo),
                        RESUMO_FOGO, CENARIO, ALARME, ESCOLHA
    RECONV nao tem tempo proprio: leva o da linha anterior (o EV PARENT que a
    causou)."""
    ultimo_t = None
    for linha in Path(testlog).read_text(errors="replace").splitlines():
        c = linha.split()
        if not c:
            continue
        if c[0] == "FOGO":
            m = re.search(r"ignicao=\((-?[\d.]+),(-?[\d.]+)\) velocidade=([\d.]+)m/s", linha)
            d = chaves(c[1:])
            d.update(x=m[1], y=m[2], velocidade=m[3])
            yield "FOGO", None, None, d
        elif c[0] in ("NO", "RECONV"):
            yield c[0], ultimo_t if c[0] == "RECONV" else None, int(c[1]), chaves(c[2:])
        elif c[0] == "CTRL":
            yield "CTRL", float(c[1]), None, chaves(c[2:])
        elif c[0] in ("RESUMO_FOGO", "CENARIO", "ALARME", "ESCOLHA"):
            yield c[0], None, None, chaves(c[1:])
        elif c[0].isdigit() and len(c) >= 3:
            t = ultimo_t = int(c[0]) / 1e6
            if c[1] == "SCRIPT":
                if c[2] == "fire":
                    yield "S_FIRE", t, int(c[4]), {}
                elif c[2] == "ardeu":
                    yield "S_ARDEU", t, int(c[3]), {}
                elif c[2] == "fog":
                    for n in c[4].split(","):
                        yield "S_FOG", t, int(n), {}
            elif c[2] == "EV":
                yield c[3], t, int(c[1]), dict(zip(EV_CAMPOS.get(c[3], ()), c[4:]))
