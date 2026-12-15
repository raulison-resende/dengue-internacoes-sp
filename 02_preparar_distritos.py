"""Monta a tabela dos 96 distritos do município de São Paulo com:
- CRS: pela camada atual do GeoSampa (5 CRS) e pela divisão de 6 CRS usada no TCC, em que a
  Centro corresponde aos 8 distritos da Subprefeitura Sé, hoje dentro da CRS Norte;
- população residente do Censo 2022 (soma dos setores censitários, camada densidade_demografica);
- índice de vulnerabilidade social por setor (escala 1 a 6 do GeoSampa): proporção da população
  em setores 5 ou 6 e média ponderada pela população.
Fontes: GeoSampa/WFS (Prefeitura de São Paulo), baixadas em 14/12/2026.
Uso: python 02_preparar_distritos.py"""
import os, geopandas as gpd, pandas as pd
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dados')
dist = gpd.read_file(os.path.join(D, 'geosampa_distrito_municipal.geojson'))
crs = gpd.read_file(os.path.join(D, 'geosampa_equipamento_saude_coordenadoria_regional.geojson'))
setor = gpd.read_file(os.path.join(D, 'geosampa_densidade_demografica.geojson'))

dist = dist[['cd_distrito_municipal', 'nm_distrito_municipal', 'sg_distrito_municipal',
             'cd_identificador_subprefeitura', 'qt_area_quilometro', 'geometry']].copy()
pt = dist.copy(); pt['geometry'] = dist.representative_point()
j = gpd.sjoin(pt, crs[['nm_coordenadoria_regional_saude', 'geometry']], predicate='within')
dist['crs_atual'] = dist.index.map(j['nm_coordenadoria_regional_saude'])
CENTRO = {'SE', 'REPUBLICA', 'BELA VISTA', 'CONSOLACAO', 'SANTA CECILIA', 'BOM RETIRO', 'LIBERDADE', 'CAMBUCI'}
dist['crs_6'] = dist['crs_atual'].where(~dist['nm_distrito_municipal'].isin(CENTRO), 'CENTRO')

sp = setor[['cd_original_setor_censitario', 'qt_populacao', 'cd_indice_vulnerabilidade_social', 'geometry']].copy()
sp['geometry'] = sp.representative_point()
s = gpd.sjoin(sp, dist[['cd_distrito_municipal', 'geometry']], predicate='within')
s[['cd_original_setor_censitario', 'cd_distrito_municipal']].to_csv(os.path.join(D, 'setor2022_distrito.csv'), index=False)
s['pop_ivs56'] = s['qt_populacao'].where(s['cd_indice_vulnerabilidade_social'] >= 5, 0)
s['pop_x_ivs'] = s['qt_populacao'] * s['cd_indice_vulnerabilidade_social']
s['pop_com_ivs'] = s['qt_populacao'].where(s['cd_indice_vulnerabilidade_social'].notna(), 0)
ag = s.groupby('cd_distrito_municipal')[['qt_populacao', 'pop_ivs56', 'pop_x_ivs', 'pop_com_ivs']].sum()
dist = dist.merge(ag, on='cd_distrito_municipal', how='left')
dist['pop_2022'] = dist.pop('qt_populacao')
dist['prop_pop_ivs_5_6'] = dist['pop_ivs56'] / dist['pop_com_ivs']
dist['ivs_medio'] = dist['pop_x_ivs'] / dist['pop_com_ivs']
dist = dist.drop(columns=['pop_ivs56', 'pop_x_ivs', 'pop_com_ivs'])
print('setores sem distrito:', len(sp) - len(s), '| população total:', int(dist.pop_2022.sum()))
print(dist.groupby('crs_6').agg(distritos=('cd_distrito_municipal', 'size'), pop=('pop_2022', 'sum')))
dist.to_file(os.path.join(D, 'distritos_base.gpkg'), driver='GPKG')
