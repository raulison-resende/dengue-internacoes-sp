# Internações por dengue no município de São Paulo, 2015–2024: análise espacial por distrito

Código e tabelas agregadas do artigo sobre a concentração espacial das internações por dengue de residentes no município de São Paulo, a partir do SIH/SUS.

## O que tem aqui

| Script | O que faz | Fonte |
|---|---|---|
| `00_baixar_cnefe_ibge.py` | Baixa o CNEFE 2022 do município (endereços com CEP e setor censitário) | IBGE |
| `01_baixar_filtrar_sih.py` | Baixa os arquivos RD-SP de jan/2015 a dez/2025 e mantém arboviroses e leptospirose de residentes (MUNIC_RES 355030) | DATASUS, SIH/SUS |
| `02_preparar_distritos.py` | Distritos, CRS, população 2022 e vulnerabilidade por distrito | GeoSampa (WFS) |
| `03_cep_distrito.py` | Tabela CEP → distrito pelo CNEFE | IBGE + passo 02 |
| `04_analise_espacial.py` | Taxas, I de Moran, LISA, K-means e tabela por CRS e ano | passos 01 a 03 |
| `05_numeros_tcc.py` | Números usados no texto (totais, inconsistências, tabelas) | passos 01 a 04 |
| `06_figuras_revista.py` | Mapas (taxa suavizada, LISA e perfis, com escala, norte e SIRGAS 2000 / UTM 23S) e série do Moran | passos 04 e 05 |

A pasta `painel_powerbi/` traz as fórmulas DAX e as consultas do Power Query do painel em Power BI (as faixas de CEP que definem as cinco macrorregiões), sem nenhum dado.

A pasta `resultados/` traz só tabelas agregadas por distrito, CRS e ano, além das figuras.

## Desenho

- **Unidade:** os 96 distritos do município, agrupados nas 6 Coordenadorias Regionais de Saúde (CRS). A CRS Centro corresponde aos 8 distritos da Subprefeitura Sé.
- **Medida:** taxa média anual de internação por 100 mil habitantes, 2015–2024, com população do Censo 2022, suavizada por Bayes empírico.
- **Concentração espacial:** I de Moran global e LISA, contiguidade com tolerância de 20 m, 999 permutações, semente 42.
- **Perfis:** K-means com variáveis padronizadas, k de 2 a 8 avaliado pela silhueta, semente fixa. Os perfis são descritivos.
- As competências de 2025 entram para captar internações de 2024 processadas com atraso; o ano é o da data de internação. Contam só as AIH do tipo 1.

## Como reproduzir

```
pip install -r requirements.txt
python 00_baixar_cnefe_ibge.py
python 01_baixar_filtrar_sih.py <pasta para os arquivos brutos do DATASUS, cerca de 2 GB>
python 02_preparar_distritos.py
python 03_cep_distrito.py
python 04_analise_espacial.py
python 05_numeros_tcc.py
python 06_figuras_revista.py
```

Testado com Python 3.12.

## Dados e privacidade

Todas as fontes são públicas. Os microdados do SIH/SUS não têm nome, mas trazem CEP, idade e sexo. Por isso, a tabela linha a linha das internações não é publicada: só tabelas agregadas.

## Licença

Código sob licença MIT. Tabelas e figuras sob CC BY 4.0.
