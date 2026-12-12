#!/usr/bin/env python3
"""
Analise das experiencias do rpl-fire (passo 8).

Le os logs do Cooja em results/raw/<experiencia>/s<semente>/COOJA.testlog,
junta as sementes de cada experiencia e gera:
  results/figuras/*.png e *.pdf   graficos para o poster
  results/resumo/*.csv            tabelas com os numeros (media e desvio)

Linhas dos logs usadas (escritas pelos scripts do Cooja em sim/scripts/):
  NO <id> chave=valor ...       um sensor no fim da frente de fogo (fogo.js)
  RECONV <id> ... dt_s=<s>      um orfao que encontrou pai novo (fogo.js)
  CTRL <t> dio= dao= ...        mensagens de controlo RPL por 10 s (fogo.js)
  <t> SCRIPT ardeu <id>         instante em que um sensor ardeu (fogo.js)
  CENARIO <X> chave=valor ...   resultado de um cenario A-E (reparacao.js)
  ALARME chave=valor ...        alarme de um cenario D/E (reparacao.js)
  ESCOLHA chave=valor ...       cenario C (escolha_pai.js)

Uso (a partir de examples/rpl-fire):
    python3 analise/analisar.py
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import logs

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sim"))
from experiencias import EXPERIENCIAS, REPARACAO_S   # noqa: E402

PROJETO = Path(__file__).resolve().parent.parent
RAW = PROJETO / "results" / "raw"
FIG = PROJETO / "results" / "figuras"
RES = PROJETO / "results" / "resumo"

# Cada configuracao tem sempre a mesma cor em todos os graficos
# (paleta categorica de referencia, por ordem fixa)
CONFIGS = {
    "fogo-ns-mrhof":   ("Non-storing\nMRHOF", "#257de0"),
    "fogo-ns-of0":     ("Non-storing\nOF0 (ETX)", "#f47230"),
    "fogo-st-mrhof":   ("Storing\nMRHOF", "#00b894"),
    "fogo-st-of0fixo": ("Storing\nOF0 fixo", "#f2a600"),
    "fogo-ns-sair60":  ("Non-storing\nMRHOF, sair 60 s", "#ee7fac"),
}
# O sair60 so muda o cenario D: no fogo da resultados identicos ao
# fogo-ns-mrhof (nenhum no fica 60 s sem pai antes de arder), por isso fica
# nas tabelas mas nao nas figuras do fogo
FORA_DAS_FIGURAS = {"fogo-ns-sair60"}
TINTA = "#191919"       # texto
TINTA_2 = "#666666"
GRELHA = "#e6e6e6"

plt.rcParams.update({
    "font.size": 13,
    "axes.titlesize": 15,
    "axes.labelsize": 13,
    "axes.edgecolor": TINTA_2,
    "axes.labelcolor": TINTA,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.color": TINTA_2,
    "ytick.color": TINTA_2,
    "axes.grid": True,
    "axes.grid.axis": "y",
    "grid.color": GRELHA,
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})


# ---------------------------------------------------------------- leitura
def numeros(campos):
    """Converte os valores para float; '-' e 'undefined' passam a None."""
    out = {}
    for k, v in campos.items():
        if v in ("-", "undefined", ""):
            out[k] = None
        else:
            try:
                out[k] = float(v)
            except ValueError:
                out[k] = v
    return out


def corridas(experiencia):
    """(semente, registos do log) de cada corrida concluida."""
    for log in sorted((RAW / experiencia).glob("s*/COOJA.testlog")):
        yield int(log.parent.name[1:]), logs.ler(log)


def ler_fogo(experiencia):
    """Tabelas da frente de fogo: nos, reconvergencias, controlo, ardidos."""
    nos, reconv, ctrl, ardeu = [], [], [], []
    for semente, registos in corridas(experiencia):
        for tipo, t, no, campos in registos:
            if tipo == "NO":
                nos.append(dict(numeros(campos), no=no, semente=semente))
            elif tipo == "RECONV":
                reconv.append(dict(numeros(campos), no=no, semente=semente))
            elif tipo == "CTRL":
                ctrl.append(dict(numeros(campos), t=t, semente=semente))
            elif tipo == "S_ARDEU":
                ardeu.append({"t": t, "no": no, "semente": semente})
    return (pd.DataFrame(nos), pd.DataFrame(reconv),
            pd.DataFrame(ctrl), pd.DataFrame(ardeu))


def ler_chave(experiencia, prefixo):
    """Linhas de resumo 'PREFIXO chave=valor ...' de cada semente."""
    return pd.DataFrame([dict(numeros(campos), semente=semente)
                         for semente, registos in corridas(experiencia)
                         for tipo, _, _, campos in registos if tipo == prefixo])


def existentes():
    return [c for c in CONFIGS if any((RAW / c).glob("s*/COOJA.testlog"))]


def guardar(fig, nome):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{nome}.png")
    fig.savefig(FIG / f"{nome}.pdf")
    plt.close(fig)
    print(f"  figura {nome}")


def rotular_barras(ax, barras, valores, fmt):
    """Valor escrito por cima de cada barra, na tinta do texto."""
    for b, v in zip(barras, valores):
        ax.annotate(fmt.format(v), (b.get_x() + b.get_width() / 2, b.get_height()),
                    xytext=(0, 4), textcoords="offset points",
                    ha="center", va="bottom", color=TINTA, fontsize=12)


# ---------------------------------------------------------------- figuras
def pai_ardeu_antes(experiencia, semente, no, fire_s, detecao_s):
    """O pai que o sensor tinha quando o fogo chegou ja tinha ardido quando
    ele detetou o fogo? (Pode ter ardido ate antes de ser escolhido.)"""
    pai, ardeu = None, {}
    for tipo, t, n, campos in logs.ler(RAW / experiencia / f"s{semente}" / "COOJA.testlog"):
        if tipo == "PARENT" and n == no and t < fire_s and campos["pai"] != "0":
            pai = int(campos["pai"])
        elif tipo == "S_ARDEU":
            ardeu[n] = t
    return pai in ardeu and ardeu[pai] < detecao_s


def fig_entrega(tabelas):
    """Alarmes entregues (e ACK recebidos) antes de o no arder. Como o
    resultado e o mesmo em todas as configuracoes, a figura e um numero de
    destaque e nao um grafico de barras."""
    linhas, falhas = [], {}
    for c, (nos, _, _, _) in tabelas.items():
        por_semente = nos.groupby("semente").agg(entregue=("entregue", "mean"),
                                                 ack=("ack", "mean")) * 100
        linhas.append({"config": c,
                       "entregue_media": por_semente.entregue.mean(),
                       "entregue_desvio": por_semente.entregue.std(),
                       "ack_media": por_semente.ack.mean(),
                       "ack_desvio": por_semente.ack.std(),
                       "sementes": len(por_semente)})
        for sem, g in nos.groupby("semente"):
            falhas[(c, sem)] = (frozenset(g[g.entregue == 0].no), len(g))
    df = pd.DataFrame(linhas)
    conjuntos = {v for v in falhas.values()}
    fig = plt.figure(figsize=(10, 3.2))
    fig.text(0.02, 0.9, "Alarmes entregues à raiz antes de o sensor arder", fontsize=17,
             color=TINTA, va="top")
    if len(conjuntos) == 1:
        (falhados, total), = conjuntos
        ok = total - len(falhados)
        todos_ack = all((nos.ack == nos.entregue).all() for nos, _, _, _ in tabelas.values())
        fig.text(0.02, 0.45, f"{ok} de {total}", fontsize=54, weight="bold", color=TINTA, va="center")
        fig.text(0.40, 0.55, f"({100 * ok / total:.0f} %), igual nas {len(tabelas)} configurações\n"
                 f"e nas {int(df.sementes.max())} sementes"
                 + ("; o ACK voltou em todos estes" if todos_ack else ""),
                 fontsize=14, color=TINTA, va="center")
        nos_f = " e ".join(str(n) for n in sorted(falhados))
        porque = ""
        if all(pai_ardeu_antes(c, r.semente, r.no, r.fire_s, r.detecao_s)
               for c, t in tabelas.items() for r in t[0][t[0].entregue == 0].itertuples()):
            porque = (": o pai ardeu antes de detetarem o fogo,\ne ardem sem voltarem a ter "
                      "um caminho que funcione")
        fig.text(0.02, 0.08, f"Falham os sensores {nos_f}{porque}.", fontsize=12, color=TINTA_2)
    else:
        fig.text(0.02, 0.45, " · ".join(f"{CONFIGS[r.config][0].replace(chr(10), ' ')}: "
                                         f"{r.entregue_media:.0f} %" for r in df.itertuples()),
                 fontsize=14, color=TINTA)
    guardar(fig, "1_entrega")
    return df


def latencias(nos):
    """Latencias em ms dos alarmes que chegaram a raiz e dos ACK recebidos."""
    ok, ack = nos[nos.entregue == 1], nos[nos.ack == 1]
    return {"raiz": (ok.raiz_s - ok.detecao_s) * 1000, "ack": (ack.ack_s - ack.detecao_s) * 1000}


def resumo_latencia(tabelas):
    linhas = []
    for col in ("raiz", "ack"):
        for c, (nos, _, _, _) in tabelas.items():
            s = latencias(nos)[col].dropna()
            if len(s):
                linhas.append({"config": c, "medida": col, "mediana_ms": s.median(),
                               "media_ms": s.mean(), "p90_ms": s.quantile(0.9), "n": len(s)})
    return pd.DataFrame(linhas)


def fig_latencia(tabelas):
    """Latencia detecao -> raiz e detecao -> ACK, todos os alarmes entregues."""
    dados = {c: latencias(t[0]) for c, t in tabelas.items()}
    fig, eixos = plt.subplots(1, 2, figsize=(14, 5), sharey=True)
    for ax, (col, titulo) in zip(eixos, [("raiz", "Deteção → raiz (alarme sobe)"),
                                         ("ack", "Deteção → ACK (ACK desce)")]):
        configs = list(dados)
        series = [dados[c][col].dropna() for c in configs]
        caixas = ax.boxplot(series, positions=range(len(configs)), widths=0.5,
                            patch_artist=True, showfliers=True,
                            medianprops={"color": TINTA, "linewidth": 1.5},
                            whiskerprops={"color": TINTA_2}, capprops={"color": TINTA_2},
                            flierprops={"marker": "o", "markersize": 4,
                                        "markeredgecolor": TINTA_2})
        for caixa, c in zip(caixas["boxes"], configs):
            caixa.set_facecolor(CONFIGS[c][1])
            caixa.set_edgecolor(CONFIGS[c][1])
        # a mediana vai no rotulo de cada configuracao (nao colide com as caixas)
        ax.set_xticks(range(len(configs)),
                      [f"{CONFIGS[c][0]}\n{s.median():.0f} ms" for c, s in zip(configs, series)],
                      fontsize=11)
        ax.set_title(titulo, loc="left")
        ax.set_yscale("log")
    eixos[0].set_ylabel("Latência (ms, escala log)")
    todos = pd.concat([t[0] for t in tabelas.values()], ignore_index=True)
    lat = latencias(todos)
    lentos = todos.loc[lat["raiz"][lat["raiz"] > 1000].index.union(lat["ack"][lat["ack"] > 1000].index)]
    tent = sorted({int(lentos.tentativas.min()), int(lentos.tentativas.max())}) if len(lentos) else []
    nota = (f" acima de 1 s: alarmes retransmitidos ({'-'.join(map(str, tent))} tentativas)."
            if tent and tent[0] > 1 else "")
    fig.text(0, -0.1, "Alarmes entregues antes de o sensor arder "
             f"({100 * todos.entregue.mean():.0f} %), todas as sementes. "
             "Valor por baixo de cada nome = mediana.\nCaixa = quartis; traço = mediana;" + nota,
             color=TINTA_2, fontsize=11)
    guardar(fig, "2_latencia")


def fig_saltos(tabelas):
    """Latencia mediana do alarme e do ACK em funcao do numero de saltos."""
    escolhidas = [c for c in ("fogo-ns-mrhof", "fogo-st-mrhof") if c in tabelas]
    if not escolhidas:
        return None
    fig, eixos = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
    linhas = []
    for ax, (col, titulo) in zip(eixos, [("raiz", "Alarme (sobe)"), ("ack", "ACK (desce)")]):
        for c in escolhidas:
            nos = tabelas[c][0]
            sel = nos[(nos.entregue == 1) if col == "raiz" else (nos.ack == 1)].copy()
            sel["lat"] = ((sel.raiz_s if col == "raiz" else sel.ack_s) - sel.detecao_s) * 1000
            med = sel.groupby("saltos").lat.median()
            ax.plot(med.index, med.values, "-o", color=CONFIGS[c][1], linewidth=2,
                    markersize=8, label=CONFIGS[c][0].replace("\n", " "))
            for h, v in med.items():
                linhas.append({"config": c, "medida": col, "saltos": h, "mediana_ms": v})
        ax.set_title(titulo, loc="left")
        ax.set_xlabel("Saltos até à raiz")
        ax.set_yscale("log")
    eixos[0].set_ylabel("Latência mediana (ms, escala log)")
    eixos[1].legend(frameon=False, loc="upper left")
    guardar(fig, "3_latencia_saltos")
    return pd.DataFrame(linhas)


def fig_controlo():
    """Mensagens de controlo RPL ao longo do tempo: referencia, fogo, reparacao."""
    paineis = [("ref-ns-mrhof", "Sem fogo (referência)"),
               ("fogo-ns-mrhof", "Frente de fogo"),
               ("repair-ns-mrhof", f"Reparação global aos {REPARACAO_S} s")]
    paineis = [(e, t) for e, t in paineis if any((RAW / e).glob("s*/COOJA.testlog"))]
    if not paineis:
        return
    fig, eixos = plt.subplots(len(paineis), 1, figsize=(12, 2.8 * len(paineis)),
                              sharex=True, sharey=True)
    if len(paineis) == 1:
        eixos = [eixos]
    for ax, (e, titulo) in zip(eixos, paineis):
        _, _, ctrl, ardeu = ler_fogo(e)
        if ctrl.empty:
            continue
        ctrl["dio_dao"] = ctrl.dio + ctrl.dao
        media = ctrl.groupby("t").dio_dao.mean()
        ax.bar(media.index + 5, media.values, width=9, color="#257de0")
        if not ardeu.empty:
            s1 = ardeu[ardeu.semente == ardeu.semente.min()]
            for t in s1.t:
                ax.axvline(t, color=TINTA_2, linewidth=0.8, linestyle=":")
        ax.set_title(titulo, loc="left")
        ax.set_ylabel("DIO + DAO\npor 10 s")
    eixos[-1].set_xlabel("Tempo de simulação (s)")
    fig.text(0, -0.02, "Média entre sementes. Linhas a ponteado: sensores a arder (semente 1).",
             color=TINTA_2, fontsize=11)
    guardar(fig, "4_controlo")


def resumo_reconv(tabelas):
    return pd.DataFrame([{"config": c, "mediana_s": t[1].dt_s.median(),
                          "media_s": t[1].dt_s.mean(), "n": len(t[1])}
                         for c, t in tabelas.items() if not t[1].empty])


def fig_reconv(tabelas):
    """Tempo ate um orfao encontrar pai novo, por configuracao."""
    configs = [c for c in tabelas if not tabelas[c][1].empty]
    if not configs:
        return
    fig, ax = plt.subplots(figsize=(10, 4.6))
    for i, c in enumerate(configs):
        dt = tabelas[c][1].dt_s
        jitter = [(k % 7 - 3) * 0.04 for k in range(len(dt))]
        ax.scatter([i + j for j in jitter], dt, s=64, color=CONFIGS[c][1],
                   edgecolor="white", linewidth=1.5, zorder=3)
        ax.plot([i - 0.25, i + 0.25], [dt.median()] * 2, color=TINTA, linewidth=2)
        ax.annotate(f"{dt.median():.0f} s", (i + 0.27, dt.median()), va="center",
                    color=TINTA, fontsize=11)
    ax.set_xticks(range(len(configs)), [CONFIGS[c][0] for c in configs], fontsize=11)
    ax.set_ylabel("Tempo até ter pai novo (s)")
    ax.set_title("Reconvergência depois de o pai arder", loc="left")
    fig.text(0, -0.04, "Cada ponto é um sensor órfão (todas as sementes); traço = mediana.",
             color=TINTA_2, fontsize=11)
    guardar(fig, "5_reconvergencia")


# ---------------------------------------------------------------- tabelas
def tabela_cenarios():
    linhas = []
    for e in [n for n in EXPERIENCIAS if n.startswith("cen") and not n.startswith("cenC")]:
        cen = ler_chave(e, "CENARIO")
        if cen.empty:
            continue
        al = ler_chave(e, "ALARME")
        d = {"experiencia": e, "sementes": len(cen)}
        for col in ("novo_pai_s", "primeira_leitura_s", "religou_apos_voltar_s"):
            if col in cen:
                d[col + "_media"] = cen[col].mean()
                d[col + "_desvio"] = cen[col].std()
        if not al.empty:
            for col in ("raiz_ms", "ack_ms", "tentativas", "noroute"):
                if col in al:
                    d[col + "_media"] = al[col].mean()
                    d[col + "_desvio"] = al[col].std()
        linhas.append(d)
    for e in [n for n in EXPERIENCIAS if n.startswith("cenC")]:
        es = ler_chave(e, "ESCOLHA")
        if es.empty:
            continue
        linhas.append({"experiencia": e, "sementes": len(es),
                       "prr_media": es.prr.mean(),
                       "saltos_medios_media": es.saltos_medios.mean(),
                       "latencia_media_ms_media": es.latencia_media_ms.mean(),
                       "mudancas_de_pai_media": es.mudancas_de_pai.mean()})
    return pd.DataFrame(linhas)


def main():
    # um nome mudado em experiencias.py nao pode desaparecer das figuras em silencio
    em_falta = (set(CONFIGS) | {"ref-ns-mrhof", "repair-ns-mrhof"}) - set(EXPERIENCIAS)
    if em_falta:
        sys.exit(f"nomes que ja nao existem em experiencias.py: {em_falta}")
    tabelas = {c: ler_fogo(c) for c in existentes()}
    print(f"experiencias de fogo com dados: {', '.join(tabelas) or 'nenhuma'}")
    RES.mkdir(parents=True, exist_ok=True)
    figs = {c: t for c, t in tabelas.items() if c not in FORA_DAS_FIGURAS}
    if tabelas:
        fig_entrega(tabelas).to_csv(RES / "entrega.csv", index=False, float_format="%.2f")
        # as tabelas levam todas as configuracoes; as figuras nao (FORA_DAS_FIGURAS)
        resumo_latencia(tabelas).to_csv(RES / "latencia.csv", index=False, float_format="%.1f")
        fig_latencia(figs)
        sal = fig_saltos(tabelas)
        if sal is not None:
            sal.to_csv(RES / "latencia_saltos.csv", index=False, float_format="%.1f")
        fig_reconv(figs)
        rec = resumo_reconv(tabelas)
        if not rec.empty:
            rec.to_csv(RES / "reconvergencia.csv", index=False, float_format="%.1f")
    fig_controlo()
    cen = tabela_cenarios()
    if not cen.empty:
        cen.to_csv(RES / "cenarios.csv", index=False, float_format="%.2f")
        print("  tabela cenarios.csv")


if __name__ == "__main__":
    main()
