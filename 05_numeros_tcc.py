"""Números usados no texto do TCC (v7): totais, Tabela 2, perfil demográfico por CRS, letalidade por ano
e contagem de inconsistências. Lê as saídas dos passos 01 e 04 e grava resultados/numeros_tcc.json
e resultados/numeros_tcc.txt.
Uso: python 05_numeros_tcc.py"""
import os, re, json
import numpy as np, pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(AQUI, 'dados'); R = os.path.join(AQUI, 'resultados')
ANOS = list(range(2015, 2025))
out = {}

sih = pd.read_csv(os.path.join(D, 'sih_rd_msp_arboviroses_2015_2025.csv'), dtype=str)
sih['ano'] = pd.to_numeric(sih['DT_INTER'].str[:4], errors='coerce')
sih['mes'] = pd.to_numeric(sih['DT_INTER'].str[4:6], errors='coerce')
sih['g'] = sih['DIAG_PRINC'].str[:4]
sih['obito'] = sih['MORTE'].str.strip() == '1'

# inconsistências e recortes, na ordem em que são aplicados
inc = {'registros_filtrados_2015_2025': len(sih)}
inc['aih_nao_tipo1'] = int((sih['IDENT'].str.strip() != '1').sum())
sih = sih[sih['IDENT'].str.strip() == '1']
inc['n_aih_duplicado'] = int(sih.duplicated('N_AIH').sum())
sih = sih.drop_duplicates('N_AIH')
inc['data_internacao_fora_2015_2024'] = int((~sih['ano'].isin(ANOS)).sum())
sih = sih[sih['ano'].isin(ANOS)]
di = pd.to_datetime(sih['DT_INTER'], format='%Y%m%d', errors='coerce')
ds = pd.to_datetime(sih['DT_SAIDA'], format='%Y%m%d', errors='coerce')
inc['data_invalida'] = int(di.isna().sum() + ds.isna().sum())
inc['saida_antes_da_internacao'] = int((ds < di).sum())
inc['sexo_ignorado'] = int((~sih['SEXO'].str.strip().isin(['1', '3'])).sum())
inc['idade_ausente'] = int(pd.to_numeric(sih['IDADE'], errors='coerce').isna().sum())
out['inconsistencias_todas_as_doencas'] = inc

# base estadual: soma de linhas dos arquivos RD lidos
# (SIH_LOG = caminho do log impresso pelo passo 01, que traz o número de linhas de cada arquivo)
if os.environ.get('SIH_LOG'):
    linhas = [l for l in open(os.environ['SIH_LOG'], encoding='utf-8', errors='ignore') if l.startswith('RDSP')]
    tot = {}
    for l in linhas:
        m = re.match(r'RDSP(\d\d)(\d\d)\.dbc (\d+) linhas', l)
        if m: tot[(int(m.group(1)), int(m.group(2)))] = int(m.group(3))
    out['aih_sp_competencias_2015_2025'] = sum(tot.values())
    out['arquivos_rd'] = len(tot)

# Tabela 2: internações e óbitos por doença, 2015-2024
grupos = {'Dengue': ('A90', 'A91'), 'Chikungunya e Zika': ('A920', 'A928'), 'Leptospirose': ('A27',)}
t2 = {}
for nome, pref in grupos.items():
    x = sih[sih['DIAG_PRINC'].str.startswith(pref)]
    t2[nome] = {'internacoes': len(x), 'obitos': int(x['obito'].sum())}
x = sih[sih['DIAG_PRINC'].str.startswith('A920')]; t2['so_chikungunya'] = {'internacoes': len(x), 'obitos': int(x['obito'].sum())}
x = sih[sih['DIAG_PRINC'].str.startswith('A928')]; t2['so_zika'] = {'internacoes': len(x), 'obitos': int(x['obito'].sum())}
out['tabela2'] = t2

den = sih[sih['DIAG_PRINC'].str.startswith(('A90', 'A91'))].copy()
out['dengue_internacoes'] = len(den)
out['dengue_obitos'] = int(den['obito'].sum())
out['dengue_letalidade_pct'] = round(den['obito'].mean() * 100, 2)
out['dengue_por_ano'] = den.groupby('ano').size().reindex(ANOS, fill_value=0).astype(int).to_dict()
out['dengue_obitos_por_ano'] = den.groupby('ano')['obito'].sum().reindex(ANOS, fill_value=0).astype(int).to_dict()
out['dengue_variacao_anual_pct'] = {a: round((out['dengue_por_ano'][a] / out['dengue_por_ano'][a - 1] - 1) * 100, 1)
                                    for a in ANOS[1:]}
let = den.groupby('ano')['obito'].mean() * 100
out['dengue_letalidade_por_ano_pct'] = let.round(2).to_dict()
outros = den[~den['ano'].isin([2015, 2024])]
out['dengue_letalidade_outros_anos_pct'] = round(outros['obito'].mean() * 100, 2)
mes = den.groupby('mes').size()
out['dengue_por_mes'] = mes.astype(int).to_dict()
out['dengue_prop_fev_mai_pct'] = round(mes.loc[[2, 3, 4, 5]].sum() / mes.sum() * 100, 1)
out['dengue_prop_dez_mar_pct'] = round(mes.loc[[12, 1, 2, 3]].sum() / mes.sum() * 100, 1)

idade = pd.to_numeric(den['IDADE'], errors='coerce'); cod = den['COD_IDADE'].str.strip()
den['idade_anos'] = np.where(cod == '4', idade, np.where(cod.isin(['0', '1', '2', '3']), 0, np.where(cod == '5', 100 + idade, np.nan)))
out['dengue_idade_media'] = round(float(den['idade_anos'].mean()), 1)
out['dengue_permanencia_media_dias'] = round(float(pd.to_numeric(den['DIAS_PERM'], errors='coerce').mean()), 2)
faixas = [(-1, 17, '17 anos ou menos'), (17, 24, '18-24'), (24, 34, '25-34'), (34, 44, '35-44'),
          (44, 54, '45-54'), (54, 64, '55-64'), (64, 200, '65 anos ou mais')]
def faixa(v):
    for a, b, n in faixas:
        if a < v <= b: return n
    return 'ignorada'
den['faixa'] = den['idade_anos'].apply(faixa)
den['sexo'] = den['SEXO'].str.strip().map({'1': 'homens', '3': 'mulheres'}).fillna('ignorado')
RACA = {'01': 'branca', '02': 'preta', '03': 'parda', '04': 'amarela', '05': 'indígena', '99': 'ignorada'}
den['raca'] = den['RACA_COR'].str.strip().str.zfill(2).map(RACA).fillna('ignorada')
den['nac'] = np.where(den['NACIONAL'].str.strip().isin(['010', '10']), 'brasileira', 'estrangeira')

# CRS de residência (do passo 04)
cd = pd.read_csv(os.path.join(R, 'internacoes_dengue_com_distrito.csv'), dtype=str)[['N_AIH', 'cd_distrito_municipal']]
dist = pd.read_csv(os.path.join(R, 'distritos_resultados.csv'), dtype=str)[['cd_distrito_municipal', 'crs_6']]
den = den.merge(cd, on='N_AIH', how='left').merge(dist, on='cd_distrito_municipal', how='left')
den['crs_6'] = den['crs_6'].fillna('SEM DISTRITO')

def perfil(x):
    p = {'internacoes': len(x), 'obitos': int(x['obito'].sum())}
    p['raca_pct'] = (x['raca'].value_counts(normalize=True) * 100).round(2).to_dict()
    p['nacionalidade_pct'] = (x['nac'].value_counts(normalize=True) * 100).round(2).to_dict()
    p['faixa_pct'] = (x['faixa'].value_counts(normalize=True) * 100).round(1).to_dict()
    p['piramide'] = x.groupby(['faixa', 'sexo']).size().unstack(fill_value=0).astype(int).to_dict(orient='index')
    p['por_ano'] = x.groupby('ano').size().reindex(ANOS, fill_value=0).astype(int).to_dict()
    return p
out['municipio'] = perfil(den)
out['crs'] = {c: perfil(den[den['crs_6'] == c]) for c in ['CENTRO', 'LESTE', 'NORTE', 'OESTE', 'SUDESTE', 'SUL']}
out['raca_ignorada_por_crs_pct'] = {c: v['raca_pct'].get('ignorada', 0) for c, v in out['crs'].items()}

def conv(o):
    if isinstance(o, dict): return {str(k): conv(v) for k, v in o.items()}
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o)
    return o
json.dump(conv(out), open(os.path.join(R, 'numeros_tcc.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(conv({k: v for k, v in out.items() if k not in ('crs', 'municipio')}), ensure_ascii=False, indent=1))
for c in ['municipio'] + list(out['crs']):
    p = out['municipio'] if c == 'municipio' else out['crs'][c]
    print('\n==', c, p['internacoes'], 'int.', p['obitos'], 'óbitos'); print(' raça', p['raca_pct']); print(' nac', p['nacionalidade_pct'])
    print(' faixa', p['faixa_pct']); print(' pirâmide', p['piramide']); print(' ano', p['por_ano'])
