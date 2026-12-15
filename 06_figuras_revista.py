"""Figuras do artigo (mapas de taxa, LISA e perfis; série do Moran) a partir de resultados/.
Uso: python 06_figuras_revista.py (depois do 04_analise_espacial.py)"""
import sys, json, io
sys.stdout.reconfigure(encoding='utf-8')
import geopandas as gpd, pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import os
B = os.path.dirname(os.path.abspath(__file__)) + '/'
OUT = B + 'resultados/figuras_revista/'
plt.rcParams.update({'font.family': 'Arial', 'font.size': 9})
g = gpd.read_file(B + 'resultados/distritos_resultados.gpkg')
crs = g.assign(geometry=g.buffer(25)).dissolve('crs_6'); crs['geometry'] = crs.buffer(-25)
def fmt(x): return f'{x:.1f}'.replace('.', ',')
from matplotlib.patches import Rectangle
def escala_norte(ax):
    """escala gráfica de 10 km, seta de norte e sistema de referência (EPSG:31983, em metros)"""
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim(); w, h = x1 - x0, y1 - y0
    sx, sy, alt = x0 + 0.58 * w, y0 + 0.34 * h, 0.010 * h
    for k, cor in enumerate(['black', 'white']):
        ax.add_patch(Rectangle((sx + k * 5000, sy), 5000, alt, fc=cor, ec='black', lw=0.6, zorder=5))
    for d in (0, 5, 10):
        ax.text(sx + d * 1000, sy + 1.8 * alt, str(d), ha='center', va='bottom', fontsize=7)
    ax.text(sx + 10000 + 0.012 * w, sy + alt / 2, 'km', ha='left', va='center', fontsize=7)
    ax.text(sx, sy - 1.2 * alt, 'SIRGAS 2000 / UTM 23S\n(EPSG:31983)', ha='left', va='top', fontsize=6.5)
    ax.annotate('N', xy=(0.90, 0.97), xytext=(0.90, 0.88), xycoords='axes fraction', ha='center', va='center',
                fontsize=9, fontweight='bold', arrowprops=dict(facecolor='black', width=2.5, headwidth=8, headlength=8))
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
def base(ax):
    ax.set_axis_off()
    crs.boundary.plot(ax=ax, color='black', linewidth=1.1)
    for nome, r in crs.iterrows():
        pt = r.geometry.representative_point()
        ax.annotate(nome.title(), (pt.x, pt.y), ha='center', fontsize=8, fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.7))
    escala_norte(ax)
DPI = 600  # resolução de impressão: JPEG para o texto, TIFF sem perda para envio à revista
def salva(fig, nome):
    fig.savefig(OUT + nome, dpi=DPI, bbox_inches='tight', pil_kwargs={'quality': 95})
    fig.savefig(OUT + nome.rsplit('.', 1)[0] + '.tif', dpi=DPI, bbox_inches='tight',
                pil_kwargs={'compression': 'tiff_lzw'})
    plt.close(fig)

# Figura 1: série anual e Moran por ano
num = json.load(open(B + 'resultados/numeros_tcc.json', encoding='utf-8'))
mor = pd.read_csv(B + 'resultados/moran_global.csv'); mor = mor[mor.periodo != '2015-2024']
anos = [int(a) for a in mor.periodo]; inter = [num['dengue_por_ano'][str(a)] for a in anos]
fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.3, 4.6), sharex=True, gridspec_kw={'height_ratios': [1.4, 1]})
a1.bar(anos, inter, color='#8c2d04')
for x, y in zip(anos, inter): a1.text(x, y + 80, f'{y:,}'.replace(',', '.'), ha='center', fontsize=7.5)
a1.set_ylabel('Internações'); a1.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'{v:,.0f}'.replace(',', '.'))); a1.set_ylim(0, 7400); a1.spines[['top', 'right']].set_visible(False)
a1.set_title('(a) Internações por dengue de residentes, por ano de internação', loc='left', fontsize=9)
sig = mor.p_sim < 0.05
a2.plot(anos, mor.I, color='gray', linewidth=1)
a2.scatter(np.array(anos)[sig], mor.I[sig], color='black', zorder=3, label='p < 0,05')
a2.scatter(np.array(anos)[~sig], mor.I[~sig], facecolor='white', edgecolor='black', zorder=3, label='não significativo')
a2.axhline(0, color='gray', linewidth=0.6, linestyle=':')
a2.set_ylabel('I de Moran'); a2.set_xticks(anos); a2.spines[['top', 'right']].set_visible(False)
a2.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'{v:.1f}'.replace('.', ',')))
a2.set_title('(b) I de Moran global da taxa de internação por distrito, por ano', loc='left', fontsize=9)
a2.legend(frameon=False, fontsize=8, loc='upper left')
fig.tight_layout(); salva(fig, 'figura1_serie_moran.jpg')

# Figura 2: taxa EB por distrito (quintis)
q = np.quantile(g.taxa_eb_100mil_ano, [0, .2, .4, .6, .8, 1])
cores = ['#fee5d9', '#fcae91', '#fb6a4a', '#de2d26', '#a50f15']
cls = np.clip(np.searchsorted(q[1:-1], g.taxa_eb_100mil_ano, side='right'), 0, 4)
fig, ax = plt.subplots(figsize=(4.6, 6.2))
g.assign(c=[cores[i] for i in cls]).plot(ax=ax, color=g.assign(c=[cores[i] for i in cls]).c, edgecolor='#777', linewidth=0.3)
base(ax)
ax.legend(handles=[Patch(fc=cores[i], ec='#777', label=f'{fmt(q[i])} a {fmt(q[i+1])}') for i in range(5)],
          title='Internações por 100 mil\nhab./ano (quintis)', loc='lower right', fontsize=8, title_fontsize=8, frameon=False)
salva(fig, 'figura2_taxa_eb.jpg')

# Figura 3: LISA
cl = {'Alto-Alto': '#b2182b', 'Baixo-Baixo': '#2166ac', 'Baixo-Alto': '#92c5de', 'Alto-Baixo': '#f4a582', 'Não significativo': '#eeeeee'}
fig, ax = plt.subplots(figsize=(4.6, 6.2))
g.plot(ax=ax, color=g.lisa_classe.map(cl), edgecolor='#999', linewidth=0.3); base(ax)
n = g.lisa_classe.value_counts()
ax.legend(handles=[Patch(fc=cl[k], ec='#999', label=f'{k} ({n.get(k, 0)})') for k in cl if n.get(k, 0)],
          loc='lower right', fontsize=8, frameon=False, title='LISA (p < 0,05)', title_fontsize=8)
salva(fig, 'figura3_lisa.jpg')

# Figura 4: perfis
cp = {1: '#66c2a5', 2: '#fc8d62', 3: '#8da0cb'}
fig, ax = plt.subplots(figsize=(4.6, 6.2))
g.plot(ax=ax, color=g.perfil.map(cp), edgecolor='#777', linewidth=0.3); base(ax)
rot = {1: 'Perfil 1', 2: 'Perfil 2', 3: 'Perfil 3'}
ax.legend(handles=[Patch(fc=cp[k], ec='#777', label=f'{rot[k]} ({(g.perfil == k).sum()} distritos)') for k in cp],
          loc='lower right', fontsize=8, frameon=False)
salva(fig, 'figura4_perfis.jpg')

# óbitos e letalidade por CRS (para a tabela)
t = g.groupby('crs_6')[['internacoes', 'obitos_hosp', 'pop_2022']].sum()
t['let'] = 100 * t.obitos_hosp / t.internacoes
print(t.round(2)); print('total', t.sum().to_dict())
