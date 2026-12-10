"""Baixa o conjunto de eventos da Wyscout (Pappalardo et al., 2019) no figshare
e gera data/escanteios_por_jogo.csv com os escanteios de cada partida.

Uso:
    python scripts/baixar_dados.py            # baixa (~78 MB) e gera o CSV
    python scripts/baixar_dados.py --cache X  # usa outra pasta para os zips

Fonte: https://doi.org/10.6084/m9.figshare.c.4415000.v5 (CC BY 4.0).
Só a biblioteca padrão do Python.
"""
import argparse
import csv
import json
import os
import sys
import urllib.request
import zipfile

ARQUIVOS = {
    "events.zip": "https://ndownloader.figshare.com/files/14464685",
    "matches.zip": "https://ndownloader.figshare.com/files/14464622",
    "teams.json": "https://ndownloader.figshare.com/files/15073697",
}

# nome do arquivo no zip -> (código curto, nome em português)
COMPETICOES = {
    "England": ("ING", "Premier League 2017/18"),
    "Spain": ("ESP", "La Liga 2017/18"),
    "Italy": ("ITA", "Serie A 2017/18"),
    "Germany": ("ALE", "Bundesliga 2017/18"),
    "France": ("FRA", "Ligue 1 2017/18"),
    "World_Cup": ("COPA", "Copa do Mundo 2018"),
    "European_Championship": ("EURO", "Eurocopa 2016"),
}

CAMPOS = [
    "competicao", "partida_id", "data_utc", "mandante", "visitante",
    "escanteios_mandante", "escanteios_visitante", "total",
    "escanteios_prorrogacao",
]

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def baixar(cache):
    os.makedirs(cache, exist_ok=True)
    for nome, url in ARQUIVOS.items():
        destino = os.path.join(cache, nome)
        if os.path.exists(destino):
            continue
        print(f"baixando {nome} ...", file=sys.stderr)
        req = urllib.request.Request(url, headers={"User-Agent": "media-de-escanteios-por-jogo"})
        with urllib.request.urlopen(req, timeout=300) as r, open(destino + ".tmp", "wb") as f:
            while True:
                bloco = r.read(1 << 20)
                if not bloco:
                    break
                f.write(bloco)
        os.replace(destino + ".tmp", destino)


def nome_time(times, team_id):
    t = times.get(int(team_id))
    if t is None:
        return str(team_id)
    nome = t["name"]
    # o arquivo da Wyscout traz nomes com escapes duplos (ex.: "Deportivo Alav\\u00e9s")
    if "\\u" in nome:
        nome = nome.encode("latin-1", "backslashreplace").decode("unicode_escape")
    return nome


def linhas_da_competicao(chave, eventos_zip, partidas_zip, times):
    codigo, _ = COMPETICOES[chave]
    partidas = json.loads(partidas_zip.read(f"matches_{chave}.json"))
    eventos = json.loads(eventos_zip.read(f"events_{chave}.json"))

    # conta escanteios por partida, time e período (1H/2H = tempo normal; E1/E2 = prorrogação)
    cont = {}
    for e in eventos:
        if e["subEventName"] != "Corner":
            continue
        prorrog = e["matchPeriod"] in ("E1", "E2")
        k = (e["matchId"], e["teamId"], prorrog)
        cont[k] = cont.get(k, 0) + 1
    del eventos

    linhas = []
    for p in partidas:
        mid = p["wyId"]
        lados = {d["side"]: d["teamId"] for d in p["teamsData"].values()}
        casa, fora = lados["home"], lados["away"]
        ec = cont.get((mid, casa, False), 0)
        ef = cont.get((mid, fora, False), 0)
        ext = cont.get((mid, casa, True), 0) + cont.get((mid, fora, True), 0)
        linhas.append({
            "competicao": codigo,
            "partida_id": mid,
            "data_utc": p["dateutc"],
            "mandante": nome_time(times, casa),
            "visitante": nome_time(times, fora),
            "escanteios_mandante": ec,
            "escanteios_visitante": ef,
            "total": ec + ef,
            "escanteios_prorrogacao": ext,
        })
    linhas.sort(key=lambda r: (r["data_utc"], r["partida_id"]))
    return linhas


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cache", default=os.path.join(RAIZ, ".cache"))
    ap.add_argument("--saida", default=os.path.join(RAIZ, "data", "escanteios_por_jogo.csv"))
    args = ap.parse_args()

    baixar(args.cache)
    times = {t["wyId"]: t for t in json.load(open(os.path.join(args.cache, "teams.json"), encoding="utf-8"))}
    ez = zipfile.ZipFile(os.path.join(args.cache, "events.zip"))
    mz = zipfile.ZipFile(os.path.join(args.cache, "matches.zip"))

    todas = []
    for chave, (codigo, nome) in COMPETICOES.items():
        linhas = linhas_da_competicao(chave, ez, mz, times)
        print(f"{codigo:5} {nome:24} {len(linhas):4} partidas", file=sys.stderr)
        todas.extend(linhas)

    os.makedirs(os.path.dirname(args.saida), exist_ok=True)
    with open(args.saida, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS, lineterminator="\n")
        w.writeheader()
        w.writerows(todas)
    print(f"{len(todas)} partidas -> {os.path.relpath(args.saida, RAIZ)}")


if __name__ == "__main__":
    main()
