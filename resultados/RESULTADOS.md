# Resultados da análise espacial (rodada de 15/12/2026)

Saídas de `04_analise_espacial.py`. Os números exatos estão nos CSV desta pasta e em `log_analise.txt`.

## Base

- **Internações por dengue (CID A90, A91) de residentes, com internação entre 2015 e 2024:** 10.206. Foram ligadas a um distrito pelo CEP 10.031, ou 98,3%. Ficaram 175 sem distrito.
- **Fonte da ligação:** os CEPs vêm do CNEFE 2022 do IBGE e cobrem 45.892 CEPs. Em 96,8% deles, 90% ou mais dos domicílios ficam num só distrito. Mesmo assim, 721 internações caíram em CEPs que se dividem entre distritos.
- **Óbitos hospitalares:** 168, com letalidade hospitalar de 1,67%.
- **Taxa média do município:** 8,8 internações por 100 mil habitantes por ano. O denominador é a população do Censo 2022 multiplicada por 10 anos.

## Tabela por CRS e ano (pode preencher a Tabela 3 do artigo)

| CRS | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | Total | Taxa/100 mil/ano |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Centro | 33 | 12 | 1 | 1 | 10 | 1 | 8 | 1 | 6 | 133 | 206 | 4,9 |
| Leste | 475 | 176 | 25 | 14 | 82 | 17 | 26 | 28 | 41 | 1.733 | 2.617 | 11,1 |
| Norte | 558 | 84 | 24 | 20 | 110 | 13 | 37 | 27 | 53 | 1.866 | 2.792 | 12,6 |
| Oeste | 90 | 17 | 4 | 4 | 16 | 3 | 4 | 12 | 14 | 377 | 541 | 5,0 |
| Sudeste | 393 | 141 | 23 | 19 | 62 | 9 | 13 | 17 | 29 | 1.150 | 1.856 | 7,0 |
| Sul | 404 | 129 | 17 | 17 | 70 | 15 | 18 | 27 | 32 | 1.290 | 2.019 | 7,5 |
| Total | 1.953 | 559 | 94 | 75 | 350 | 58 | 106 | 112 | 175 | 6.549 | 10.031 | 8,8 |

A Centro aqui são os 8 distritos da Subprefeitura Sé. Na camada atual do GeoSampa eles estão dentro da CRS Norte, que tem só 5 CRS. Os números saem do SIH baixado agora e podem não bater com os da base do Power BI usada no TCC.

## Concentração espacial

- **I de Moran global da taxa (2015–2024):** 0,46, com p = 0,001 (999 permutações). Há concentração espacial forte: distritos vizinhos têm taxas parecidas.
- **Ano a ano:** o I é significativo (p < 0,05) nos anos de epidemia ou de mais internações: 2015 (0,31), 2016 (0,42), 2019 (0,15), 2021 (0,16), 2023 (0,17) e 2024 (0,47). Não é significativo em 2017, 2018, 2020 e 2022, anos com menos de 120 internações.

LISA (p < 0,05):

- **Alto-Alto, 7 distritos:**
  - CRS Norte: Vila Maria, Vila Medeiros, Vila Guilherme e Jaçanã, que formam um bloco, além de Brasilândia.
  - CRS Leste: Guaianases e José Bonifácio.
- **Baixo-Baixo, 20 distritos:** formam um bloco contínuo no centro expandido e no sudoeste. Entre eles estão Pinheiros, Jardim Paulista, Itaim Bibi, Moema, Vila Mariana, Saúde, Butantã, Morumbi, Santo Amaro, Consolação e Bela Vista.
- **Baixo-Alto:** Tucuruvi, um distrito de taxa baixa cercado de vizinhos de taxa alta.

As maiores taxas suavizadas estão em Vila Medeiros (22,4), Jaçanã (22,2), Vila Maria (20,5) e Pari (18,3), todas por 100 mil por ano. As menores estão em Moema (1,7), Jardim Paulista (1,8) e Itaim Bibi (2,0).

O padrão concorda com Farias & Barrozo (2026), que acharam hotspots de internação nas periferias das zonas Norte, Sul e Leste. A diferença é que aqui a Sul não aparece como Alto-Alto.

## Perfis (K-means)

- **Variáveis:** taxa EB (em log), peso de 2024 no total do distrito, proporção de menores de 15 anos, proporção de 60 anos ou mais, proporção da população em setores de vulnerabilidade 5 ou 6.
- **Escolha de k:** pela maior silhueta, ficou k = 3 (silhueta de 0,237). Uma silhueta abaixo de 0,25 indica estrutura fraca. Os grupos servem para descrever tipos de distrito; não são grupos naturais bem separados, e o artigo deve dizer isso.

| Perfil | Distritos | Internações | Taxa EB média | Peso de 2024 | Menores de 15 | 60 anos ou mais | Pop. em vulnerabilidade 5–6 |
|---|---|---|---|---|---|---|---|
| 1 | 23 | 1.730 | 8,0 | 74% | 16% | 33% | 6% |
| 2 | 46 | 7.164 | 10,4 | 67% | 28% | 20% | 32% |
| 3 | 27 | 1.137 | 5,3 | 55% | 30% | 22% | 4% |

Leitura:
- **Perfil 2:** periferias de maior vulnerabilidade e mais crianças internadas. Tem a maior taxa e 71% das internações.
- **Perfil 1:** distritos de vulnerabilidade baixa onde as internações se concentraram em 2024 e em pessoas de 60 anos ou mais.
- **Perfil 3:** distritos de taxa baixa.

A correlação entre a taxa e a proporção da população em vulnerabilidade 5–6 é de 0,31.

## Cuidados para o texto

- A taxa usa a população de 2022 para os 10 anos. É uma aproximação, e o artigo deve declarar isso.
- O endereço é o de residência, não o local de infecção.
- O SIH só registra os casos internados.
- O arquivo `internacoes_dengue_com_distrito.csv` tem um registro por internação, com CEP, idade e sexo. São dados públicos e sem nome, mas é melhor não publicar esse arquivo no repositório do artigo. Publique os scripts e as tabelas agregadas.
