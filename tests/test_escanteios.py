"""Testes: python -m unittest discover -s tests"""
import math
import os
import random
import re
import sys
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "scripts"))

import escanteios as e  # noqa: E402
import resumo  # noqa: E402


class Distribuicoes(unittest.TestCase):
    def test_pmfs_somam_um(self):
        for mu, r in [(9.9, math.inf), (9.9, 65.0), (3.0, 1.5)]:
            self.assertAlmostEqual(sum(e.nbinom_pmf(k, mu, r) for k in range(200)), 1.0, places=9)

    def test_nbinom_tende_a_poisson(self):
        for k in (0, 5, 10, 20):
            self.assertAlmostEqual(e.nbinom_pmf(k, 10.0, 1e6), e.poisson_pmf(k, 10.0), delta=1e-5)

    def test_variancia_da_nbinom(self):
        mu, r = 10.0, 40.0
        m = sum(k * e.nbinom_pmf(k, mu, r) for k in range(300))
        v = sum((k - m) ** 2 * e.nbinom_pmf(k, mu, r) for k in range(300))
        self.assertAlmostEqual(m, mu, places=6)
        self.assertAlmostEqual(v, mu + mu * mu / r, places=5)

    def test_qui2_valores_criticos(self):
        for x, gl in [(3.841, 1), (5.991, 2), (9.488, 4), (11.070, 5)]:
            self.assertAlmostEqual(e.qui2_sf(x, gl), 0.05, places=3)


class Ajuste(unittest.TestCase):
    def amostra_nbinom(self, mu, r, n, seed):
        # binomial negativa como mistura gama-Poisson
        rng = random.Random(seed)
        out = []
        for _ in range(n):
            lam = rng.gammavariate(r, mu / r)
            # Poisson por inversão
            k, p, u = 0, math.exp(-lam), rng.random()
            acc = p
            while u > acc:
                k += 1
                p *= lam / k
                acc += p
            out.append(k)
        return out

    def test_recupera_r(self):
        xs = self.amostra_nbinom(10.0, 5.0, 20000, seed=1)
        mu, r = e.ajustar_nbinom(xs)
        self.assertAlmostEqual(mu, 10.0, delta=0.1)
        self.assertGreater(r, 4.0)
        self.assertLess(r, 6.0)

    def test_subdisperso_vira_poisson(self):
        xs = [9, 10, 10, 11, 9, 10, 11, 10, 9, 10] * 20
        _, r = e.ajustar_nbinom(xs)
        self.assertTrue(math.isinf(r))
        c = e.comparar(xs)
        self.assertEqual(c["lr"], 0.0)
        self.assertEqual(c["melhor"], "Poisson")

    def test_prob_acima(self):
        self.assertAlmostEqual(e.prob_acima(-0.5, 10.0), 1.0)
        self.assertAlmostEqual(e.prob_acima(1.5, 2.0), 1 - 3 * math.exp(-2.0), places=12)
        self.assertEqual(e.prob_acima_empirica([1, 2, 3, 4], 2.5), 0.5)


class DadosEReadme(unittest.TestCase):
    """Confere o CSV e se as tabelas do README são as que resumo.py imprime."""

    @classmethod
    def setUpClass(cls):
        cls.linhas = e.carregar()
        with open(os.path.join(RAIZ, "README.md"), encoding="utf-8") as f:
            cls.readme = f.read()

    def test_csv(self):
        self.assertEqual(len(self.linhas), 1941)
        por = {}
        for r in self.linhas:
            por[r["competicao"]] = por.get(r["competicao"], 0) + 1
            self.assertEqual(r["total"], r["escanteios_mandante"] + r["escanteios_visitante"])
        self.assertEqual(por, {"ING": 380, "ESP": 380, "ITA": 380, "ALE": 306,
                               "FRA": 380, "COPA": 64, "EURO": 51})
        self.assertEqual(len({r["partida_id"] for r in self.linhas}), 1941)

    def test_final_da_copa(self):
        # França 4 x 2 Croácia, 15/07/2018
        r = next(r for r in self.linhas if r["partida_id"] == 2058017)
        self.assertEqual((r["mandante"], r["visitante"]), ("France", "Croatia"))
        self.assertEqual((r["escanteios_mandante"], r["escanteios_visitante"]), (2, 6))

    def test_nomes_com_acento(self):
        nomes = {r["mandante"] for r in self.linhas}
        self.assertIn("Bayern München", nomes)
        self.assertFalse(any("\\u" in n for n in nomes))

    def test_tabelas_no_readme(self):
        for tabela in (resumo.tabela_medias(self.linhas), resumo.tabela_modelos(self.linhas),
                       resumo.tabela_aderencia(self.linhas), resumo.tabela_linhas(self.linhas)):
            self.assertIn(tabela, self.readme)

    def test_numeros_soltos_no_readme(self):
        p = resumo.principais(self.linhas)
        self.assertIn(f"**{p['media_ligas']} escanteios por jogo**", self.readme)
        self.assertIn(f"{p['prorrogacao_escanteios']} escanteios", self.readme)
        self.assertIn(f"{p['prorrogacao_jogos']} jogos", self.readme)
        self.assertRegex(self.readme, rf"de {p['minimo']} a {p['maximo']} escanteios")
        self.assertIn(f"p = {p['p_subdispersao_copa']} na Copa e {p['p_subdispersao_euro']} na Euro", self.readme)


if __name__ == "__main__":
    unittest.main()
