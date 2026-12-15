"""Baixa do IBGE o CNEFE do Censo 2022 (endereços com CEP e coordenadas) do município de São Paulo
(3550308). É a base usada para ligar o CEP de residência das internações a um distrito.
Tenta de novo a cada 10 minutos, por até 6 horas, porque o servidor do IBGE às vezes não responde.
Uso: python 00_baixar_cnefe_ibge.py <pasta_destino>"""
import sys, os, re, time, urllib.request
BASE = 'https://ftp.ibge.gov.br/Cadastro_Nacional_de_Enderecos_para_Fins_Estatisticos/Censo_Demografico_2022/Arquivos_CNEFE/'
DEST = sys.argv[1]

def listar(url):
    html = urllib.request.urlopen(url, timeout=60).read().decode('latin-1')
    return [h for h in re.findall(r'href="([^"?]+)"', html) if not h.startswith('/') and h != '../']

def achar(url, prof=0):
    for h in listar(url):
        u = url + h
        if '3550308' in h and h.lower().endswith('.zip'):
            return u
        if h.endswith('/') and prof < 4 and (prof == 0 and 'csv' in h.lower() or prof > 0 and re.search(r'munic|35|sp', h, re.I)):
            r = achar(u, prof + 1)
            if r:
                return r
    return None

fim = time.time() + 6 * 3600
while time.time() < fim:
    try:
        url = achar(BASE)
        print('arquivo:', url, flush=True)
        if url:
            alvo = os.path.join(DEST, url.rsplit('/', 1)[1])
            urllib.request.urlretrieve(url, alvo + '.part'); os.replace(alvo + '.part', alvo)
            print('FIM', alvo, flush=True); sys.exit(0)
        print('não achei o arquivo do município na árvore do IBGE', flush=True); sys.exit(2)
    except Exception as e:
        print(time.strftime('%H:%M'), 'IBGE sem resposta:', e, flush=True)
        time.sleep(600)
sys.exit(1)
