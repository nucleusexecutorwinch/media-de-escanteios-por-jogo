# Média de escanteios por jogo e sua distribuição

Nas cinco grandes ligas europeias de 2017/18 a média foi de **9,96 escanteios por jogo** (1.826 partidas), entre 9,45 na Bundesliga e 10,31 na Serie A. O total de um jogo segue quase uma Poisson, mas a binomial negativa descreve melhor as caudas, e este repositório traz os dados, o notebook e o código que fazem as duas contas.

![Média de escanteios por jogo: distribuição de escanteios em pontos e curva ajustada](assets/banner.webp)

*Atualizado em 10/12/2026.*

O conjunto cobre 1.941 partidas com os eventos registrados pela Wyscout e publicados como dados abertos por Pappalardo et al. (2019). De cada partida tiramos só os escanteios de mandante e visitante. Num único jogo o total variou de 2 a 23 escanteios.

## Conteúdo

| Arquivo | O que faz |
|---|---|
| `data/escanteios_por_jogo.csv` | Um jogo por linha: competição, data, times, escanteios de cada lado, total no tempo normal e escanteios na prorrogação |
| `notebooks/media_de_escanteios.ipynb` | O notebook com tabelas, ajuste dos dois modelos e gráfico, já executado |
| `escanteios.py` | Poisson, binomial negativa por máxima verossimilhança, AIC, razão de verossimilhança e qui-quadrado, só com a biblioteca padrão |
| `scripts/baixar_dados.py` | Baixa os eventos do figshare (78 MB) e refaz o CSV |
| `scripts/resumo.py` | Imprime todas as tabelas deste README |
| `tests/` | 13 testes, incluindo a conferência das tabelas do README com o código |

```bash
git clone https://github.com/nucleusexecutorwinch/media-de-escanteios-por-jogo
cd media-de-escanteios-por-jogo
python3 scripts/resumo.py                     # tabelas, sem dependências
python3 -m unittest discover -s tests         # 13 testes
python3 scripts/baixar_dados.py               # opcional: refaz o CSV a partir da fonte
pip install jupyter matplotlib && jupyter notebook notebooks/media_de_escanteios.ipynb
```

O CSV conta escanteios no tempo normal, com acréscimos. Prorrogação fica numa coluna separada porque só existe em mata-mata. Foram 32 escanteios em 10 jogos da Copa de 2018 e da Euro 2016.

## Médias por liga

| Competição | Jogos | Média | Mandante | Visitante | Mediana | Variância | Variância / média |
|---|---:|---:|---:|---:|---:|---:|---:|
| Premier League 2017/18 | 380 | 10,29 | 5,75 | 4,54 | 10 | 11,19 | 1,09 |
| La Liga 2017/18 | 380 | 9,81 | 5,61 | 4,19 | 10 | 9,99 | 1,02 |
| Serie A 2017/18 | 380 | 10,31 | 5,58 | 4,73 | 10 | 12,84 | 1,25 |
| Bundesliga 2017/18 | 306 | 9,45 | 5,15 | 4,29 | 9 | 11,82 | 1,25 |
| Ligue 1 2017/18 | 380 | 9,84 | 5,47 | 4,37 | 9,5 | 11,20 | 1,14 |
| Copa do Mundo 2018 | 64 | 9,19 | 4,73 | 4,45 | 9 | 7,27 | 0,79 |
| Eurocopa 2016 | 51 | 10,10 | 5,14 | 4,96 | 10 | 8,73 | 0,86 |
| Cinco ligas juntas | 1826 | 9,96 | 5,53 | 4,43 | 10 | 11,47 | 1,15 |
| Todas as 1.941 partidas | 1941 | 9,94 | 5,49 | 4,44 | 10 | 11,27 | 1,13 |

O mandante bate em média cerca de um escanteio a mais que o visitante nas ligas (5,53 contra 4,43). Na Copa de 2018, com quase todos os jogos em campo neutro, a diferença cai para 0,28.

A última coluna é o índice de dispersão. Numa Poisson a variância é igual à média e o índice dá 1. Nas cinco ligas ele fica entre 1,02 e 1,25. Nos dois torneios de seleções fica abaixo de 1, mas com 64 e 51 jogos o teste de dispersão não rejeita a Poisson (p = 0,11 na Copa e 0,26 na Euro).

Para médias recentes, com nove ligas na temporada 2025/26, mediana e quartis por liga, veja a página [média de escanteios por jogo em 2025/26](https://nucleusexecutorwinch.github.io/api-futebol-gratis/media-de-escanteios-por-jogo/?utm_source=github&utm_medium=readme&utm_campaign=nucleusexecutorwinch).

## Poisson ou binomial negativa

A Poisson tem um parâmetro só, a média μ, e obriga a variância a ser igual a ela. A binomial negativa acrescenta `r` e permite variância maior, Var = μ + μ²/r. Quando `r` vai ao infinito, ela vira a Poisson. A binomial negativa também aparece como mistura de Poissons com médias diferentes, o que combina com uma liga em que cada confronto tem sua própria expectativa de escanteios.

Nos dois modelos a estimativa de μ é a média amostral. `ajustar_nbinom` acha `r` maximizando a verossimilhança perfilada:

```python
import escanteios as e

xs = e.totais(e.carregar(), e.LIGAS)   # 1.826 jogos das cinco ligas
mu, r = e.ajustar_nbinom(xs)           # 9.957..., 65.36...
c = e.comparar(xs)
print(c["aic_poisson"], c["aic_nbinom"], c["p_valor"])
```

| Competição | r da binomial negativa | AIC Poisson | AIC binomial negativa | Razão de verossimilhança | p-valor | Melhor pelo AIC |
|---|---:|---:|---:|---:|---:|---|
| Premier League 2017/18 | 119,4 | 1992,9 | 1993,6 | 1,31 | 0,126 | Poisson |
| La Liga 2017/18 | 583,3 | 1949,3 | 1951,2 | 0,05 | 0,410 | Poisson |
| Serie A 2017/18 | 42,1 | 2048,8 | 2041,1 | 9,67 | < 0,001 | binomial negativa |
| Bundesliga 2017/18 | 37,3 | 1625,1 | 1618,9 | 8,18 | 0,002 | binomial negativa |
| Ligue 1 2017/18 | 73,9 | 1987,2 | 1986,1 | 3,14 | 0,038 | binomial negativa |
| Copa do Mundo 2018 | ∞ | 310,3 | 312,3 | 0,00 | 1,000 | Poisson |
| Eurocopa 2016 | ∞ | 255,0 | 257,0 | 0,00 | 1,000 | Poisson |
| Cinco ligas juntas | 65,4 | 9613,6 | 9596,6 | 19,03 | < 0,001 | binomial negativa |
| Todas as 1.941 partidas | 74,0 | 10178,9 | 10164,9 | 15,93 | < 0,001 | binomial negativa |

O p-valor vem do teste da razão de verossimilhança. Como a Poisson está na fronteira (r = ∞), a referência é a mistura meio a meio de qui-quadrado com 0 e 1 grau de liberdade, e não o qui-quadrado comum.

Na Premier League e em La Liga o parâmetro extra não compensa. Na Serie A e na Bundesliga compensa com folga. Juntando as cinco ligas, a binomial negativa ganha por 17 pontos de AIC, em parte porque cada liga tem média própria e a mistura delas aumenta a variância.

O teste de aderência por faixas de total (0-5, 6-7, 8-9, 10-11, 12-13, 14-15, 16 ou mais) conta a mesma história:

| Competição | Qui² Poisson (5 gl) | p | Qui² binomial negativa (4 gl) | p |
|---|---:|---:|---:|---:|
| Premier League 2017/18 | 2,81 | 0,729 | 1,09 | 0,895 |
| La Liga 2017/18 | 6,03 | 0,303 | 5,61 | 0,230 |
| Serie A 2017/18 | 10,19 | 0,070 | 1,12 | 0,891 |
| Bundesliga 2017/18 | 11,28 | 0,046 | 2,73 | 0,605 |
| Ligue 1 2017/18 | 4,39 | 0,494 | 3,19 | 0,527 |
| Cinco ligas juntas | 21,79 | < 0,001 | 2,04 | 0,728 |

A Copa e a Euro ficam fora desta tabela porque, com tão poucos jogos, as faixas das pontas esperam menos de 5 partidas.

![Distribuição do total de escanteios nas cinco ligas, observada e ajustada](assets/distribuicao.png)

A Poisson põe jogos demais entre 8 e 12 escanteios e de menos nas pontas, de 2 a 5 e de 17 a 20. A binomial negativa reduz essas diferenças dos dois lados.

## Probabilidade de cada linha

Com μ e `r` em mãos, a chance de um jogo passar de certo total sai direto do modelo. A tabela compara a frequência observada nas 1.826 partidas das cinco ligas com o que cada modelo prevê:

| Total de escanteios | Observado | Poisson | Binomial negativa |
|---|---:|---:|---:|
| mais de 7,5 | 75,7% | 77,6% | 75,7% |
| mais de 8,5 | 65,2% | 66,2% | 64,7% |
| mais de 9,5 | 53,2% | 53,7% | 52,8% |
| mais de 10,5 | 41,2% | 41,2% | 41,2% |
| mais de 11,5 | 30,4% | 29,8% | 30,6% |
| mais de 12,5 | 21,8% | 20,4% | 21,7% |

No meio da distribuição os dois modelos quase empatam. A diferença aparece longe da média. A Poisson superestima jogos com mais de 7,5 em quase 2 pontos e subestima os com mais de 12,5 em 1,4 ponto. Para outro total, use `e.prob_acima(linha, mu, r)`.

Essas são frequências de uma liga inteira. Um jogo específico tem sua própria média, que depende dos dois times, do mando e do placar ao longo da partida.

## Limitações

- **Temporada única.** São só 2017/18 nas ligas, a Copa de 2018 e a Euro 2016. A média de uma liga muda de um ano para outro, e o conjunto aberto não tem temporadas mais novas.
- **Sem Brasileirão.** Nenhuma das sete competições do conjunto é sul-americana.
- **Um modelo por liga.** O ajuste trata todos os jogos de uma liga como vindos da mesma distribuição. Um modelo por partida, com ataque e defesa de cada time, explicaria parte da sobredispersão.
- **Registro de eventos.** Os escanteios são os eventos `Corner` anotados pela Wyscout. Conferimos as cinco ligas com os totais por jogo de uma segunda base pública de placares da mesma temporada e as médias diferem em no máximo 0,03 escanteio. Na final da Copa de 2018 o arquivo marca França 2 x 6 Croácia em escanteios, o mesmo número divulgado na época.

## Fonte dos dados e licença

Os escanteios vêm do *Soccer match event dataset* de Luca Pappalardo e Emanuele Massucco, publicado no [figshare](https://doi.org/10.6084/m9.figshare.c.4415000.v5) sob a licença [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) e descrito no artigo:

> Pappalardo, L., Cintia, P., Rossi, A. et al. [A public data set of spatio-temporal match events in soccer competitions](https://www.nature.com/articles/s41597-019-0247-7). *Scientific Data* 6, 236 (2019).

O arquivo `data/escanteios_por_jogo.csv` é uma obra derivada. Dos eventos e das partidas originais ficaram só identificador, data, nomes dos times e contagem de escanteios. Ele segue sob CC BY 4.0, com crédito aos autores acima. O código (`escanteios.py`, `scripts/`, `tests/`, notebook) está sob a licença MIT, no arquivo `LICENSE`.

Para a regra do escanteio e outras estatísticas do lance, veja [escanteios: regra e estatísticas](https://nucleusexecutorwinch.github.io/api-futebol-gratis/escanteios/?utm_source=github&utm_medium=readme&utm_campaign=nucleusexecutorwinch).

## FAQ

### Qual a média de escanteios por jogo?

Nas cinco grandes ligas europeias de 2017/18, 9,96 por jogo, somando mandante e visitante. A mediana foi 10. Entre as ligas a média foi de 9,45 (Bundesliga) a 10,31 (Serie A).

### Quantos escanteios o mandante tem em média?

5,53 por jogo nas cinco ligas, contra 4,43 do visitante. A Premier League teve a maior média do mandante, 5,75.

### Escanteios seguem uma distribuição de Poisson?

Quase. Na Premier League e em La Liga a Poisson basta. Na Serie A, na Bundesliga e com as ligas juntas a variância passa da média e a binomial negativa se ajusta melhor, principalmente nos jogos com poucos ou muitos escanteios.

### Qual a chance de um jogo ter mais de 9,5 escanteios?

Nas cinco ligas, 53,2% dos jogos tiveram 10 ou mais escanteios. A binomial negativa ajustada dá 52,8% e a Poisson 53,7%.

### Posso usar o CSV em outro projeto?

Pode, inclusive comercialmente, desde que dê crédito a Pappalardo et al. (2019) e indique a licença CC BY 4.0, como manda a licença da fonte.
