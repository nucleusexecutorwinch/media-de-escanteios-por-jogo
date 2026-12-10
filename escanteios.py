"""Média de escanteios por jogo e ajuste de Poisson e binomial negativa.

Só a biblioteca padrão do Python (3.8+). Funções usadas pelo notebook,
pelo resumo.py e pelos testes.
"""
import csv
import math
import os
import statistics

RAIZ = os.path.dirname(os.path.abspath(__file__))
CSV_PADRAO = os.path.join(RAIZ, "data", "escanteios_por_jogo.csv")

NOMES = {
    "ING": "Premier League 2017/18",
    "ESP": "La Liga 2017/18",
    "ITA": "Serie A 2017/18",
    "ALE": "Bundesliga 2017/18",
    "FRA": "Ligue 1 2017/18",
    "COPA": "Copa do Mundo 2018",
    "EURO": "Eurocopa 2016",
}
LIGAS = ["ING", "ESP", "ITA", "ALE", "FRA"]


# ---------------------------------------------------------------- dados

def carregar(caminho=CSV_PADRAO):
    """Lê o CSV e devolve uma lista de dicts com os números já convertidos."""
    with open(caminho, encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    for r in linhas:
        for k in ("partida_id", "escanteios_mandante", "escanteios_visitante",
                  "total", "escanteios_prorrogacao"):
            r[k] = int(r[k])
    return linhas


def totais(linhas, competicoes=None):
    """Total de escanteios no tempo normal (90 min + acréscimos) de cada jogo."""
    return [r["total"] for r in linhas
            if competicoes is None or r["competicao"] in competicoes]


def resumo(xs):
    """Média, mediana, variância amostral e índice de dispersão (variância / média)."""
    m = statistics.fmean(xs)
    v = statistics.variance(xs)
    return {"jogos": len(xs), "media": m, "mediana": statistics.median(xs),
            "variancia": v, "dispersao": v / m, "minimo": min(xs), "maximo": max(xs)}


# ---------------------------------------------------------------- Poisson

def poisson_logpmf(k, mu):
    return k * math.log(mu) - mu - math.lgamma(k + 1)


def poisson_pmf(k, mu):
    return math.exp(poisson_logpmf(k, mu))


def poisson_loglik(xs, mu=None):
    mu = statistics.fmean(xs) if mu is None else mu
    return sum(poisson_logpmf(x, mu) for x in xs)


# ---------------------------------------------------------------- binomial negativa
# Parametrização por média mu e tamanho r: Var = mu + mu^2 / r.
# r -> infinito leva à Poisson.

def nbinom_logpmf(k, mu, r):
    if math.isinf(r):
        return poisson_logpmf(k, mu)
    return (math.lgamma(k + r) - math.lgamma(r) - math.lgamma(k + 1)
            + r * math.log(r / (r + mu)) + k * math.log(mu / (r + mu)))


def nbinom_pmf(k, mu, r):
    return math.exp(nbinom_logpmf(k, mu, r))


def nbinom_loglik(xs, mu, r):
    return sum(nbinom_logpmf(x, mu, r) for x in xs)


def ajustar_nbinom(xs, r_max=1e6):
    """Máxima verossimilhança da binomial negativa.

    A estimativa de mu é a média amostral. Para r maximiza a verossimilhança
    perfilada com busca de seção áurea em log(r). Se o máximo cai no limite
    superior (variância <= média), devolve r = inf, que é a Poisson.
    """
    mu = statistics.fmean(xs)
    # agrupa valores iguais para acelerar
    freq = {}
    for x in xs:
        freq[x] = freq.get(x, 0) + 1

    def ll(logr):
        r = math.exp(logr)
        return sum(n * nbinom_logpmf(k, mu, r) for k, n in freq.items())

    a, b = math.log(0.05), math.log(r_max)
    g = (math.sqrt(5) - 1) / 2
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd = ll(c), ll(d)
    for _ in range(200):
        if fc > fd:
            b, d, fd = d, c, fc
            c = b - g * (b - a)
            fc = ll(c)
        else:
            a, c, fc = c, d, fd
            d = a + g * (b - a)
            fd = ll(d)
        if b - a < 1e-9:
            break
    logr = (a + b) / 2
    if logr > math.log(r_max) - 0.01:
        return mu, math.inf
    return mu, math.exp(logr)


# ---------------------------------------------------------------- comparação

def comparar(xs):
    """Ajusta os dois modelos e compara por AIC e teste da razão de verossimilhança.

    O p-valor usa a mistura 50:50 de qui-quadrado com 0 e 1 grau de liberdade,
    porque r = infinito está na fronteira do espaço de parâmetros.
    """
    mu = statistics.fmean(xs)
    llp = poisson_loglik(xs, mu)
    _, r = ajustar_nbinom(xs)
    lln = nbinom_loglik(xs, mu, r)
    lr = max(0.0, 2 * (lln - llp))
    p = 0.5 * math.erfc(math.sqrt(lr / 2)) if lr > 0 else 1.0
    aic_p, aic_n = 2 - 2 * llp, 4 - 2 * lln
    return {"mu": mu, "r": r, "ll_poisson": llp, "ll_nbinom": lln,
            "aic_poisson": aic_p, "aic_nbinom": aic_n, "lr": lr, "p_valor": p,
            "melhor": "binomial negativa" if aic_n < aic_p else "Poisson"}


def prob_acima(linha, mu, r=math.inf):
    """P(total > linha) para uma linha como 8.5, pelo modelo."""
    k_max = math.floor(linha)
    return 1.0 - sum(nbinom_pmf(k, mu, r) for k in range(k_max + 1))


def prob_acima_empirica(xs, linha):
    return sum(1 for x in xs if x > linha) / len(xs)


def tabela_linhas(xs, linhas=(7.5, 8.5, 9.5, 10.5, 11.5, 12.5)):
    """Frequência observada e prevista pelos dois modelos para cada linha."""
    c = comparar(xs)
    out = []
    for L in linhas:
        out.append({"linha": L,
                    "observado": prob_acima_empirica(xs, L),
                    "poisson": prob_acima(L, c["mu"]),
                    "nbinom": prob_acima(L, c["mu"], c["r"])})
    return out


def qui_quadrado(xs, mu, r=math.inf, faixas=((0, 5), (6, 7), (8, 9), (10, 11), (12, 13), (14, 15), (16, 99))):
    """Estatística qui-quadrado de aderência por faixas de total (última faixa aberta)."""
    n = len(xs)
    chi = 0.0
    for i, (a, b) in enumerate(faixas):
        obs = sum(1 for x in xs if a <= x <= b) if i < len(faixas) - 1 else sum(1 for x in xs if x >= a)
        if i < len(faixas) - 1:
            esp = n * sum(nbinom_pmf(k, mu, r) for k in range(a, b + 1))
        else:
            esp = n * (1 - sum(nbinom_pmf(k, mu, r) for k in range(a)))
        chi += (obs - esp) ** 2 / esp
    return chi


def qui2_sf(x, gl):
    """P(Qui2 com gl graus de liberdade > x), gl inteiro positivo."""
    if x <= 0:
        return 1.0
    h = x / 2
    if gl % 2 == 0:
        termo, soma = 1.0, 1.0
        for i in range(1, gl // 2):
            termo *= h / i
            soma += termo
        return math.exp(-h) * soma
    soma = math.erfc(math.sqrt(h))
    termo = math.exp(-h) / math.sqrt(math.pi * h)
    for i in range(1, (gl - 1) // 2 + 1):
        termo *= h / (i - 0.5)
        soma += termo
    return soma


def teste_subdispersao(xs):
    """P-valor unilateral de variância menor que a média sob a Poisson.

    Usa (n - 1) * variância / média, que segue qui-quadrado com n - 1 graus de liberdade.
    """
    s = resumo(xs)
    estat = (s["jogos"] - 1) * s["dispersao"]
    return 1.0 - qui2_sf(estat, s["jogos"] - 1)
