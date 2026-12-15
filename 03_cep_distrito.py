"""Tabela de correspondência CEP -> distrito a partir do CNEFE 2022 (IBGE).

Entrada aceita (o que chegar):
  (a) CSV agregado da Base dos Dados (tabela basedosdados.br_ibge_censo_2022.cadastro_enderecos),
      com as colunas cep, id_distrito, n_enderecos, filtrado para o município 3550308; ou
  (b) .zip do CNEFE baixado do IBGE, com CEP, COD_SETOR e COD_ESPECIE.

O id_distrito do IBGE tem 9 dígitos (7 do município + 2 do distrito). Os 2 últimos coincidem com o
código do distrito administrativo do GeoSampa (cd_distrito_municipal): conferido em 99,94% dos
27.299 setores censitários de 2022 por sobreposição espacial (passo 02). As diferenças são setores
de fronteira.

Para cada CEP fica o distrito com mais endereços e a proporção de endereços nesse distrito, que
mede a ambiguidade do CEP. No CSV agregado entram todos os tipos de endereço. No .zip, só os
domicílios particulares (COD_ESPECIE = 1).
Uso: python 03_cep_distrito.py <arquivo .csv ou .zip>"""
import os, sys, zipfile, pandas as pd
AQUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(AQUI, 'dados')
arq = sys.argv[1]

if arq.lower().endswith('.csv'):
    cn = pd.read_csv(arq, dtype=str)
    cn.columns = [c.strip().lower() for c in cn.columns]
    assert {'cep', 'id_distrito', 'n_enderecos'} <= set(cn.columns), cn.columns
    cn['cd_distrito_municipal'] = cn['id_distrito'].str.strip().str[-2:].astype(int).astype(str)
    assert cn['id_distrito'].str.startswith('3550308').all(), 'há distritos de fora do município'
    cn['n'] = pd.to_numeric(cn['n_enderecos'])
    cn = cn.rename(columns={'cep': 'CEP'})
    fonte = 'CSV agregado (Base dos Dados), todos os tipos de endereço'
else:
    z = zipfile.ZipFile(arq); nome = [n for n in z.namelist() if n.lower().endswith('.csv')][0]
    cols = ['CEP', 'COD_SETOR', 'COD_ESPECIE']
    cn = pd.read_csv(z.open(nome), sep=';', dtype=str, usecols=lambda c: c in cols, encoding='latin-1')
    cn = cn[cn['COD_ESPECIE'].str.strip() == '1']
    cn['cd_distrito_municipal'] = cn['COD_SETOR'].str.extract(r'^\d{7}(\d{2})')[0].astype(float).astype('Int64').astype(str)
    cn['n'] = 1
    fonte = '.zip do IBGE, domicílios particulares'

cn['CEP'] = cn['CEP'].astype(str).str.replace(r'\D', '', regex=True).str.zfill(8)
dist = pd.read_csv(os.path.join(D, 'setor2022_distrito.csv'), dtype=str)['cd_distrito_municipal'].unique()
fora = ~cn['cd_distrito_municipal'].isin(dist)
print('Fonte:', fonte, '| endereços:', int(cn['n'].sum()), '| com código de distrito fora dos 96:', int(cn.loc[fora, 'n'].sum()))
cn = cn[~fora]
t = cn.groupby(['CEP', 'cd_distrito_municipal'])['n'].sum().reset_index()
t['total'] = t.groupby('CEP')['n'].transform('sum')
t = t.sort_values('n', ascending=False).drop_duplicates('CEP')
t['prop_no_distrito'] = t['n'] / t['total']
t[['CEP', 'cd_distrito_municipal', 'total', 'prop_no_distrito']].rename(columns={'total': 'enderecos_cnefe'}) \
    .to_csv(os.path.join(D, 'cep_distrito_cnefe2022.csv'), index=False)
print('CEPs:', len(t), '| distritos:', t['cd_distrito_municipal'].nunique(),
      '| CEPs com 90% ou mais dos endereços num só distrito:', f"{(t.prop_no_distrito >= .9).mean():.1%}")
