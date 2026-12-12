"""
Conectividade da rede, partilhada por terreno.py (planear a topologia) e
gen_csc.py (confirmar a simulacao). So usa a biblioteca padrao.
"""
from collections import deque

TAXA_BOA = 0.9           # ligacao com margem, para planear a rede (ETX <= ~1.2)


def saltos(pares, raiz=1):
    """{id: saltos minimos ate a raiz} pelos pares (a, b) de nos ligados nos
    dois sentidos. A raiz nao entra; um no sem caminho tambem nao."""
    viz = {}
    for a, b in pares:
        viz.setdefault(a, []).append(b)
        viz.setdefault(b, []).append(a)
    distancia = {raiz: 0}
    fila = deque([raiz])
    while fila:
        n = fila.popleft()
        for m in viz.get(n, []):
            if m not in distancia:
                distancia[m] = distancia[n] + 1
                fila.append(m)
    del distancia[raiz]
    return distancia
