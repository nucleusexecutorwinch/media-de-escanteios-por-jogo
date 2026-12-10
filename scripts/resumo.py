"""Imprime as tabelas do README a partir de data/escanteios_por_jogo.csv.

Uso: python scripts/resumo.py
"""
import math
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import escanteios as e  # noqa: E402


def br(x, casas=2):
    """Número no formato brasileiro: vírgula decimal."""
    if isinstance(x, float) and math.isinf(x):
        return "∞"
    return f"{x:.{casas}f}".replace(".", ",")


def pct(x):
    return br(100 * x, 1) + "%"


def p_txt(p):
    return "< 0,001" if p < 0.001 else br(p, 3)


GRUPOS = [([c], e.NOMES[c]) for c in e.NOMES] + [
    (e.LIGAS, "Cinco ligas juntas"),
    (list(e.NOMES), "Todas as 1.941 partidas"),
]


def tabela_medias(linhas):
    out = ["| Competição | Jogos | Média | Mandante | Visitante | Mediana | Variância | Variância / média |",
           "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for comps, nome in GRUPOS:
        sel = [r for r in linhas if r["competicao"] in comps]
        s = e.resumo([r["total"] for r in sel])
        mand = statistics.fmean(r["escanteios_mandante"] for r in sel)
        vis = statistics.fmean(r["escanteios_visitante"] for r in sel)
        med = s["mediana"]
        med = br(med, 1) if med != int(med) else str(int(med))
        out.append(f"| {nome} | {s['jogos']} | {br(s['media'])} | {br(mand)} | {br(vis)} | "
                   f"{med} | {br(s['variancia'])} | {br(s['dispersao'])} |")
    return "\n".join(out)


def tabela_modelos(linhas):
    out = ["| Competição | r da binomial negativa | AIC Poisson | AIC binomial negativa | Razão de verossimilhança | p-valor | Melhor pelo AIC |",
           "|---|---:|---:|---:|---:|---:|---|"]
    for comps, nome in GRUPOS:
        c = e.comparar(e.totais(linhas, comps))
        r = "∞" if math.isinf(c["r"]) else br(c["r"], 1)
        out.append(f"| {nome} | {r} | {br(c['aic_poisson'], 1)} | {br(c['aic_nbinom'], 1)} | "
                   f"{br(c['lr'])} | {p_txt(c['p_valor'])} | {c['melhor']} |")
    return "\n".join(out)


def tabela_aderencia(linhas):
    out = ["| Competição | Qui² Poisson (5 gl) | p | Qui² binomial negativa (4 gl) | p |",
           "|---|---:|---:|---:|---:|"]
    # Copa e Euro ficam de fora: com 51 e 64 jogos as faixas extremas têm menos de 5 jogos esperados
    for comps, nome in GRUPOS[:5] + GRUPOS[7:8]:
        xs = e.totais(linhas, comps)
        c = e.comparar(xs)
        qp = e.qui_quadrado(xs, c["mu"])
        qn = e.qui_quadrado(xs, c["mu"], c["r"])
        out.append(f"| {nome} | {br(qp)} | {p_txt(e.qui2_sf(qp, 5))} | {br(qn)} | {p_txt(e.qui2_sf(qn, 4))} |")
    return "\n".join(out)


def tabela_linhas(linhas, comps=e.LIGAS):
    xs = e.totais(linhas, comps)
    out = ["| Total de escanteios | Observado | Poisson | Binomial negativa |",
           "|---|---:|---:|---:|"]
    for t in e.tabela_linhas(xs):
        out.append(f"| mais de {br(t['linha'], 1)} | {pct(t['observado'])} | {pct(t['poisson'])} | {pct(t['nbinom'])} |")
    return "\n".join(out)


def principais(linhas):
    xs = e.totais(linhas, e.LIGAS)
    s = e.resumo(xs)
    tudo = e.resumo(e.totais(linhas))
    prorrog = [r for r in linhas if r["escanteios_prorrogacao"] > 0]
    return {
        "media_ligas": br(s["media"]),
        "media_todas": br(tudo["media"]),
        "jogos_todas": tudo["jogos"],
        "minimo": tudo["minimo"],
        "maximo": tudo["maximo"],
        "prorrogacao_jogos": len(prorrog),
        "prorrogacao_escanteios": sum(r["escanteios_prorrogacao"] for r in prorrog),
        "p_subdispersao_copa": br(e.teste_subdispersao(e.totais(linhas, ["COPA"]))),
        "p_subdispersao_euro": br(e.teste_subdispersao(e.totais(linhas, ["EURO"]))),
    }


def main():
    linhas = e.carregar()
    print("## Médias por liga\n")
    print(tabela_medias(linhas))
    print("\n## Poisson ou binomial negativa\n")
    print(tabela_modelos(linhas))
    print()
    print(tabela_aderencia(linhas))
    print("\n## Probabilidade de cada linha (cinco ligas, 1.826 jogos)\n")
    print(tabela_linhas(linhas))
    print("\n## Outros números\n")
    for k, v in principais(linhas).items():
        print(f"- {k}: {v}")


if __name__ == "__main__":
    main()
