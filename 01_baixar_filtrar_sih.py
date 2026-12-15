"""Baixa os arquivos RD (AIH reduzida) do SIH/SUS para SP, competências 2015-01 a 2025-12,
do FTP oficial do DATASUS, e guarda só as internações de residentes no município de São Paulo
(MUNIC_RES = 355030) com diagnóstico principal de dengue (A90, A91), chikungunya (A920),
zika (A928) ou leptospirose (A27). As competências de 2025 entram para capturar internações
de 2024 processadas com atraso; o recorte por ano usa a data de internação (DT_INTER).
Uso: python 01_baixar_filtrar_sih.py <pasta_bruto>"""
import sys, os, urllib.request, time
import pandas as pd
import pyreaddbc
import struct, numpy as np

# Leitor de DBF por posição fixa (mais rápido que dbfread para arquivos de 200 mil linhas)
def ler_dbf(path, cols):
    b = open(path, 'rb').read()
    n, hlen, rlen = struct.unpack('<IHH', b[4:12])
    campos, pos, off = {}, 32, 1
    while b[pos] != 0x0D:
        nome = b[pos:pos+11].split(b'\0')[0].decode('latin-1'); tam = b[pos+16]
        campos[nome] = (off, tam); off += tam; pos += 32
    arr = np.frombuffer(b, dtype='S%d' % rlen, count=n, offset=hlen)
    raw = arr.view(np.uint8).reshape(n, rlen)
    out = {}
    for c in cols:
        if c in campos:
            o, t = campos[c]
            out[c] = raw[:, o:o+t].copy().view('S%d' % t).ravel()
    df = pd.DataFrame({c: pd.Series(v).str.decode('latin-1').str.strip() for c, v in out.items()})
    return df[raw[:, 0] != ord('*')]

BRUTO = sys.argv[1]
AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, 'dados', 'sih_rd_msp_arboviroses_2015_2025.csv')
URL = 'ftp://ftp.datasus.gov.br/dissemin/publicos/SIHSUS/200801_/Dados/RDSP{:02d}{:02d}.dbc'
COLS = ['N_AIH', 'ANO_CMPT', 'MES_CMPT', 'MUNIC_RES', 'MUNIC_MOV', 'CEP', 'DIAG_PRINC', 'DT_INTER',
        'DT_SAIDA', 'DIAS_PERM', 'IDADE', 'COD_IDADE', 'SEXO', 'RACA_COR', 'NACIONAL', 'MORTE', 'CNES', 'IDENT']
PREF = ('A90', 'A91', 'A920', 'A928', 'A27')

partes = []
for ano in range(2015, 2026):
    for mes in range(1, 13):
        nome = 'RDSP{:02d}{:02d}.dbc'.format(ano % 100, mes)
        dest = os.path.join(BRUTO, nome)
        if not os.path.exists(dest):
            for t in range(4):
                try:
                    urllib.request.urlretrieve(URL.format(ano % 100, mes), dest + '.part')
                    os.replace(dest + '.part', dest)
                    break
                except Exception as e:
                    print('erro', nome, e, flush=True); time.sleep(20)
        dbf = dest[:-4] + '.dbf'
        pyreaddbc.dbc2dbf(dest, dbf)
        df = ler_dbf(dbf, COLS)
        os.remove(dbf)
        f = (df['MUNIC_RES'] == '355030') & \
            df['DIAG_PRINC'].str.startswith(PREF)
        sel = df[f].copy()
        partes.append(sel)
        print(nome, len(df), 'linhas;', len(sel), 'selecionadas', flush=True)

out = pd.concat(partes, ignore_index=True)
out.to_csv(SAIDA, index=False, encoding='utf-8')
print('FIM', len(out), 'linhas em', SAIDA)
