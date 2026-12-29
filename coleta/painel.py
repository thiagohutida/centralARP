"""Cruza os itens não adquiridos do PAD com os itens de atas e atualiza o painel.

O index.html atual serve de molde: só mudam os dados, as datas e a nota de
cobertura, de modo que ajustes de layout feitos na página são preservados.

Uso: python coleta/painel.py PAD.json ATAS.json index.html [--forcar]
"""
import json
import re
import sys
from collections import defaultdict
from datetime import date, timedelta

from familias import F, familia, grau, medidas

ORIGEM = {
    "compras": "Item da ARP (Compras.gov.br)",
    "pncp": "Item da ARP (PNCP)",
    "pncp_varias": "Item da compra (PNCP; a compra tem {atas} atas vigentes, confirmar em qual delas está o item)",
}
ORDEM = {"Alta": 0, "Média": 1, "Baixa": 2}
MAXIMO_POR_ITEM = 300  # os melhores pares de cada item do PAD, para a página abrir rápido no celular
QUEDA_MAXIMA = 0.4  # se algum total cair mais que isso de um dia para o outro, nada é alterado
PK = ["nr_convenio", "uf_convenente", "convenente", "descricao_item_pad", "situacao_aquisicao",
      "data_hora_leitura_pad", "qtd_pad_total", "qtd_pendente", "valor_unit_pad", "valor_total_pendente"]
AK = ["nr_controle_pncp", "link_ata_oficial", "orgao_gerenciador", "esfera_gerenciador", "uf_gerenciador",
      "vigencia_fim", "preco_homologado", "unidade_fornecimento", "adesao_pncp", "classificacao_condicoes_uso",
      "data_hora_consulta_arp", "descricao_item_arp", "nr_item_arp", "origem_descricao_item_arp"]
RK = ["catmat_pdm_atribuido", "dif_unitaria_ref", "dif_percentual_ref", "dif_total_ref", "grau_correspondencia"]


def cruza(pad, atas):
    por_familia = defaultdict(list)
    for i in atas["itens"]:
        f = familia(i["desc"])
        if f is not None and i["preco"] > 0:
            i["medidas"] = medidas(f, i["desc"])
            por_familia[f].append(i)
    pads, linhas, resumo = [], [], {"avaliados": 0, "convenios": {}}
    for c in pad["convenios"]:
        elegiveis = [i for i in c.get("itens", []) if i["tipo"] == "BEM" and i["executado"] == 0]
        achou = 0
        for it in elegiveis:
            texto = it["descricao_completa"]
            f = familia(texto)
            if f is None or not por_familia[f] or not it["unit"]:
                continue
            m = medidas(f, texto)
            pares = [(a, g) for a in por_familia[f] if (g := grau(f, m, a["medidas"], it["unit"], a["preco"]))]
            if not pares:
                continue
            pares.sort(key=lambda x: (ORDEM[x[1]], abs(1 - x[0]["preco"] / it["unit"])))
            del pares[MAXIMO_POR_ITEM:]
            achou += 1
            n = len(pads)
            pads.append({"nr_convenio": c["nr"], "uf_convenente": c["uf"], "convenente": c["convenente"],
                         "descricao_item_pad": texto, "situacao_aquisicao": "não adquirido",
                         "data_hora_leitura_pad": c["lido"], "qtd_pad_total": it["qtd"], "qtd_pendente": it["qtd"],
                         "valor_unit_pad": it["unit"], "valor_total_pendente": round(it["qtd"] * it["unit"], 2)})
            for a, g in pares:
                dif = round(it["unit"] - a["preco"], 2)
                if g == "Alta" and a["origem"] == "pncp_varias":
                    g = "Média"
                if a.get("catmat"):
                    cat = f"PDM {a['pdm']} ({a['nome_pdm']}) / CATMAT {a['catmat']}"
                else:
                    cat = F[f]["nome"]
                linhas.append((n, a["ata"], a["nr"], a, cat, dif, round(dif / it["unit"] * 100, 2),
                               round(dif * it["qtd"], 2), g))
        resumo["avaliados"] += len(elegiveis)
        resumo["convenios"][c["nr"]] = {"uf": c["uf"], "elegiveis": len(elegiveis), "com_ata": achou,
                                        "lido": "itens" in c}
    linhas.sort(key=lambda x: (x[0], x[3]["preco"], x[1], x[2]))
    return pads, linhas, resumo


def empacota(pads, linhas, atas):
    s, pos = [], {}

    def t(v):
        if v not in pos:
            pos[v] = len(s)
            s.append(v)
        return pos[v]

    def delta(v):
        return [b - a for a, b in zip([0] + v[:-1], v)]
    p = [[p[k] if j >= 6 else t(p[k]) for j, k in enumerate(PK)] for p in pads]
    a_idx, a_linhas = {}, []
    for x in linhas:
        k = (x[1], x[2])
        if k in a_idx:
            continue
        a_idx[k] = len(a_linhas)
        i, d = x[3], atas["atas"][x[1]]
        a_linhas.append([t(x[1]), t(d["orgao"]), t(d["esfera"]), t(d["uf"]), t(d["fim"]), i["preco"], t(i["un"]),
                         t("Permitida (PNCP)"), t("condições aparentes favoráveis"), t(atas["lido"]),
                         t(i["desc"]), t(i["nr"]), t(ORIGEM[i["origem"]].format(**i))])
    exibe = sorted(range(len(linhas)), key=lambda i: ORDEM[linhas[i][8]])
    return {"v": 2, "n": len(linhas), "pk": PK, "ps": [1] * 6 + [0] * 4, "p": p,
            "ak": AK, "as": [1] * 6 + [0] + [1] * 7, "a": a_linhas, "rk": RK, "rs": [1, 0, 0, 0, 1],
            "c": [delta([x[0] for x in linhas]), delta([a_idx[x[1], x[2]] for x in linhas]),
                  delta([t(x[4]) for x in linhas]), [x[5] for x in linhas], [x[6] for x in linhas],
                  [x[7] for x in linhas], delta([t(x[8]) for x in linhas])],
            "cd": [1, 1, 1, 0, 0, 0, 1], "od": delta(exibe), "ld": 1, "s": s}


def troca(html, padrao, novo):
    html, n = re.subn(padrao, lambda m: novo, html, flags=re.S)
    if n != 1:
        raise SystemExit(f"A página mudou e não encontrei o trecho: {padrao[:60]}")
    return html


def nota(resumo):
    cs = resumo["convenios"]
    com = sum(1 for c in cs.values() if c["com_ata"])
    lidos = sum(1 for c in cs.values() if c["lido"])
    sem = [(n, c) for n, c in cs.items() if c["lido"] and not c["com_ata"]]
    sem.sort(key=lambda x: (x[1]["elegiveis"] == 0, x[0]))
    linhas = []
    for n, c in sem[:25]:
        q = c["elegiveis"]
        if q:
            motivo = ("nenhuma ARP vigente elegível localizada nas fontes consultadas para "
                      + (f"os {q} itens elegíveis" if q > 1 else "o único item elegível") + " com Valor Executado = 0.")
        else:
            motivo = "não possui item elegível com Valor Executado = 0; ficou fora do escopo da busca."
        linhas.append(f"        <li><b>{n}/{c['uf']}</b> — {motivo}</li>\n")
    if len(sem) > 25:
        linhas.append(f"        <li>... e outros <b>{len(sem) - 25} convênios</b> extraídos sem ARP elegível localizada.</li>\n")
    itens_sem = resumo["avaliados"] - sum(c["com_ata"] for c in cs.values())
    titulo = f"<summary><span>Cobertura da carteira e convênios sem ARP sinalizada ({com} com ARP · {lidos} extraídos de {len(cs)})</span>"
    corpo = (f'<div class="note-body">\n      <p>Os indicadores acima consideram apenas os convênios já extraídos com ao menos '
             f"uma ARP sinalizada. Dos <b>{lidos} convênios</b> com PAD já lido no Acesso Livre ({len(cs)} na carteira oficial "
             f"vigente), <b>{com}</b> possuem ao menos uma ARP sinalizada e <b>{len(sem)}</b> não aparecem na relação:</p>\n"
             f"      <ul>\n{''.join(linhas)}      </ul>\n      <p>Há ainda <b>{itens_sem} itens</b> elegíveis com Valor "
             f"Executado = 0 (de {resumo['avaliados']} avaliados) para os quais nenhuma ARP elegível foi localizada nas fontes "
             "consultadas. A ausência de sinalização não impede a aquisição por licitação própria.</p>\n    </div>\n  </details>")
    return titulo, corpo


def confere(html, novo):
    """Barra a publicação quando os totais encolhem demais, sinal de coleta incompleta."""
    antigo = json.loads(re.search(r"const SNAPSHOT_PACK = (\{.*?\});?\n", html)[1])
    for nome, chave in (("itens do PAD", "p"), ("itens de atas", "a")):
        antes, depois = len(antigo[chave]), len(novo[chave])
        print(f"{nome}: {antes} antes, {depois} agora")
        if depois < antes * (1 - QUEDA_MAXIMA) and "--forcar" not in sys.argv:
            raise SystemExit(f"Queda anormal em {nome}; o painel atual foi mantido")


def main():
    pad, atas = (json.load(open(a, encoding="utf-8")) for a in sys.argv[1:3])
    pagina = sys.argv[3]
    html = open(pagina, encoding="utf-8").read()
    pads, linhas, resumo = cruza(pad, atas)
    pacote = empacota(pads, linhas, atas)
    confere(html, pacote)
    dia = date.fromisoformat(atas["lido"][:10])
    dados = json.dumps(pacote, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    titulo, corpo = nota(resumo)
    html = troca(html, r"const SNAPSHOT_PACK = \{[^\n]*\n", f"const SNAPSHOT_PACK = {dados};\n")
    html = troca(html, r"const REF_DATE = '[\d-]+'", f"const REF_DATE = '{dia}'")
    html = troca(html, r"const LIMITE_60 = '[\d-]+'", f"const LIMITE_60 = '{dia + timedelta(days=60)}'")
    html = troca(html, r"const TOTAL_CONVENIOS_PILOTO = \d+", f"const TOTAL_CONVENIOS_PILOTO = {len(resumo['convenios'])}")
    html = troca(html, r"const TOTAL_ITENS_ELEGIVEIS = \d+", f"const TOTAL_ITENS_ELEGIVEIS = {resumo['avaliados']}")
    html = troca(html, r"Atualizado em \d\d/\d\d/\d{4}(?=</p>)", f"Atualizado em {dia:%d/%m/%Y}")
    html = troca(html, r"<summary><span>Cobertura da carteira[^<]*</span>", titulo)
    html = troca(html, r'<div class="note-body">\n      <p>Os indicadores acima.*?</div>\n  </details>', corpo)
    with open(pagina, "w", encoding="utf-8") as f:
        f.write(html)
    graus = {g: sum(1 for x in linhas if x[8] == g) for g in ORDEM}
    print(f"{len(linhas)} oportunidades {graus}, {len(pads)} itens, {sum(1 for c in resumo['convenios'].values() if c['com_ata'])} convênios")


if __name__ == "__main__":
    main()
