"""Lê, na consulta pública (Acesso Livre) do Transferegov, o relatório
"Itens de Despesas (PAD)" de cada convênio vigente da SENAPPEN.

A lista de convênios e as descrições completas dos itens vêm dos arquivos
abertos do Transferegov; o relatório é a única fonte pública do "Valor Executado".

Uso: python coleta/pad.py SAIDA.json [--limite N]
"""
import csv, io, json, os, re, sys, time, urllib.request, zipfile
from datetime import datetime, timedelta, timezone

BASE = "https://api-publica.transferegov.gestao.gov.br/downloads/dadosgov/siconv_%s.zip"
SITE = "https://discricionarias.transferegov.sistema.gov.br/voluntarias"
VISITANTE = "&Usr=guest&Pwd=guest"  # acesso público divulgado em gov.br/transferegov (Acesso Livre)
UGS_SENAPPEN = {"200324", "200326", "200327", "200456"}
BRT = timezone(timedelta(hours=-3))
CACHE = os.environ.get("CACHE_DIR", "/tmp/transferegov")


def baixa(nome):
    os.makedirs(CACHE, exist_ok=True)
    destino = os.path.join(CACHE, nome + ".zip")
    if os.path.exists(destino) and time.time() - os.path.getmtime(destino) < 12 * 3600:
        return destino
    for tentativa in range(5):
        try:
            with urllib.request.urlopen(BASE % nome, timeout=300) as r, open(destino + ".p", "wb") as f:
                while bloco := r.read(1 << 20):
                    f.write(bloco)
            zipfile.ZipFile(destino + ".p").testzip()
            os.replace(destino + ".p", destino)
            return destino
        except Exception as e:
            print(f"{nome}: tentativa {tentativa + 1} falhou ({e})", flush=True)
            time.sleep(20 * (tentativa + 1))
    raise SystemExit(f"Não consegui baixar {nome}")


def linhas(nome):
    z = zipfile.ZipFile(baixa(nome))
    with z.open(z.namelist()[0]) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, "utf-8-sig", errors="replace"), delimiter=";")


def data(v):
    try:
        return datetime.strptime(v, "%d/%m/%Y").date()
    except ValueError:
        return None


def num(v):
    v = v.replace("R$", "").replace("\xa0", " ").strip()
    if "," in v:
        v = v.replace(".", "").replace(",", ".")
    return float(v or 0)


def carteira():
    hoje = datetime.now(BRT).date()
    conv = {}
    for r in linhas("convenio"):
        fim = data(r["DIA_FIM_VIGENC_CONV"])
        if (r["UG_EMITENTE"] in UGS_SENAPPEN and r["INSTRUMENTO_ATIVO"] == "SIM"
                and data(r["DIA_ASSIN_CONV"]) and fim and fim >= hoje):
            conv[r["ID_PROPOSTA"]] = {"nr": r["NR_CONVENIO"], "fim": str(fim), "situacao": r["SIT_CONVENIO"]}
    for r in linhas("proposta"):
        c = conv.get(r["ID_PROPOSTA"])
        if c is not None:
            if r["MODALIDADE"] != "CONVENIO" or r["COD_ORGAO"] != "30000":
                del conv[r["ID_PROPOSTA"]]
            else:
                c.update(uf=r["UF_PROPONENTE"], convenente=r["NM_PROPONENTE"], objeto=r["OBJETO_PROPOSTA"])
    for c in conv.values():
        c["descricoes"] = []
    for r in linhas("plano_aplicacao_detalhado"):
        c = conv.get(r["ID_PROPOSTA"])
        if c is not None:
            c["descricoes"].append([r["DESCRICAO_ITEM"], num(r["QTD_ITEM"]), num(r["VALOR_UNITARIO_ITEM"]),
                                    r["TIPO_DESPESA_ITEM"]])
    return [c for c in conv.values() if "uf" in c]


def chave(s):
    return re.sub(r"\W+", "", s.lower())[:26]


def completa(item, descricoes):
    """O relatório corta a descrição em 40 letras; recupera o texto inteiro no arquivo aberto."""
    k = chave(item["descricao"])
    cands = [d for d in descricoes if chave(d[0]).startswith(k[:20]) or k.startswith(chave(d[0]))]
    cands.sort(key=lambda d: (abs(d[1] - item["qtd"]) > .01) + (abs(d[2] - item["unit"]) > .02))
    return " ".join(cands[0][0].split()) if cands else item["descricao"]


def abre(pg):
    def pronto():
        pg.wait_for_function("document.title.includes('Acesso Livre')", timeout=90000)
    pg.goto(SITE + "/ForwardAction.do?modulo=Principal&path=/MostraPrincipalConsultarConvenio.do" + VISITANTE, timeout=90000)
    pronto()
    return pronto


def relatorio(pg, nr, pronto):
    pg.goto(f"{SITE}/ConsultarProposta/ResultadoDaConsultaDeConvenioSelecionarConvenio.do?sequencialConvenio={nr}{VISITANTE}", timeout=90000)
    pronto()
    pg.goto(SITE + "/ForwardAction.do?modulo=&path=_gerencial/RelatorioItensDespesasPAD/relatorioItensDespesasPAD.jsf", timeout=90000)
    pronto()
    pg.fill('[id="formRelatorioItensDespesasPAD:idInstrumento"]', nr)
    pg.click('input[value="Gerar Relatório"]', no_wait_after=True, timeout=90000)
    pg.wait_for_function("n => document.body && /Gerado dia/.test(document.body.innerText) && document.body.innerText.includes(n)"
                         " && /Total Geral/.test(document.body.innerText)", arg=nr, timeout=90000)
    linhas_ = pg.evaluate("""() => [...document.querySelectorAll('tr')].map(t => [...t.cells].map(c => c.innerText.trim()))
                             .filter(c => c.length === 9 && /^R\\$/.test(c[5]))""")
    itens = []
    for t, d, nat, un, q, u, prev, ex, saldo in linhas_:
        itens.append({"tipo": t, "descricao": d, "natureza": nat, "un": un, "qtd": num(q), "unit": num(u),
                      "previsto": num(prev), "executado": num(ex)})
    return itens


def main():
    from playwright.sync_api import sync_playwright
    saida = sys.argv[1]
    cs = carteira()
    cs.sort(key=lambda c: c["nr"])
    print(len(cs), "convênios vigentes", flush=True)
    if "--limite" in sys.argv:
        cs = cs[:int(sys.argv[sys.argv.index("--limite") + 1])]
    falhas = []
    with sync_playwright() as p:
        px = os.environ.get("HTTPS_PROXY")
        nav = p.chromium.launch(channel="chrome", args=["--no-sandbox"], proxy={"server": px} if px else None)
        pg = None
        for i, c in enumerate(cs):
            for tentativa in range(4):
                try:
                    if pg is None:
                        pg = nav.new_context().new_page()
                        pronto = abre(pg)
                    c["itens"] = relatorio(pg, c["nr"], pronto)
                    c["lido"] = datetime.now(BRT).strftime("%Y-%m-%d %H:%M:%S BRT")
                    break
                except Exception as e:
                    print(c["nr"], "tentativa", tentativa + 1, str(e).splitlines()[0][:120], flush=True)
                    if pg:
                        pg.context.close()
                        pg = None
                    time.sleep(10 * (tentativa + 1))
            else:
                falhas.append(c["nr"])
            for it in c.get("itens", []):
                it["descricao_completa"] = completa(it, c["descricoes"])
            c.pop("descricoes")
            if i % 20 == 0:
                print(i, c["nr"], len(c.get("itens", [])), flush=True)
            time.sleep(1)
        nav.close()
    json.dump({"convenios": cs, "falhas": falhas}, open(saida, "w"), ensure_ascii=False, indent=0)
    print("falhas:", falhas)
    if len(falhas) > 0.05 * len(cs):
        raise SystemExit("Falhas demais; o painel atual será mantido")


if __name__ == "__main__":
    main()
