"""Explica, item a item, o que mudou no plano dos convênios em relação ao painel publicado.

Uso: python coleta/compara.py PAD.json index.html
"""
import json
import re
import sys
from collections import Counter, defaultdict


def chave(s):
    return re.sub(r"\W+", "", s.lower())


def situacao(p, convenios):
    c = convenios.get(p["nr_convenio"])
    if not c or "itens" not in c:
        return "convênio fora da carteira vigente"
    d, qtd, unit = chave(p["descricao_item_pad"]), p["qtd_pad_total"], p["valor_unit_pad"]
    bens = [i for i in c["itens"] if i["tipo"] == "BEM"]

    def mesmo_valor(i):
        return abs(i["qtd"] - qtd) < .01 and abs(i["unit"] - unit) < .02
    mesmos = [i for i in bens if chave(i["descricao_completa"])[:34] == d[:34] or chave(i["descricao"])[:34] == d[:34]]
    iguais = [i for i in mesmos if mesmo_valor(i)]
    if iguais:
        return "igual" if any(i["executado"] == 0 for i in iguais) else "já adquirido (tem valor executado)"
    if mesmos:
        return ("mudou a quantidade ou o valor" if any(i["executado"] == 0 for i in mesmos)
                else "mudou e já foi adquirido (tem valor executado)")
    if any(mesmo_valor(i) for i in bens):
        return "descrição reescrita, mesma quantidade e valor"
    return "não consta mais no plano"


def main():
    with open(sys.argv[1], encoding="utf-8") as f:
        pad = json.load(f)
    with open(sys.argv[2], encoding="utf-8") as f:
        P = json.loads(re.search(r"const SNAPSHOT_PACK = (\{.*?\});?\n", f.read())[1])
    convenios = {c["nr"]: c for c in pad["convenios"]}
    casos = defaultdict(list)
    for linha in P["p"]:
        p = {k: P["s"][v] if P["ps"][j] else v for j, (k, v) in enumerate(zip(P["pk"], linha))}
        casos[situacao(p, convenios)].append(p)
    print(f"Itens do painel publicado: {len(P['p'])}; convênios lidos agora: {len(convenios)}; sem leitura: {pad['falhas']}")
    for s, ps in sorted(casos.items(), key=lambda x: -len(x[1])):
        print(f"\n{s}: {len(ps)}")
        if s != "igual":
            print("  convênios:", Counter(p["nr_convenio"] for p in ps).most_common(10))
            for p in ps[:6]:
                print(f"  - {p['nr_convenio']} {p['descricao_item_pad'][:60]} ({p['qtd_pad_total']} x {p['valor_unit_pad']})")
    antes = {l[0] for l in P["p"]}
    novos = sorted(set(convenios) - {P["s"][i] for i in antes})
    print(f"\nConvênios vigentes que não apareciam no painel: {len(novos)}")


if __name__ == "__main__":
    main()
