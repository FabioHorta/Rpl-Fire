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
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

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
def kv(campos):
    """'a=1 b=x' -> {'a': 1.0, 'b': 'x'}; '-' e 'undefined' passam a None."""
    out = {}
    for c in campos:
        if "=" not in c:
            continue
        k, v = c.split("=", 1)
        if v in ("-", "undefined", ""):
            out[k] = None
        else:
            try:
                out[k] = float(v)
            except ValueError:
                out[k] = v
    return out


def corridas(experiencia):
    """(semente, linhas do log) de cada corrida concluida."""
    for log in sorted((RAW / experiencia).glob("s*/COOJA.testlog")):
        semente = int(log.parent.name[1:])
        yield semente, log.read_text(errors="replace").splitlines()


def ler_fogo(experiencia):
    """Tabelas da frente de fogo: nos, reconvergencias, controlo, ardidos."""
    nos, reconv, ctrl, ardeu = [], [], [], []
    for semente, linhas in corridas(experiencia):
        for ln in linhas:
            f = ln.split()
            if not f:
                continue
            if f[0] == "NO":
                d = kv(f[2:])
                d.update(no=int(f[1]), semente=semente)
                nos.append(d)
            elif f[0] == "RECONV":
                d = kv(f[2:])
                d.update(no=int(f[1]), semente=semente)
                reconv.append(d)
            elif f[0] == "CTRL":
                d = kv(f[2:])
                d.update(t=float(f[1]), semente=semente)
                ctrl.append(d)
            elif len(f) >= 4 and f[1] == "SCRIPT" and f[2] == "ardeu":
                ardeu.append({"t": int(f[0]) / 1e6, "no": int(f[3]), "semente": semente})
    return (pd.DataFrame(nos), pd.DataFrame(reconv),
            pd.DataFrame(ctrl), pd.DataFrame(ardeu))


def ler_chave(experiencia, prefixo):
    """Linhas 'PREFIXO chave=valor ...' de cada semente."""
    linhas_out = []
    for semente, linhas in corridas(experiencia):
        for ln in linhas:
            if ln.startswith(prefixo + " "):
                d = kv(ln.split()[1:])
                d["semente"] = semente
                linhas_out.append(d)
    return pd.DataFrame(linhas_out)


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
def fig_entrega(tabelas):
    """Percentagem de alarmes entregues (e ACK recebidos) antes de o no arder."""
    linhas = []
    for c, (nos, _, _, _) in tabelas.items():
        por_semente = nos.groupby("semente").agg(entregue=("entregue", "mean"),
                                                 ack=("ack", "mean")) * 100
        linhas.append({"config": c,
                       "entregue_media": por_semente.entregue.mean(),
                       "entregue_desvio": por_semente.entregue.std(),
                       "ack_media": por_semente.ack.mean(),
                       "ack_desvio": por_semente.ack.std(),
                       "sementes": len(por_semente)})
    df = pd.DataFrame(linhas)
    fig, eixos = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    for ax, (col, titulo) in zip(eixos, [("entregue", "Alarme chegou à raiz"),
                                         ("ack", "ACK voltou ao sensor")]):
        x = range(len(df))
        barras = ax.bar(x, df[f"{col}_media"], width=0.6,
                        color=[CONFIGS[c][1] for c in df.config],
                        yerr=df[f"{col}_desvio"], capsize=3,
                        error_kw={"elinewidth": 1, "ecolor": TINTA_2})
        rotular_barras(ax, barras, df[f"{col}_media"], "{:.0f}%")
        ax.set_xticks(list(x), [CONFIGS[c][0] for c in df.config], fontsize=11)
        ax.set_title(titulo + "\nantes de o sensor arder", loc="left")
        ax.set_ylim(0, 110)
    eixos[0].set_ylabel("Alarmes (%)")
    fig.text(0, -0.04, f"Média de {int(df.sementes.min())}-{int(df.sementes.max())} sementes; "
             "barras de erro = desvio padrão entre sementes.", color=TINTA_2, fontsize=11)
    guardar(fig, "1_entrega")
    return df


def fig_latencia(tabelas):
    """Latencia detecao -> raiz e detecao -> ACK, todos os alarmes entregues."""
    dados = {}
    for c, (nos, _, _, _) in tabelas.items():
        ok = nos[nos.entregue == 1]
        dados[c] = {"raiz": (ok.raiz_s - ok.detecao_s) * 1000,
                    "ack": (nos[nos.ack == 1].ack_s - nos[nos.ack == 1].detecao_s) * 1000}
    fig, eixos = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    resumo = []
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
        for i, s in enumerate(series):
            if len(s):
                ax.annotate(f"{s.median():.0f} ms", (i, s.median()), xytext=(18, 0),
                            textcoords="offset points", va="center",
                            color=TINTA, fontsize=11)
                resumo.append({"config": configs[i], "medida": col,
                               "mediana_ms": s.median(), "media_ms": s.mean(),
                               "p90_ms": s.quantile(0.9), "n": len(s)})
        ax.set_xticks(range(len(configs)), [CONFIGS[c][0] for c in configs], fontsize=11)
        ax.set_title(titulo, loc="left")
        ax.set_yscale("log")
    eixos[0].set_ylabel("Latência (ms, escala log)")
    fig.text(0, -0.04, "Todos os alarmes entregues antes de o sensor arder, todas as sementes. "
             "Caixa = quartis; traço = mediana.", color=TINTA_2, fontsize=11)
    guardar(fig, "2_latencia")
    return pd.DataFrame(resumo)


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
               ("repair-ns-mrhof", "Reparação global aos 300 s")]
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


def fig_reconv(tabelas):
    """Tempo ate um orfao encontrar pai novo, por configuracao."""
    configs = [c for c in tabelas if not tabelas[c][1].empty]
    if not configs:
        return None
    fig, ax = plt.subplots(figsize=(10, 4.6))
    resumo = []
    for i, c in enumerate(configs):
        dt = tabelas[c][1].dt_s
        jitter = [(k % 7 - 3) * 0.04 for k in range(len(dt))]
        ax.scatter([i + j for j in jitter], dt, s=64, color=CONFIGS[c][1],
                   edgecolor="white", linewidth=1.5, zorder=3)
        ax.plot([i - 0.25, i + 0.25], [dt.median()] * 2, color=TINTA, linewidth=2)
        ax.annotate(f"{dt.median():.0f} s", (i + 0.27, dt.median()), va="center",
                    color=TINTA, fontsize=11)
        resumo.append({"config": c, "mediana_s": dt.median(), "media_s": dt.mean(),
                       "n": len(dt)})
    ax.set_xticks(range(len(configs)), [CONFIGS[c][0] for c in configs], fontsize=11)
    ax.set_ylabel("Tempo até ter pai novo (s)")
    ax.set_title("Reconvergência depois de o pai arder", loc="left")
    fig.text(0, -0.04, "Cada ponto é um sensor órfão (todas as sementes); traço = mediana.",
             color=TINTA_2, fontsize=11)
    guardar(fig, "5_reconvergencia")
    return pd.DataFrame(resumo)


# ---------------------------------------------------------------- tabelas
def tabela_cenarios():
    linhas = []
    for e in ["cenA", "cenB", "cenD", "cenD-sair60", "cenE-ns", "cenE-st"]:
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
    for e in ["cenC-ns-mrhof", "cenC-ns-of0", "cenC-st-mrhof", "cenC-st-of0fixo"]:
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
    tabelas = {c: ler_fogo(c) for c in existentes()}
    print(f"experiencias de fogo com dados: {', '.join(tabelas) or 'nenhuma'}")
    RES.mkdir(parents=True, exist_ok=True)
    if tabelas:
        fig_entrega(tabelas).to_csv(RES / "entrega.csv", index=False, float_format="%.2f")
        fig_latencia(tabelas).to_csv(RES / "latencia.csv", index=False, float_format="%.1f")
        sal = fig_saltos(tabelas)
        if sal is not None:
            sal.to_csv(RES / "latencia_saltos.csv", index=False, float_format="%.1f")
        rec = fig_reconv(tabelas)
        if rec is not None:
            rec.to_csv(RES / "reconvergencia.csv", index=False, float_format="%.1f")
    fig_controlo()
    cen = tabela_cenarios()
    if not cen.empty:
        cen.to_csv(RES / "cenarios.csv", index=False, float_format="%.2f")
        print("  tabela cenarios.csv")


if __name__ == "__main__":
    main()
