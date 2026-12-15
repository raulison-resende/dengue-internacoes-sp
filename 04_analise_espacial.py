"""Análise espacial das internações por dengue de residentes no município de São Paulo, 2015-2024.

Entradas (pasta dados/):
  sih_rd_msp_arboviroses_2015_2025.csv  (passo 01, SIH/SUS RD)
  distritos_base.gpkg                    (passo 02, GeoSampa)
  cep_distrito_cnefe2022.csv             (passo 03, IBGE CNEFE 2022)

Passos:
  1. Internações por dengue (CID A90, A91) com data de internação entre 2015 e 2024, só AIH do
     tipo 1 (normal), para não contar duas vezes as AIH de continuação (tipo 5).
  2. CEP de residência -> distrito. Internações sem CEP localizado ficam fora e são contadas.
  3. Por distrito: internações no período, taxa média anual por 100 mil habitantes (população do
     Censo 2022 como denominador) e taxa suavizada por Bayes empírico global.
  4. I de Moran global da taxa (Moran_Rate com ajuste EB), vizinhança por contiguidade (tolerância de 20 m) padronizada por linha,
     999 permutações, semente fixa. Também ano a ano.
  5. LISA (Moran local da taxa EB), p < 0,05, quadrantes Alto-Alto, Baixo-Baixo, Alto-Baixo, Baixo-Alto.
  6. K-means para perfis dos distritos (não para hotspots), variáveis padronizadas, semente fixa,
     tabela de k = 2 a 8 contra silhueta, Calinski-Harabasz e Davies-Bouldin.
  7. Tabela de internações por CRS (6 CRS) e ano, que pode preencher a Tabela 3 do artigo.

Saída: pasta resultados/.
Uso: python 04_analise_espacial.py"""
import os
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from libpysal.weights import fuzzy_contiguity
from esda.moran import Moran, Moran_Rate, Moran_Local_Rate
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, calinski_harabasz_score, davies_bouldin_score

SEMENTE = 42
PERM = 999
ANOS = list(range(2015, 2025))
AQUI = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(AQUI, 'dados'); R = os.path.join(AQUI, 'resultados'); os.makedirs(R, exist_ok=True)
log = open(os.path.join(R, 'log_analise.txt'), 'w', encoding='utf-8')
def p(*a):
    s = ' '.join(str(x) for x in a); print(s); log.write(s + '\n')

# 1. internações
sih = pd.read_csv(os.path.join(D, 'sih_rd_msp_arboviroses_2015_2025.csv'), dtype=str)
p('Registros no arquivo filtrado (arboviroses e leptospirose, competências 2015-2025):', len(sih))
den = sih[sih['DIAG_PRINC'].str[:3].isin(['A90', 'A91'])].copy()
den['ano'] = pd.to_numeric(den['DT_INTER'].str[:4], errors='coerce')
p('Dengue, todas as AIH:', len(den))
den = den[den['IDENT'].str.strip() == '1']
p('Dengue, só AIH tipo 1:', len(den))
den = den.drop_duplicates('N_AIH')
p('Dengue, sem N_AIH repetido:', len(den))
den = den[den['ano'].isin(ANOS)]
p('Dengue, internação entre 2015 e 2024:', len(den))
den['obito'] = den['MORTE'].str.strip() == '1'

# 2. CEP -> distrito
cep = pd.read_csv(os.path.join(D, 'cep_distrito_cnefe2022.csv'), dtype={'CEP': str, 'cd_distrito_municipal': str})
den['CEP'] = den['CEP'].fillna('').str.replace(r'\D', '', regex=True).str.zfill(8)
den = den.merge(cep, on='CEP', how='left')
sem = den['cd_distrito_municipal'].isna()
p('Sem distrito pelo CEP:', int(sem.sum()), f'({sem.mean():.1%})')
p('Com distrito, CEP com menos de 90% dos domicílios no distrito atribuído:',
  int((den['prop_no_distrito'] < .9).sum()))
den.to_csv(os.path.join(R, 'internacoes_dengue_com_distrito.csv'), index=False)
loc = den[~sem].copy()

# 3. taxas por distrito
g = gpd.read_file(os.path.join(D, 'distritos_base.gpkg'))
g['cd_distrito_municipal'] = g['cd_distrito_municipal'].astype(str)
g = g.sort_values('cd_distrito_municipal').reset_index(drop=True)
cont = loc.groupby('cd_distrito_municipal').size()
g['internacoes'] = g['cd_distrito_municipal'].map(cont).fillna(0).astype(int)
g['obitos_hosp'] = g['cd_distrito_municipal'].map(loc.groupby('cd_distrito_municipal')['obito'].sum()).fillna(0).astype(int)
g['pessoa_ano'] = g['pop_2022'] * len(ANOS)
g['taxa_100mil_ano'] = g['internacoes'] / g['pessoa_ano'] * 1e5
taxa_global = g['internacoes'].sum() / g['pessoa_ano'].sum()
# Bayes empírico global (Marshall), por momentos
r = g['internacoes'] / g['pessoa_ano']; n = g['pessoa_ano']
s2 = (n * (r - taxa_global) ** 2).sum() / n.sum() - taxa_global / n.mean()
s2 = max(s2, 0)
peso = s2 / (s2 + taxa_global / n)
g['taxa_eb_100mil_ano'] = (peso * r + (1 - peso) * taxa_global) * 1e5
anual = loc.groupby(['cd_distrito_municipal', 'ano']).size().unstack(fill_value=0).reindex(columns=ANOS, fill_value=0)
for a in ANOS:
    g[f'int_{a}'] = g['cd_distrito_municipal'].map(anual[a]).fillna(0).astype(int)

# 4. Moran global
# Contiguidade com tolerância de 20 m: os polígonos do GeoSampa têm frestas finas entre distritos
# vizinhos, e a Queen estrita deixa distritos sem vizinho (ex.: Ponte Rasa).
w = fuzzy_contiguity(g, tolerance=0, buffering=True, buffer=20); w.transform = 'r'
p('Vizinhança (contiguidade, tolerância 20 m): ilhas', w.islands, '| média de vizinhos', round(w.mean_neighbors, 2))
np.random.seed(SEMENTE)
mr = Moran_Rate(g['internacoes'].values, g['pessoa_ano'].values, w, adjusted=True, permutations=PERM)
linhas = [{'periodo': '2015-2024', 'I': mr.I, 'E[I]': mr.EI, 'z_sim': mr.z_sim, 'p_sim': mr.p_sim}]
for a in ANOS:
    np.random.seed(SEMENTE)
    m = Moran_Rate(g[f'int_{a}'].values, g['pop_2022'].values, w, adjusted=True, permutations=PERM)
    linhas.append({'periodo': str(a), 'I': m.I, 'E[I]': m.EI, 'z_sim': m.z_sim, 'p_sim': m.p_sim,
                   'internacoes': int(g[f'int_{a}'].sum())})
moran = pd.DataFrame(linhas)
moran.to_csv(os.path.join(R, 'moran_global.csv'), index=False, float_format='%.4f')
p('\nI de Moran global (taxa EB):\n' + moran.round(4).to_string(index=False))

# 5. LISA
np.random.seed(SEMENTE)
lisa = Moran_Local_Rate(g['internacoes'].values, g['pessoa_ano'].values, w, adjusted=True,
                        permutations=PERM, seed=SEMENTE)
quad = {1: 'Alto-Alto', 2: 'Baixo-Alto', 3: 'Baixo-Baixo', 4: 'Alto-Baixo'}
g['lisa_I'] = lisa.Is; g['lisa_p'] = lisa.p_sim
g['lisa_classe'] = [quad[q] if pv < .05 else 'Não significativo' for q, pv in zip(lisa.q, lisa.p_sim)]
p('\nLISA (p < 0,05):\n' + g['lisa_classe'].value_counts().to_string())
p('Distritos Alto-Alto:', ', '.join(g.loc[g.lisa_classe == 'Alto-Alto', 'nm_distrito_municipal'].sort_values()))

# 6. K-means de perfis
idade = pd.to_numeric(loc['IDADE'], errors='coerce'); cod = loc['COD_IDADE'].str.strip()
loc['idade_anos'] = np.where(cod == '4', idade, np.where(cod.isin(['0', '1', '2', '3']), 0, np.where(cod == '5', 100 + idade, np.nan)))
gr = loc.groupby('cd_distrito_municipal')
perf = pd.DataFrame({
    'prop_menor_15': gr['idade_anos'].apply(lambda x: (x < 15).mean()),
    'prop_60_mais': gr['idade_anos'].apply(lambda x: (x >= 60).mean()),
    'prop_feminino': gr['SEXO'].apply(lambda x: (x.str.strip() == '3').mean()),
})
g = g.merge(perf, left_on='cd_distrito_municipal', right_index=True, how='left')
g['prop_2024'] = g['int_2024'] / g['internacoes'].replace(0, np.nan)
VARS = ['taxa_eb_100mil_ano', 'prop_2024', 'prop_menor_15', 'prop_60_mais', 'prop_pop_ivs_5_6']
X = g[VARS].copy()
X['taxa_eb_100mil_ano'] = np.log(X['taxa_eb_100mil_ano'])
falt = X.isna().any(axis=1)
p('\nK-means: distritos sem alguma variável (ficam fora):', int(falt.sum()))
Z = StandardScaler().fit_transform(X[~falt])
tab = []
for k in range(2, 9):
    km = KMeans(n_clusters=k, n_init=50, random_state=SEMENTE).fit(Z)
    tab.append({'k': k, 'silhueta': silhouette_score(Z, km.labels_), 'calinski_harabasz': calinski_harabasz_score(Z, km.labels_),
                'davies_bouldin': davies_bouldin_score(Z, km.labels_), 'inercia': km.inertia_,
                'menor_grupo': int(np.bincount(km.labels_).min())})
tab = pd.DataFrame(tab)
tab.to_csv(os.path.join(R, 'kmeans_k_silhueta.csv'), index=False, float_format='%.4f')
p('\nK-means, k contra silhueta:\n' + tab.round(3).to_string(index=False))
k_esc = int(tab.loc[tab['silhueta'].idxmax(), 'k'])
p('k escolhido (maior silhueta):', k_esc)
km = KMeans(n_clusters=k_esc, n_init=50, random_state=SEMENTE).fit(Z)
g['perfil'] = pd.Series(pd.NA, index=g.index, dtype='Int64')
g.loc[~falt, 'perfil'] = km.labels_ + 1
perfis = g[~falt].groupby('perfil').agg(distritos=('cd_distrito_municipal', 'size'),
    internacoes=('internacoes', 'sum'), pop_2022=('pop_2022', 'sum'),
    **{v: (v, 'mean') for v in VARS})
perfis.to_csv(os.path.join(R, 'kmeans_perfis.csv'), float_format='%.4f')
p('\nPerfis (médias por grupo):\n' + perfis.round(3).to_string())
p('\nCruzamento perfil x LISA:\n' + pd.crosstab(g['perfil'], g['lisa_classe']).to_string())

# 7. Tabela por CRS (6 CRS) e ano
t3 = loc.merge(g[['cd_distrito_municipal', 'crs_6']], on='cd_distrito_municipal') \
        .groupby(['crs_6', 'ano']).size().unstack(fill_value=0).reindex(columns=ANOS, fill_value=0)
t3['Total'] = t3.sum(axis=1); t3.loc['Total'] = t3.sum()
popc = g.groupby('crs_6')['pop_2022'].sum(); popc['Total'] = popc.sum()
t3['taxa_100mil_ano'] = t3['Total'] / (popc * len(ANOS)) * 1e5
t3.to_csv(os.path.join(R, 'tabela3_internacoes_crs_ano.csv'), float_format='%.1f')
p('\nInternações por dengue por CRS e ano (para a Tabela 3):\n' + t3.round(1).to_string())
p('Sem distrito pelo CEP (não entram na tabela):', int(sem.sum()))
p('Óbitos hospitalares (localizados):', int(loc['obito'].sum()), '| letalidade hospitalar:',
  f"{loc['obito'].mean():.2%}")

# saídas e mapas
g.drop(columns='geometry').to_csv(os.path.join(R, 'distritos_resultados.csv'), index=False, float_format='%.4f')
g.to_file(os.path.join(R, 'distritos_resultados.gpkg'), driver='GPKG')
cores = {'Alto-Alto': '#b2182b', 'Baixo-Baixo': '#2166ac', 'Alto-Baixo': '#f4a582', 'Baixo-Alto': '#92c5de', 'Não significativo': '#eeeeee'}
fig, ax = plt.subplots(1, 3, figsize=(18, 8))
faixa, lim = pd.qcut(g['taxa_eb_100mil_ano'], 5, labels=False, retbins=True)
paleta = plt.get_cmap('Reds')(np.linspace(.15, .95, 5))
g.plot(color=[paleta[i] for i in faixa], ax=ax[0], edgecolor='grey', linewidth=.3)
from matplotlib.patches import Patch
ax[0].legend(handles=[Patch(color=paleta[i], label=f'{lim[i]:.1f} a {lim[i+1]:.1f}') for i in range(5)],
             title='por 100 mil/ano (quintis)', loc='lower left', fontsize=8)
ax[0].set_title('Taxa de internação por dengue (Bayes empírico), 2015-2024')
g.plot(color=g['lisa_classe'].map(cores), ax=ax[1], edgecolor='grey', linewidth=.3)
from matplotlib.patches import Patch
ax[1].legend(handles=[Patch(color=c, label=l) for l, c in cores.items()], loc='lower left', fontsize=8)
ax[1].set_title('LISA da taxa EB (p < 0,05, 999 permutações)')
g.plot(column='perfil', categorical=True, cmap='Set2', legend=True, ax=ax[2], edgecolor='grey', linewidth=.3,
       missing_kwds={'color': 'white'}, legend_kwds={'title': 'perfil', 'loc': 'lower left', 'fontsize': 8})
ax[2].set_title(f'Perfis dos distritos (K-means, k = {k_esc})')
for a in ax: a.set_axis_off()
plt.tight_layout(); plt.savefig(os.path.join(R, 'mapas_taxa_lisa_perfis.png'), dpi=200)
p('\nArquivos em', R)
log.close()
