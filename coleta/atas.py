"""Atualiza a lista de itens de atas vigentes que permitem adesão.

Fontes: PNCP (todas as atas, com vigência e adesão) e Compras.gov.br (itens
registrados em cada ata). O estado fica em uma pasta que é reaproveitada no
dia seguinte: a primeira execução lê a base inteira e as seguintes só o que mudou.

Uso: python coleta/atas.py PASTA_DO_ESTADO SAIDA.json
"""
import gzip
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from familias import PDMS, familia

INICIO_DA_VOLTA = date(2025, 6, 1)  # quase nenhuma ata sem alteração desde antes disso ainda vale
PRAZO_DA_VOLTA = 100 * 60
BRT = timezone(timedelta(hours=-3))
PNCP = "https://pncp.gov.br/api"
COMPRAS = "https://dadosabertos.compras.gov.br/modulo-arp/2_consultarARPItem"
# "N" são entidades nacionais, como conselhos profissionais; municipais ficam fora
ESFERAS = {"F": "federal", "E": "estadual", "D": "distrital", "N": "federal"}
VERSAO = 3


class Ritmo:
    """Quando o servidor pede para ir mais devagar (429), todas as consultas esperam juntas."""

    def __init__(self):
        self.trava, self.ate, self.seguidos = threading.Lock(), 0, 0

    def espera(self):
        while (falta := self.ate - time.time()) > 0:
            time.sleep(falta)

    def reduz(self, pedido):
        with self.trava:
            if time.time() < self.ate:
                return
            self.seguidos += 1
            pausa = max(int(pedido) if (pedido or "").isdigit() else 0, min(30 * 2 ** (self.seguidos - 1), 600))
            self.ate = time.time() + pausa
            print(f"  limite de consultas atingido; pausa de {pausa} s", flush=True)

    def normal(self):
        if time.time() > self.ate:
            self.seguidos = 0


RITMO = {"pncp.gov.br": Ritmo(), "dadosabertos.compras.gov.br": Ritmo()}


def pega(url, tentativas=9, espera=4, tempo=180):
    ritmo, erro, t, limites = RITMO[url.split("/")[2]], None, 0, 0
    while t < tentativas and limites < 40:
        ritmo.espera()
        try:
            with urllib.request.urlopen(url, timeout=tempo) as r:
                corpo = r.read()
                ritmo.normal()
                if r.status == 204:
                    return None
                # Sob carga o PNCP devolve 200 com corpo vazio: é falha, não ausência de dados
                return json.loads(corpo)
        except urllib.error.HTTPError as e:
            if e.code in (404, 204):
                return None
            erro = e
            if e.code == 429:
                limites += 1
                ritmo.reduz(e.headers.get("Retry-After"))
                continue
        except Exception as e:
            erro = e
        t += 1
        time.sleep(espera * t)
    raise RuntimeError(f"{url}: {erro}")


def abre(caminho, padrao):
    if not os.path.exists(caminho):
        return padrao
    with gzip.open(caminho, "rt", encoding="utf-8") as f:
        return json.load(f)


def salva(caminho, dado):
    with gzip.open(caminho + ".p", "wt", encoding="utf-8", compresslevel=6) as f:
        json.dump(dado, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(caminho + ".p", caminho)


def do_dia(dia):
    """Atas incluídas ou alteradas em um dia. Dias inteiros têm poucas páginas; a consulta geral de
    vigentes, com quase mil páginas, derruba o PNCP nas últimas."""
    url = f"{PNCP}/consulta/v1/atas/atualizacao?dataInicial={dia:%Y%m%d}&dataFinal={dia:%Y%m%d}&tamanhoPagina=500&pagina="
    p1 = pega(url + "1")
    if not p1:
        return []
    regs = p1["data"]
    for n in range(2, p1["totalPaginas"] + 1):
        regs += (pega(url + str(n)) or {"data": []})["data"]
    # O total oscila um pouco quando uma ata muda durante a leitura
    if len(regs) < p1["totalRegistros"] * .99 - 1:
        raise RuntimeError(f"PNCP, {dia}: {len(regs)} registros de {p1['totalRegistros']}")
    return regs


def aplica(atas, registros):
    """Guarda só as atas que permitem adesão; devolve as compras mexidas."""
    mexidas = set()
    for x in registros:
        nr = x["numeroControlePNCPAta"]
        mexidas.add(x["numeroControlePNCPCompra"])
        if x.get("possibilidadeAdesao") is True and not x.get("cancelado"):
            atas[nr] = [x["numeroControlePNCPCompra"], (x.get("vigenciaInicio") or "")[:10],
                        (x.get("vigenciaFim") or "")[:10], x["cnpjOrgao"], x.get("codigoUnidadeOrgao") or "",
                        x.get("nomeUnidadeOrgao") or x.get("nomeOrgao") or ""]
        else:
            atas.pop(nr, None)
    return mexidas


def le_dias(est, dias, grava, prazo=None):
    """Aplica os dias na ordem dada e devolve quantos foram lidos sem falha desde o começo."""
    lidos = 0
    with ThreadPoolExecutor(3) as ex:
        for i in range(0, len(dias), 6):
            if prazo and time.time() > prazo:
                break
            bloco = dias[i:i + 6]
            for dia, tarefa in [(d, ex.submit(do_dia, d)) for d in bloco]:
                regs = tarefa.result()
                mexidas = aplica(est["atas"], regs)
                if not prazo:  # na volta no tempo os itens já guardados continuam valendo
                    est["mexidas"] = sorted(set(est.get("mexidas", [])) | mexidas)
                lidos += 1
            grava(dias[lidos - 1])
            print(f"  PNCP: lido {bloco[0]} a {bloco[-1]}", flush=True)
    return lidos


def atualiza_atas(est, hoje, grava):
    """Todo dia lê o que mudou. Na primeira vez também volta no tempo, dia a dia, até cobrir as atas
    que ainda valem; essa volta tem prazo por execução e continua no dia seguinte."""
    ate = est.setdefault("lido_ate", str(hoje))
    ini = datetime.strptime(ate, "%Y-%m-%d").date() - timedelta(days=2)
    novos = [ini + timedelta(days=i) for i in range((hoje - ini).days + 1)]

    def avanca(dia):
        est["lido_ate"] = str(dia)
        grava()
    le_dias(est, novos, avanca)

    def recua(dia):
        est["volta"] = str(dia)
        grava()
    volta = datetime.strptime(est.setdefault("volta", str(ini)), "%Y-%m-%d").date()
    dias = [volta - timedelta(days=i) for i in range(1, (volta - INICIO_DA_VOLTA).days + 1)]
    if dias:
        print(f"PNCP: volta no tempo, de {dias[0]} até {INICIO_DA_VOLTA}", flush=True)
        try:
            n = le_dias(est, dias, recua, time.time() + PRAZO_DA_VOLTA)
            print(f"  faltam {len(dias) - n} dias", flush=True)
        except RuntimeError as e:
            print(f"  volta interrompida, continua na próxima execução ({e})", flush=True)
    for c in est.pop("mexidas", []):
        est["compras"].pop(c, None)
    for nr in [n for n, a in est["atas"].items() if a[2] < str(hoje)]:
        del est["atas"][nr]


def em_paralelo(funcao, chaves, trabalhadores, rotulo):
    """Falhas isoladas não derrubam a coleta, mas são contadas."""
    chaves, saida, falhas = list(chaves), {}, 0

    def tenta(k):
        try:
            return k, funcao(k), None
        except Exception as e:
            return k, None, e
    with ThreadPoolExecutor(trabalhadores) as ex:
        for i, (k, v, e) in enumerate(ex.map(tenta, chaves), 1):
            if e:
                falhas += 1
                if falhas <= 5:
                    print(f"  {rotulo}: {e}", flush=True)
            else:
                saida[k] = v
            if i % 2000 == 0:
                print(f"  {rotulo}: {i} de {len(chaves)}", flush=True)
    if falhas > max(10, len(chaves) * .02):
        raise SystemExit(f"{rotulo}: {falhas} falhas em {len(chaves)}; coleta interrompida")
    return saida


def partes(controle):
    m = re.match(r"(\d{14})-\d+-(\d+)/(\d{4})", controle)
    return m[1], m[3], int(m[2])


def itens_compras_gov(guardado, hoje, grava):
    """Itens registrados em ata no Compras.gov.br, por tipo de bem.

    A consulta é lenta. As atas do último ano são relidas todo dia; as mais antigas,
    que quase não mudam, uma vez por semana. Se uma consulta falha, vale a leitura anterior."""
    janelas = {"recente": (hoje - timedelta(days=364), hoje),
               "antiga": (hoje - timedelta(days=722), hoje - timedelta(days=357))}

    def vencida(pdm, nome):
        g = guardado.get(f"{pdm}|{nome}")
        idade = (hoje - datetime.strptime(g["dia"], "%Y-%m-%d").date()).days if g else 99
        return idade >= (1 if nome == "recente" else 5 + pdm % 3)

    def le(pdm, ini, fim, partir=3):
        url = (f"{COMPRAS}?tamanhoPagina=500&dataVigenciaInicialMin={ini}&dataVigenciaInicialMax={fim}"
               f"&codigoPdm={pdm}&pagina=")
        try:
            regs, p = [], 1
            while True:
                d = pega(url + str(p), tentativas=2 if partir else 5) or {}
                regs += d.get("resultado", [])
                if p >= d.get("totalPaginas", 0):
                    return regs
                p += 1
        except RuntimeError:
            if not partir:
                raise
            # Bens com muitos registros estouram o tempo do servidor; períodos menores passam
            meio = ini + (fim - ini) / 2
            return le(pdm, ini, meio, partir - 1) + le(pdm, meio + timedelta(days=1), fim, partir - 1)

    def consulta(chave):
        pdm, nome = chave.split("|")
        return [[r["numeroControlePncpAta"], r["numeroItem"], " ".join((r["descricaoItem"] or "").split())[:600],
                 r["valorUnitario"], str(r["codigoItem"]), r["codigoPdm"], r["nomePdm"], bool(r.get("itemExcluido"))]
                for r in le(pdm, *janelas[nome]) if r.get("numeroControlePncpAta") and r.get("valorUnitario")]
    validas = {f"{p}|{j}" for p in PDMS for j in janelas}
    for k in set(guardado) - validas:
        del guardado[k]
    pedir = [f"{p}|{j}" for j in janelas for p in PDMS if vencida(p, j)]
    print(f"Compras.gov.br: {len(pedir)} consultas", flush=True)
    for i in range(0, len(pedir), 30):
        for k, regs in em_paralelo(consulta, pedir[i:i + 30], 3, "Compras.gov.br").items():
            guardado[k] = {"dia": str(hoje), "regs": regs}
        grava()
        print(f"  {min(i + 30, len(pedir))} de {len(pedir)}", flush=True)
    faltam = validas - set(guardado)
    if len(faltam) > 10:
        raise SystemExit(f"Compras.gov.br: {len(faltam)} consultas sem nenhuma leitura; coleta interrompida")
    return [r for g in guardado.values() for r in g["regs"]]


def itens_da_compra(controle):
    cnpj, ano, seq = partes(controle)
    base = f"{PNCP}/pncp/v1/orgaos/{cnpj}/compras/{ano}/{seq}/itens"
    achados, p = [], 1
    while True:
        lote = pega(f"{base}?pagina={p}&tamanhoPagina=500", tempo=60) or []
        for i in lote:
            if i.get("materialOuServico") != "S" and i.get("temResultado") and familia(i["descricao"]) is not None:
                achados.append(i)
        if len(lote) < 500:
            break
        p += 1
    saida = []
    for i in achados:
        res = [r for r in pega(f"{base}/{i['numeroItem']}/resultados", tempo=60) or []
               if not r.get("dataCancelamento") and r.get("valorUnitarioHomologado")]
        if res:
            r = min(res, key=lambda r: r.get("ordemClassificacaoSrp") or 1)
            saida.append([str(i["numeroItem"]), " ".join(i["descricao"].split())[:600],
                          i.get("unidadeMedida") or "", r["valorUnitarioHomologado"]])
    return saida


def main():
    pasta, destino = sys.argv[1:3]
    os.makedirs(pasta, exist_ok=True)
    arq = os.path.join(pasta, "estado.json.gz")
    hoje = datetime.now(BRT).date()
    est = abre(arq, {})
    if est.get("versao") != VERSAO:  # relê a lista de atas, aproveitando o que não muda
        est = {"versao": VERSAO, "atas": est.get("atas", {}), "esferas": est.get("esferas", {}),
               "ufs": est.get("ufs", {}), "compras": est.get("compras", {}), "compras_gov": est.get("compras_gov", {})}
    atualiza_atas(est, hoje, lambda: salva(arq, est))
    salva(arq, est)
    atas = est["atas"]
    print(f"{len(atas)} atas vigentes que permitem adesão", flush=True)

    novos = {a[3] for a in atas.values()} - set(est["esferas"])
    est["esferas"].update(em_paralelo(
        lambda c: (pega(f"{PNCP}/pncp/v1/orgaos/{c}", tempo=60) or {}).get("esferaId") or "?", novos, 4, "Órgãos"))
    salva(arq, est)
    valem = {n: a for n, a in atas.items() if est["esferas"].get(a[3]) in ESFERAS and a[1] <= str(hoje)}
    print(f"{len(valem)} são de órgãos federais, estaduais ou distritais", flush=True)

    itens, com_compras = {}, set()
    for nr, n, desc, preco, catmat, pdm, nome_pdm, excluido in itens_compras_gov(
            est.setdefault("compras_gov", {}), hoje, lambda: salva(arq, est)):
        if nr in valem:
            com_compras.add(valem[nr][0])
            if not excluido and familia(desc) is not None:
                n = str(int(n)) if n.isdigit() else n
                itens[nr, n] = {"ata": nr, "nr": n, "desc": desc, "un": "", "preco": preco, "catmat": catmat,
                                "pdm": pdm, "nome_pdm": nome_pdm, "origem": "compras"}
    print(f"Compras.gov.br: {len(itens)} itens em {len({k[0] for k in itens})} atas", flush=True)

    ja_lidos = {(valem[nr][0], n) for nr, n in itens}
    por_compra = {}
    for nr, a in valem.items():
        por_compra.setdefault(a[0], []).append(nr)
    est["compras"] = {c: v for c, v in est["compras"].items() if c in por_compra}
    # As compras do Compras.gov.br ficam por último: já têm itens, e o PNCP só completa os que faltam
    faltam = sorted((c for c in por_compra if c not in est["compras"]), key=lambda c: c in com_compras)
    print(f"PNCP: ler itens de {len(faltam)} compras", flush=True)
    for i in range(0, len(faltam), 3000):
        est["compras"].update(em_paralelo(itens_da_compra, faltam[i:i + 3000], 4, "Itens de compras"))
        salva(arq, est)
        print(f"  {min(i + 3000, len(faltam))} de {len(faltam)}", flush=True)
    for c, nrs in por_compra.items():
        # O PNCP não diz em qual ata está cada item. Com várias atas na mesma compra, o item
        # aparece uma vez, com a ata que vence primeiro e o aviso para confirmar.
        nr = min(nrs, key=lambda n: (valem[n][2], n))
        for n, desc, un, preco in est["compras"].get(c) or []:
            if (c, n) in ja_lidos:
                continue
            itens[nr, n] = {"ata": nr, "nr": n, "desc": desc, "un": un, "preco": preco,
                            "origem": "pncp" if len(nrs) == 1 else "pncp_varias", "atas": len(nrs)}

    usadas = sorted({k[0] for k in itens})
    unidades = {f"{valem[n][3]}|{valem[n][4]}" for n in usadas} - set(est["ufs"])

    def uf(chave):
        cnpj, cod = chave.split("|")
        d = pega(f"{PNCP}/pncp/v1/orgaos/{cnpj}/unidades/{cod}", tempo=60) or {}
        return (((d.get("municipio") or {}).get("uf")) or {}).get("siglaUF") or ""
    est["ufs"].update(em_paralelo(uf, unidades, 4, "Unidades"))
    salva(arq, est)
    agora = datetime.now(BRT).strftime("%Y-%m-%d %H:%M:%S BRT")
    json.dump({"lido": agora, "itens": list(itens.values()), "atas": {
        n: {"orgao": valem[n][5], "esfera": ESFERAS[est["esferas"][valem[n][3]]],
            "uf": est["ufs"].get(f"{valem[n][3]}|{valem[n][4]}", ""), "fim": valem[n][2],
            "compra": valem[n][0]} for n in usadas}},
        open(destino, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"{len(itens)} itens em {len(usadas)} atas", flush=True)


if __name__ == "__main__":
    main()
