"""Tipos de bem que o painel sabe comparar, e a regra do grau de similaridade.

Cada família tem: nome, códigos PDM do catálogo federal, o que procurar no
começo da descrição e o que exclui (peças, acessórios e bens parecidos).
"""
import re
import unicodedata


def norm(s):
    s = unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9.,/%\"']+", " ", s)
    return " ".join(s.split())


PECA = r"\b(capa|suporte|controle remoto|pecas?|cabo|mochila|maleta|bateria|fonte|carregador|pelicula|refil|tinta|toner|cartucho|servicos? de instalacao|manutencao|locacao|servicos?|conserto|limpeza|kit de instalacao|motor|placa|adaptador|tomada|disjuntor|filtro|lampada|vidro|porta para|gas refrigerante|compressor|condensador|evaporador|disco para|esponja|tapete|painel|rack|base para|braco para|bandeja|teclado|mouse)\b"

F = [
    # nome, PDMs, procurar, excluir
    ("Aparelho de ar-condicionado", [13768], r"\b(ar condicionado|arcondicionado|condicionador(es)? de ar|split)\b", PECA + r"|veicul|automotiv|onibus|cortina de ar|defletor|difusor|helice|dreno|gabinete|chassi|caminh|van\b|sedan|pick ?up|suv"),
    ("Cadeira", [313, 331, 4083, 13678, 14303, 4079, 10981, 10982, 10983, 10984], r"\b(cadeiras?|poltronas?,? ?-? ?(tipo )?(giratoria|executiva|presidente|diretor|espaldar|escritorio|secretaria))\b", r"\b(rodas?|banho|higienica|longarina|odontologica|alimentacao|praia|dobravel|carro|plastica|evacuacao|obeso|hidraulica|cabeleireiro|escolar|universitaria|infantil|coleta|hemodialise|elevador|para mesa)\b|mesa|conjunto"),
    ("Poltrona", [10984, 4091, 18365], r"\bpoltronas?\b", r"\b(giratori|executiv|presidente|diretor|espaldar|escritorio|secretaria|base|prancheta para|aviao|carro|onibus|capa|hospitalar|hemodi|coleta|amament|acompanhante|odonto|massa)\w*"),
    ("Longarina", [16315], r"\blongarinas?\b", r"\b(estante|pallet|porta)\b"),
    ("Armário", [328, 309, 15290, 319, 3016, 15304], r"\b(armarios?|roupeiros?)\b", r"\b(rack|cozinha|aereo|vitrine|medicament|banheiro|parede|suspenso|cama|carregamento|embutid|planejad|sob medida|paes)\w*"),
    ("Arquivo de aço", [310, 14006, 376], r"\barquivos? (de|em|deslizante|vertical)?\s*(aco|metal|\d|vertical)|\barmario[ -/]*arquivo|\barquivos?,? (para )?pastas?", r"\b(caixa|morto|pasta arquivo)\b"),
    ("Mesa", [321, 342, 341, 345, 13596, 17955, 318], r"\b(mesas?|estac(ao|oes) de trabalho)\b", r"\b(cirurgic|maca|sinuca|pebolim|ping|tenis|som|audio|exame|ginecolog|refeitorio|refeicao|jantar|plastica|dobravel|escolar|infantil|bar|cabeceira|telefone|toalha|ventilador|microfone|scanner|digitalizadora|serra|esmeril|inox|professor|centro|auxiliar hospitalar|mayo|aluno|bebedouro|furadeira|passar|passadeira|tablet|computador|corte|costura|pc|desempeno|agitadora|luminaria|jogos?|xadrez|tupia|esquadria|operadora|controladora|calculadora|cadeirante|desktop|fisioterapia|tilt|interativa)\w*"),
    ("Gaveteiro", [336, 16454], r"\bgaveteiros?\b", r"\b(mesa|organizador|plastic|ferramenta|hospitalar)\w*"),
    ("Sofá", [12177], r"\bsofas?\b", r"\b(cama|capa|limpeza)\b"),
    ("Estante", [17201, 334, 218, 13563, 7099], r"\bestantes?\b", r"\b(partitura|anilha|musica|microfone|halter|som)\w*"),
    ("Computador de mesa", [6661, 6484], r"\b((micro)?computador(es)?|desktops?|workstations?|estac(ao|oes) de trabalho (computac|tipo|avanc)\w*|all in one)\b", r"\b(notebooks?|portati(l|eis)|mesa para|mesa de|cadeira|suporte|de bordo|bolsa|gabinete para|servidor|memoria para|placa|fonte|cabo|capa|manutencao|software|licenca|acessorio|caixa de som|interativ\w*)\b"),
    ("Notebook", [8435], r"\b(notebooks?|laptops?|ultrabooks?|computador(es)? portati(l|eis))\b", r"\b(suporte|cabo|mesa para|carregador para|fonte (para|de)|bateria para|capa para|case|mochila para|base para|memoria para|cooler|trava|hub|adaptador|carrinho|armario|tablet)\b"),
    ("Tablet", [19246], r"\btablets?\b", r"\b(capa|suporte|caneta|pelicula|carregador|comprimido|carrinho|armario)\b"),
    ("Monitor de computador", [6669], r"\bmonitor(es)?\b", r"\b(glicemia|glicos|cardiac|multiparam|press(ao|orico)|arterial|sinais vitais|paciente|suporte|braco|cabo|computador (completo|com)|microcomputador|desktop|fetal|bebe|esportivo|de transporte|ecg|oxim|interativo|gases|bis|frequencia|servico|audio|referencia|eletronico|torre)\w*"),
    ("Televisor", [12609], r"\b(televisor(es)?|televis(ao|oes)|smart ?tvs?|tv)\b", r"\b(suporte|antena|cabo|controle|painel|pedestal|rack|conversor|box|assinatura|servico|carrinho)\w*"),
    ("Projetor multimídia", [907], r"\bprojetor(es)?\b", r"\b(tela|suporte|lampada|cabo|refletor|led ip|slides|perfil|solar|sirene|acustico|som)\b"),
    ("Nobreak", [14302], r"\b(no ?-?breaks?|nobreaks?|fonte (de )?alimentacao ininterrupta)\b", r"\b(bateria|manutencao|computador|placa)\b"),
    ("Estabilizador", [7068], r"\bestabilizador(es)?( de (tensao|energia|voltagem))?\b", r"\b(camera|celular|vertical|quimic|espuma|solo|eletrica de fio)\w*"),
    ("Frigobar", [784], r"\bfrigobar(es)?\b", r"\b(armario|suporte)\b"),
    ("Geladeira / refrigerador", [13629, 785], r"\b(geladeiras?|refrigerador(es)?)\b", r"\b(vacina|imunobiolog|cientific|laborat|frigobar|industrial|comercial|expositor|termolabe|hemoderivad|agua|borracha|gaxeta|sangue|mortuari|farmac|camara|portas de vidro)\w*"),
    ("Bebedouro", [3492, 3489, 15695], r"\b(bebedouros?|gelagua|purificador(es)? de agua)\b", r"\b(filtro|refil|torneira|animal|aves|galao)\b"),
    ("Forno de micro-ondas", [1045], r"\b(micro ?ondas)\b", r"\b(prato|suporte|armario|terapia|radio|fisioter|enlace|antena|pipoca|digestao)\b"),
    ("Cafeteira", [1069], r"\bcafeteiras?\b", r"\b(filtro|jarra para|garrafa|capsulas? de)\b"),
    ("Fogão", [1041, 1070, 13792, 17704], r"\b(fogao|fogoes)\b", r"\b(mangueira|registro|queimador para|acendedor|limpa)\b"),
    ("Ventilador", [13857, 710, 688], r"\bventilador(es)?\b", r"\b(pulmonar|mecanic|computador|cooler|evaporador|helice|capacitor|transporte|eletronico de transporte|uti|led|mesa de som)\w*"),
    ("Headset / fone de ouvido", [7703], r"\b(head ?sets?|head ?phones?|fones? de ouvido|fones? ouvido|earphones?)\b", r"\b(espuma|adaptador|cabo|suporte|protetor)\b"),
    ("Microfone", [9732, 14534], r"\bmicrofones?\b", r"\b(cabo|suporte|pedestal|espuma|caixa|headset|fone|webcam|camera|receptor avulso|laser)\b"),
    ("Webcam", [14697], r"\b(web ?cams?|camera (de )?web)\b", r"\b(notebook|computador|monitor|suporte)\b"),
    ("Câmera fotográfica", [13849, 14570, 993], r"\b(camera|maquina)s? (fotografica|digital)s?\b|\bdslr\b", r"\b(webcam|seguranca|cftv|ip|dome|bolsa|bateria|cartao|tripe|lente para|vigilancia|video ?conferencia|documento)\b"),
    ("Scanner de documentos", [238], r"\bscanners?\b", r"\b(corporal|raio|raios|body|automotiv|bagagem|codigo|intraoral|vascular|impressora|multifuncional|ultrassom|rede|veicular|odontolog|3d|livro|laser)\w*"),
    ("Fragmentadora de papel", [292], r"\bfragmentador(a|as|es)?\b", r"\b(oleo|galho|osso|disco|residuo)\w*"),
    ("Switch de rede", [5522], r"\bswitch(es)?\b", r"\b(hdmi|kvm|pressao|nintendo|modulo|fonte|cabo|servico|matriz|licenca)\b"),
    ("HD externo", [17653], r"\b(hds?|disco rigido|ssd)\b.{0,25}\b(externo|removivel|portatil)\b", r"\b(case|capa|gaveta|leitor|computador|notebook)\b"),
    ("Filtro de linha", [7472], r"\bfiltros? (de )?linha\b", r"\b(combustivel|agua|ar comprimido|hidraulic|oleo)\w*"),
    ("Veículo de passeio", [3142], r"\b(automove(l|is)|veiculos?|viaturas?)\b.*\b(sedan|hatch|suv|passeio|portas)\b", r"\b(pick ?up|caminhonet|furgao|van|minivan|ambulancia|onibus|locacao|motociclet|servico|reboque|pecas?|pneus?|cela|blindad|seguro|escolar|tapete|caminhao)\w*"),
    ("Caminhonete / picape", [14415, 14419, 4370], r"\b(caminhonetes?|camionetes?|pick ?-?ups?)\b", r"\b(locacao|servico|pneus?|pecas?|capota|blindad|ambulancia|cela|furgao|cacamba para)\w*"),
    ("Furgão / van / ambulância", [2396, 14411, 14408, 9718], r"\b(furgao|furgoes|ambulancias?|vans?|micro ?onibus)\b", r"\b(locacao|servico|pneus?|pecas?|maca|cela|motociclet)\w*"),
    ("Fechadura digital", [18318, 18319, 7327], r"\bfechaduras?\b.*\b(digital|biometric|eletronica|eletromagnet)\w*", r"\b(cofre|armario|porta de vidro com|automotiv)\b"),
    ("Tupia", [13129], r"\btupias?\b", r"\b(fresas?|broca|mesa para|lamina)\b"),
    ("Moto esmeril", [9920, 16083], r"\bmoto ?-?esmeril\b", r"\b(rebolo|disco|suporte)\b"),
    ("Serra circular", [1107, 12035, 12034], r"\bserras? circular(es)?\b", r"\b(disco|lamina|hospitalar)\b"),
    ("Serra tico-tico", [12044, 12043], r"\btico ?-?tico\b", r"\b(lamina|jogo de serra)\b"),
    ("Serra fita", [16653, 12040], r"\bserras? (de )?fita\b", r"\b(lamina|carne|osso|acougue)\w*"),
    ("Compressor de ar", [5502, 6754], r"\bcompressor(es)? (de )?ar\b", r"\b(oleo|filtro|mangueira|odontolog|aquario|condicionado|medicinal|portatil digital|automotivo)\w*"),
    ("Furadeira de bancada", [1033, 7870, 7868], r"\bfuradeiras?\b.*\b(bancada|coluna|horizontal)\b", r"\b(broca|suporte|parafusadeira)\b"),
    ("Furadeira / parafusadeira", [10424, 7868], r"\b(furadeiras?|parafusadeiras?)\b", r"\b(bancada|coluna|horizontal|bit|soquete|broca avulsa|suporte|cirurgic|ossea|bateria para|carregador para)\w*"),
    ("Jogo de chaves", [14637, 14727, 13975, 14636], r"\b(jogos?|kits?|conjuntos?) (de )?chaves?\b", r"\b(eletrica|biela pneumatica|seletora)\b"),
    ("Jogo de brocas", [18615, 3879], r"\b(jogos?|kits?|conjuntos?) (de )?brocas?\b", r"\b(odontolog|esferica|cirurg|diamantada)\w*"),
    ("Serra copo", [12036], r"\bserras? ?-? ?copo\b", r"\b(suporte|haste avulsa)\b"),
    ("Pistola de pintura", [17364, 10793], r"\bpistolas? (de |para )?pintura\b", r"\b(copo avulso|bico para)\b"),
    ("Colchão", [19709], r"\bcolch(ao|oes)\b", r"\b(capa|casal|inflavel|pneumatic|caixa de ovo|hospitalar|berco|lencol|colchonete|box|magnetico|piramidal|bebe|infantil)\w*"),
    ("Roçadeira", [11766, 1461], r"\brocadeiras?\b", r"\b(trator|lamina|fio|hidraulica|articulad|oleo|carretel|arrasto|disco|peca)\w*"),
    ("Conjunto escolar", [17368, 4661], r"\b(conjuntos? (escolar(es)?|aluno|professor)|carteiras? escolar(es)?|cadeiras? universitarias?)\b", r"\b(lapis|mochila|lapiseira)\b"),
    ("Balança", [14489, 491, 14150], r"\bbalancas?\b", r"\b(rodoviaria|bebe|infantil|bioimpedancia|analitica|precisao|calibracao|gancho|pediatrica|corporal|antropometrica|veicul|animal|bovin)\w*"),
    ("Formão", [7733], r"\bform(ao|oes)\b", r"\bafiador\b"),
    ("Trena", [968, 16203], r"\btrenas?\b", r"\bfita avulsa\b"),
]
F = [{"id": i, "nome": n, "pdm": p, "sim": re.compile(s), "nao": re.compile(x)} for i, (n, p, s, x) in enumerate(F)]
PDMS = sorted({c for f in F for c in f["pdm"]})
PREFIXO = re.compile(r"^(\W|\d|lote|item|itens|meta|etapa|grupo|cota|ampla|principal|reservada|exclusiva|me/epp|aquisicao|registro de precos?|contratacao|fornecimento|complementacao|ouvidoria|corregedoria|escola|esp[.]?|a|as|o|os|de|do|da|dos|das|para|tipo|id|l|ii?i?|/|-|,|[.])+\s+")


# Primeira palavra que já indica peça, acessório ou outro produto
OUTRO = re.compile(r"^(molho|colher|garfo|faca|jarra|toalha|caminho|bola|cinzeiro|mouse|teclado|bateria|motor|pivo|resina|cama|"
                   r"colchonete|sistema|equipamentos?|kit limpeza|conjunto atualizacao|monitor portatil|projetor iluminacao|"
                   r"estabilizador (- )?fotografico|circuito fechado|placa|lente|peca|componentes?|acessorios?|botao|tampa|"
                   r"borracha|correia|protetor|fita|papel|limpador|lustra|extensao|servicos?|suportes?|cabos?|capas?|carro)\b")


def familia(texto, alcance=70):
    """O bem precisa ser citado logo no começo; citado no fim, costuma ser acessório."""
    t = PREFIXO.sub("", norm(texto)) or norm(texto)
    if OUTRO.match(t):
        return None
    melhor = None
    for f in F:
        m = f["sim"].search(t[:alcance])
        if m and not f["nao"].search(t[:alcance + 20]):
            if melhor is None or m.start() < melhor[0]:
                melhor = (m.start(), f["id"])
    return melhor[1] if melhor else None


def _n(v):
    v = v.replace(" ", "")
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", v):
        v = re.sub(r"[.,]", "", v)
    return float(v.replace(",", ".").strip("."))


NUM = r"(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)"
MEDIDAS = {
    "btu": (re.compile(NUM + r"\s*(mil)?\s*btu|btus?\W{1,8}" + NUM), 6000, 90000, .06),
    "polegadas": (re.compile(NUM + r"\s*(?:pol\b|polegadas?|\"|'{1,2}(?!\w))"), 7, 110, .05),
    "litros": (re.compile(NUM + r"\s*(?:litros?|lts?\b|l\b)"), 1, 900, .12),
    "va": (re.compile(NUM + r"\s*(k)?\s*v\.?a\b"), 300, 30000, .1),
    "ram": (re.compile(NUM + r"\s*gb(?:\s*(?:de)?\s*(?:memoria)?\s*(?:ram|ddr))|(?:ram|memoria)[^0-9]{0,25}" + NUM + r"\s*gb"), 2, 256, .01),
    "lugares": (re.compile(r"\b(\d+|um|dois|duas|tres|quatro|cinco)\s*(?:\(\w+\)\s*)?(?:lugar(?:es)?|assentos?)"), 1, 10, .01),
    "portas": (re.compile(r"\b(\d+|uma|duas|tres|quatro|oito)\s*(?:\(\w+\)\s*)?portas\b"), 1, 60, .01),
    "gavetas": (re.compile(r"\b(\d+|uma|duas|tres|quatro|cinco)\s*(?:\(\w+\)\s*)?gavetas?\b"), 1, 12, .01),
    "lumens": (re.compile(NUM + r"\s*(?:ansi\s*)?(?:lumens|lm\b)"), 500, 20000, .15),
    "tb": (re.compile(NUM + r"\s*(?:tb|tera)"), .2, 40, .05),
    "folhas": (re.compile(NUM + r"\s*(?:folhas|fls)"), 3, 100, .2),
}
POR_FAMILIA = {
    "Aparelho de ar-condicionado": ["btu"], "Televisor": ["polegadas"], "Monitor de computador": ["polegadas"],
    "Notebook": ["ram"], "Computador de mesa": ["ram"], "Tablet": ["polegadas"], "Nobreak": ["va"],
    "Frigobar": ["litros"], "Geladeira / refrigerador": ["litros"], "Forno de micro-ondas": ["litros"],
    "Longarina": ["lugares"], "Sofá": ["lugares"], "Armário": ["portas"], "Gaveteiro": ["gavetas"],
    "Arquivo de aço": ["gavetas"], "Projetor multimídia": ["lumens"], "Switch de rede": ["portas"],
    "HD externo": ["tb"], "Fragmentadora de papel": ["folhas"],
}
PALAVRA = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "oito": 8}
TIPOS = {  # palavras que separam bens diferentes dentro da mesma família
    "Cadeira": [r"\bfixas?\b", r"\bgiratorias?\b"],
    "Mesa": [r"\breuni(ao|oes)\b", r"\b(escritorio|trabalho|gavetas?|formato l|em l)\b", r"\b(auxiliar|apoio|lateral)\b"],
    "Armário": [r"\b(alto)s?\b", r"\b(baixo)s?\b"],
    "Bebedouro": [r"\b(industrial)\b", r"\b(garrafao|gelagua|mesa|coluna)\b"],
    "Fogão": [r"\b(industrial)\b", r"\b(domestico|residencial)\b", r"\b(inducao|cooktop)\b"],
    "Cafeteira": [r"\b(industrial)\b", r"\b(expresso|espresso|capsulas?)\b"],
    "Aparelho de ar-condicionado": [r"\b(janela|acj)\b", r"\b(split|hi wall|piso teto|cassete|k7|inverter)\b"],
    "Microfone": [r"\blapela\b", r"\b(mesa|gooseneck|conferencia)\b", r"\b(bastao|mao)\b"],
    "Ventilador": [r"\bteto\b", r"\bparede\b", r"\b(coluna|pedestal|pe)\b"],
}


def medidas(fam, texto):
    t = norm(texto)
    out = {}
    for k in POR_FAMILIA.get(F[fam]["nome"], []):
        rx, lo, hi, tol = MEDIDAS[k]
        for m in rx.finditer(t):
            bruto = next(g for g in m.groups() if g)
            try:
                v = PALAVRA.get(bruto) or _n(bruto)
            except ValueError:
                continue
            if k == "btu" and (m.group(2) or v < 100):
                v *= 1000
            if k == "va" and m.group(2):
                v *= 1000
            if lo <= v <= hi:
                out[k] = v
                break
    tipos = [i for i, r in enumerate(TIPOS.get(F[fam]["nome"], [])) if re.search(r, t)]
    if len(tipos) == 1:
        out["tipo"] = tipos[0]
    return out


FAIXA_PRECO = (0.2, 5)  # fora disso é quase sempre peça, acessório ou bem de outro porte


def grau(fam, m_pad, m_ata, preco_pad, preco_ata):
    """Alta: características conferíveis batem e o preço está na faixa de 0,5 a 1,5.
    Média: mesmo tipo de bem, sem dados para conferir.
    Baixa: característica um pouco diferente ou preço fora da faixa.
    None: bens claramente diferentes (12.000 x 60.000 BTU, cadeira fixa x giratória); não aparece."""
    razao = preco_ata / preco_pad
    if not FAIXA_PRECO[0] <= razao <= FAIXA_PRECO[1]:
        return None
    bate = diverge = 0
    for k in m_pad.keys() & m_ata.keys():
        if k == "tipo":
            if m_pad[k] != m_ata[k]:
                return None
            continue
        maior = max(m_pad[k], m_ata[k])
        dif = abs(m_pad[k] - m_ata[k])
        if dif > max(.25, MEDIDAS[k][3]) * maior:
            return None
        if dif > MEDIDAS[k][3] * maior:
            diverge += 1
        else:
            bate += 1
    if diverge or not 0.5 <= razao <= 1.5:
        return "Baixa"
    return "Alta" if bate else "Média"
