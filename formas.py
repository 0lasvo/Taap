"""Formas gramaticales ("modos de empleo") de cada palabra del mazo.

Verbos: 3ª persona, pasado simple, participio y gerundio (+ tabla de tiempos).
Sustantivos: plural. Adjetivos: comparativo y superlativo.
Se generan con una lista de verbos irregulares escrita a mano y las reglas
ortográficas del inglés (inglés americano: traveled, canceled).
"""
import json
import re

VERSION = "2026-12-08.1"  # súbelo al cambiar las reglas: se recalculan las formas en la base

# base: pasado simple, participio  (las alternativas van con "/")
IRREGULARES = """
arise arose arisen|awake awoke awoken|be was/were been|bear bore borne|beat beat beaten|become became become
begin began begun|bend bent bent|bet bet bet|bid bid bid|bind bound bound|bite bit bitten|bleed bled bled
blow blew blown|break broke broken|breed bred bred|bring brought brought|broadcast broadcast broadcast
build built built|burn burned burned|burst burst burst|buy bought bought|cast cast cast|catch caught caught
choose chose chosen|cling clung clung|come came come|cost cost cost|creep crept crept|cut cut cut|deal dealt dealt
dig dug dug|fit fit/fitted fit/fitted|sneak snuck/sneaked snuck/sneaked|dive dove/dived dived|do did done|draw drew drawn|dream dreamed/dreamt dreamed/dreamt|drink drank drunk
drive drove driven|eat ate eaten|fall fell fallen|feed fed fed|feel felt felt|fight fought fought|find found found
flee fled fled|fling flung flung|fly flew flown|forbid forbade forbidden|forecast forecast forecast|foresee foresaw foreseen
forget forgot forgotten|forgive forgave forgiven|freeze froze frozen|get got gotten/got|give gave given|go went gone
grind ground ground|grow grew grown|hang hung hung|have had had|hear heard heard|hide hid hidden|hit hit hit
hold held held|hurt hurt hurt|keep kept kept|kneel knelt/kneeled knelt/kneeled|know knew known|lay laid laid
lead led led|lean leaned leaned|leap leaped/leapt leaped/leapt|learn learned learned
leave left left|lend lent lent|let let let|lie lay/lied lain/lied|light lit/lighted lit/lighted|lose lost lost|make made made
mean meant meant|meet met met|mislead misled misled|mistake mistook mistaken|misunderstand misunderstood misunderstood
overcome overcame overcome|overhear overheard overheard|overtake overtook overtaken|overthrow overthrew overthrown
oversee oversaw overseen|pay paid paid|prove proved proven/proved|put put put|quit quit quit|read read read
rid rid rid|ride rode ridden|ring rang rung|rise rose risen|run ran run|saw sawed sawn/sawed|say said said
see saw seen|seek sought sought|sell sold sold|send sent sent|set set set|sew sewed sewn/sewed|shake shook shaken
shed shed shed|shine shone/shined shone/shined|shoot shot shot|show showed shown/showed|shrink shrank shrunk
shut shut shut|sing sang sung|sink sank sunk|sit sat sat|slay slew slain|sleep slept slept|slide slid slid
sling slung slung|slit slit slit|smell smelled smelled|sow sowed sown/sowed|speak spoke spoken
speed sped/speeded sped/speeded|spell spelled spelled|spend spent spent|spill spilled spilled
spin spun spun|spit spat/spit spat/spit|split split split|spoil spoiled spoiled|spread spread spread
spring sprang sprung|stand stood stood|steal stole stolen|stick stuck stuck|sting stung stung|stink stank stunk
stride strode stridden|strike struck struck|string strung strung|strive strove/strived striven/strived
swear swore sworn|sweep swept swept|swell swelled swollen/swelled|swim swam swum|swing swung swung|take took taken
teach taught taught|tear tore torn|tell told told|think thought thought|throw threw thrown|thrust thrust thrust
tread trod trodden|undergo underwent undergone|understand understood understood|undertake undertook undertaken
undo undid undone|upset upset upset|uphold upheld upheld|wake woke woken|wear wore worn|weave wove woven
weep wept wept|wet wet/wetted wet/wetted|win won won|wind wound wound|withdraw withdrew withdrawn
withhold withheld withheld|withstand withstood withstood|wring wrung wrung|write wrote written
outdo outdid outdone|outgrow outgrew outgrown|override overrode overridden|overrun overran overrun
oversleep overslept overslept|overdo overdid overdone|overlay overlaid overlaid|overpay overpaid overpaid
rebuild rebuilt rebuilt|redo redid redone|remake remade remade|repay repaid repaid|resell resold resold
retell retold retold|rethink rethought rethought|rewind rewound rewound|rewrite rewrote rewritten
underlie underlay underlain|underpay underpaid underpaid|underwrite underwrote underwritten|uphold upheld upheld
input input input|output output output|offset offset offset|upset upset upset|beset beset beset|befall befell befallen
behold beheld beheld|beget begot begotten|bestride bestrode bestridden|bless blessed/blest blessed/blest
cleave cleaved/cleft cleaved/cleft|crow crowed crowed|dwell dwelled/dwelt dwelled/dwelt|forsake forsook forsaken
forgo forwent forgone|forego forewent foregone|foretell foretold foretold|hew hewed hewn/hewed|inlay inlaid inlaid
mow mowed mown/mowed|partake partook partaken|plead pleaded/pled pleaded/pled|shear sheared shorn/sheared
shit shit/shat shit/shat|slink slunk slunk|smite smote smitten|spoon-feed spoon-fed spoon-fed|stave staved/stove staved/stove
strew strewed strewn/strewed|sunburn sunburned sunburned|swell swelled swollen|thrive thrived/throve thrived/thriven
babysit babysat babysat|typeset typeset typeset|unbind unbound unbound|unwind unwound unwound|waylay waylaid waylaid|wed wed/wedded wed/wedded
"""
IRR = {}
for item in IRREGULARES.replace("\n", "|").split("|"):
    parts = item.split()
    if len(parts) == 3:
        IRR[parts[0]] = (parts[1], parts[2])

# 3ª persona irregular
TERCERA = {"be": "is", "have": "has", "do": "does", "go": "goes"}

# Verbos de varias sílabas con acento al final: duplican la consonante (prefer → preferred)
DUPLICAN = set("""
admit commit permit submit omit emit transmit remit acquit outwit refer prefer defer infer confer transfer deter
occur recur incur concur abhor control patrol extol enrol enroll compel expel propel repel dispel impel excel
rebel regret forget beget upset begin equip quiz handicap kidnap worship format program
allot ad-lib embed overstep unplug sidestep side-step rebut abet
""".split())
NO_DUPLICAN = set("open happen listen visit offer suffer differ enter limit edit benefit target budget market".split())

# Verbos de estado: describen estados, no acciones; casi nunca van en continuo.
ESTADO = set("""
know believe understand mean recognize realize suppose doubt remember forget imagine agree disagree
like love hate prefer want need wish desire dislike adore appreciate mind
belong own possess contain include consist involve depend deserve matter owe lack
seem appear resemble equal cost weigh measure exist
hear see smell taste sound feel
""".split())
# Verbos intransitivos frecuentes: no llevan objeto directo, así que no tienen voz pasiva.
INTRANSITIVOS = set("""
happen occur arrive come go die exist sleep fall rise appear disappear seem emerge vanish lie sit
stand wait laugh cry smile cough sneeze yawn kneel arise belong collapse depart erupt faint
flourish frown hesitate matter persist prevail recur relax rest result shiver sigh sink snore
subside succeed surrender swim travel tremble wander weep wink cooperate glance hurry
""".split())
# Verbos con dos significados y formas distintas
AMBIGUOS = {
    "lie": "Dos verbos distintos: lie (mentir) → lied · lied · lying; lie (acostarse) → lay · lain · lying. ¡Ojo! lay también es «poner».",
    "hang": "hang (colgar algo) → hung · hung; hang (ahorcar) → hanged · hanged.",
    "find": "find (encontrar) → found; found (fundar) es otro verbo → founded.",
    "fall": "fall (caer) → fell · fallen; fell (talar) es otro verbo → felled.",
    "wind": "wind /waɪnd/ (enrollar) → wound; wind /wɪnd/ (viento) es sustantivo.",
}
CONJUGADAS = {"am", "is", "are", "was", "were", "been", "being", "has", "had", "does", "did", "done", "gone", "went"}
PREFIJOS = ("re", "mis", "out", "over", "under", "un", "fore", "with", "up")
MODALES = {"can", "could", "may", "might", "must", "shall", "should", "will", "would", "ought"}

VOCALES = "aeiou"


def _silabas(w):
    w = w.lower()
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee", "ye")) and n > 1:
        n -= 1
    return max(1, n)


def _cvc(w):
    """Termina en consonante-vocal-consonante (excepto w, x, y): stop, plan, admit."""
    return len(w) >= 3 and w[-1] not in VOCALES + "wxy" and w[-2] in VOCALES and w[-3] not in VOCALES


def _duplica(w):
    if w in NO_DUPLICAN:
        return False
    if any(w.endswith(k) and _silabas(k) == 1 and _cvc(k) and (w in IRR or w[:-len(k)] in PREFIJOS)
           for k in IRR if len(k) < len(w)):
        return True  # babysit → babysitting, input → inputting
    if w in DUPLICAN or any(w.endswith(s) and len(w) > len(s) + 1 and w[:-len(s)] in ("re", "un", "out", "over", "under", "mis")
                            for s in ("set", "fit", "mit", "fer")):
        return True
    return _silabas(w) == 1 and _cvc(w)


def _s3(w):
    if w in TERCERA:
        return TERCERA[w]
    if re.search(r"(s|x|z|ch|sh|o)$", w) and not w.endswith(("oo",)):
        return w + "es"
    if re.search(r"[^aeiou]y$", w):
        return w[:-1] + "ies"
    return w + "s"


def _ed(w):
    if w.endswith("e"):
        return w + "d"
    if re.search(r"[^aeiou]y$", w):
        return w[:-1] + "ied"
    if w.endswith("c") and w in ("panic", "picnic", "mimic", "traffic", "frolic"):
        return w + "ked"
    if _duplica(w):
        return w + w[-1] + "ed"
    return w + "ed"


def _ing(w):
    if w in ("be", "see", "flee", "agree", "free", "guarantee", "referee", "dye", "singe"):
        return w + "ing"
    if w.endswith("ie"):
        return w[:-2] + "ying"
    if w.endswith("ee") or w.endswith("oe") or w.endswith("ye"):
        return w + "ing"
    if w.endswith("e") and len(w) > 2:
        return w[:-1] + "ing"
    if w.endswith("c") and w in ("panic", "picnic", "mimic", "traffic", "frolic"):
        return w + "king"
    if _duplica(w):
        return w + w[-1] + "ing"
    return w + "ing"


def _split_phrasal(w):
    """'give up' → ('give', ' up'); 'look forward to' → ('look', ' forward to')."""
    parts = w.split(" ", 1)
    return parts[0], (" " + parts[1]) if len(parts) > 1 else ""


def verbo(w):
    base, resto = _split_phrasal(w.strip().lower())
    if base in MODALES:
        return None
    if base in IRR:
        past, pp = IRR[base]
    else:
        # verbos irregulares con prefijo: undergo, mistake ya están; outgrow, etc.
        pref = next((p for p in PREFIJOS
                     if base.startswith(p) and base[len(p):] in IRR), None)
        if pref:
            past = "/".join(pref + v for v in IRR[base[len(pref):]][0].split("/"))
            pp = "/".join(pref + v for v in IRR[base[len(pref):]][1].split("/"))
        else:
            past = pp = _ed(base)
    s3 = _s3(base)
    ing = _ing(base)
    return {"base": base + resto, "s3": s3 + resto, "past": "/".join(p + resto for p in past.split("/")),
            "pp": "/".join(p + resto for p in pp.split("/")), "ing": ing + resto, "irregular": base in IRR}


# ---------------- Sustantivos ----------------
PLURALES = {
    "man": "men", "woman": "women", "child": "children", "person": "people", "foot": "feet", "tooth": "teeth",
    "goose": "geese", "mouse": "mice", "ox": "oxen", "louse": "lice", "die": "dice",
    "sheep": "sheep", "fish": "fish", "deer": "deer", "species": "species", "series": "series", "aircraft": "aircraft",
    "means": "means", "offspring": "offspring", "salmon": "salmon", "moose": "moose", "barracks": "barracks",
    "crisis": "crises", "analysis": "analyses", "thesis": "theses", "hypothesis": "hypotheses", "diagnosis": "diagnoses",
    "basis": "bases", "axis": "axes", "oasis": "oases", "emphasis": "emphases", "parenthesis": "parentheses",
    "synthesis": "syntheses", "phenomenon": "phenomena", "criterion": "criteria", "curriculum": "curricula",
    "medium": "media", "datum": "data", "bacterium": "bacteria", "stimulus": "stimuli", "nucleus": "nuclei",
    "fungus": "fungi", "cactus": "cacti", "radius": "radii", "syllabus": "syllabuses", "appendix": "appendices",
    "index": "indexes", "matrix": "matrices", "vertex": "vertices", "formula": "formulas", "antenna": "antennas",
    "alumnus": "alumni", "memorandum": "memoranda", "bureau": "bureaus", "chateau": "chateaux",
    "knife": "knives", "wife": "wives", "life": "lives", "leaf": "leaves", "half": "halves", "wolf": "wolves",
    "shelf": "shelves", "loaf": "loaves", "thief": "thieves", "calf": "calves", "self": "selves", "elf": "elves",
    "sheaf": "sheaves", "scarf": "scarves", "hoof": "hooves", "wharf": "wharves",
    "potato": "potatoes", "tomato": "tomatoes", "hero": "heroes", "echo": "echoes", "veto": "vetoes",
    "torpedo": "torpedoes", "volcano": "volcanoes", "mosquito": "mosquitoes", "domino": "dominoes", "embargo": "embargoes",
    "passer-by": "passers-by", "mother-in-law": "mothers-in-law", "brother-in-law": "brothers-in-law",
}
INCONTABLES = set("""
information advice news furniture luggage baggage equipment knowledge homework housework research evidence
progress traffic weather music money rice bread milk water air oxygen electricity software hardware
health wealth happiness anger courage patience honesty intelligence fun accommodation machinery scenery
cash garbage rubbish trash jewelry jewellery clothing mud sand snow rain wildlife underwear feedback
physics mathematics economics politics athletics gymnastics linguistics ethics
""".split())


def plural(w):
    w0 = w.strip()
    lw = w0.lower()
    if " " in lw:  # sustantivo compuesto: se pluraliza la última palabra
        head, last = w0.rsplit(" ", 1)
        p = plural(last)
        return head + " " + p if p else None
    if lw in INCONTABLES:
        return None
    if lw in PLURALES:
        return PLURALES[lw]
    for suf in ("child", "foot", "tooth", "mouse", "goose", "person", "knife", "wife", "leaf", "shelf", "half"):
        if lw.endswith(suf) and len(lw) > len(suf):
            return w0[:-len(suf)] + PLURALES[suf]
    if lw.endswith("man") and lw not in ("human", "german", "roman", "shaman", "talisman", "caiman", "ottoman"):
        return w0[:-3] + "men"
    if re.search(r"(s|x|z|ch|sh)$", lw):
        return w0 + "es"
    if re.search(r"[^aeiou]y$", lw):
        return w0[:-1] + "ies"
    return w0 + "s"


# ---------------- Adjetivos ----------------
COMPARATIVOS = {
    "good": ("better", "the best"), "well": ("better", "the best"), "bad": ("worse", "the worst"),
    "far": ("farther/further", "the farthest/furthest"), "little": ("less", "the least"),
    "many": ("more", "the most"), "much": ("more", "the most"), "old": ("older/elder", "the oldest/eldest"),
    "fun": ("more fun", "the most fun"), "real": ("more real", "the most real"), "right": ("more right", "the most right"),
    "wrong": ("more wrong", "the most wrong"), "tired": ("more tired", "the most tired"),
    "bored": ("more bored", "the most bored"), "pleased": ("more pleased", "the most pleased"),
}
NO_GRADABLES = set("""
dead alive unique perfect impossible possible absolute complete entire total main only daily weekly monthly yearly
annual wooden metal plastic golden empty full former latter previous digital electric electronic medical chemical
political economic social national international american english spanish chinese french german british european
pregnant married single upper lower inner outer chief principal sole extra next last first second third
absent present live individual initial final ideal unique universal ultimate equal infinite essential identical
original nuclear vertical horizontal annual daily eternal fatal mortal optimal maximum minimum supreme utter
""".split())
CORTOS_IRREG_2 = set("simple quiet narrow clever gentle shallow polite common handsome".split())  # 2 sílabas que aceptan -er


def comparativo(w):
    lw = w.strip().lower()
    if " " in lw or "-" in lw or lw in NO_GRADABLES or lw.endswith(("ed", "ing", "ous", "ful", "ive", "ic", "al", "less", "ible", "able")) and lw not in COMPARATIVOS:
        if " " in lw or "-" in lw or lw in NO_GRADABLES:
            return None
        return ("more " + lw, "the most " + lw)
    if lw in COMPARATIVOS:
        return COMPARATIVOS[lw]
    s = _silabas(lw)
    if s == 1 or (s == 2 and (re.search(r"[^aeiou]y$", lw) or lw in CORTOS_IRREG_2)):
        if lw.endswith("e"):
            er = lw + "r"
        elif re.search(r"[^aeiou]y$", lw):
            er = lw[:-1] + "ier"
        elif s == 1 and _cvc(lw):
            er = lw + lw[-1] + "er"
        else:
            er = lw + "er"
        return (er, "the " + er[:-2] + "est" if er.endswith("er") else "the " + er)
    return ("more " + lw, "the most " + lw)


# ---------------- Ensamblado ----------------
def formas(palabra, tipo):
    """Devuelve un dict serializable con las formas, o None si la palabra no cambia."""
    t = (tipo or "").lower()
    if palabra.strip().lower() in ("used to", "ought to", "had better"):
        return {"t": "modal"}
    if t.startswith("verbo modal") or (t.startswith("verb") and palabra.strip().lower() in MODALES):
        return {"t": "modal"}
    if palabra.strip().lower() in CONJUGADAS:  # am, is, were…: ya son formas de be/have/do
        return None
    if t.startswith("verb") or t == "vern":
        v = verbo(palabra)
        return dict(v, t="verbo") if v else None
    if t.startswith("sustantivo"):
        p = plural(palabra)
        return {"t": "sustantivo", "pl": p} if p else {"t": "sustantivo", "pl": None}
    if t.startswith("adjetivo"):
        c = comparativo(palabra)
        return {"t": "adjetivo", "comp": c[0], "sup": c[1]} if c else None
    return None


def to_json(palabra, tipo):
    f = formas(palabra, tipo)
    return json.dumps(f, ensure_ascii=False) if f else None


def _first(x):
    return x.split("/")[0]


def modos(f):
    """Tabla de 'modos de empleo' a partir de las formas guardadas."""
    if not f:
        return None
    t = f.get("t")
    if t == "verbo":
        b, s3, past, pp, ing = f["base"], f["s3"], f["past"], f["pp"], f["ing"]
        if b == "be":
            return {"formas": [["Infinitivo", "to be"], ["Presente", "am / is / are"], ["Pasado simple", "was / were"],
                               ["Participio", "been"], ["Gerundio", "being"]],
                    "tiempos": [["Presente simple", "I am · you are · she is"], ["Presente continuo", "I am being"],
                                ["Presente perfecto", "I have been · she has been"], ["Pasado simple", "I was · you were"],
                                ["Pasado continuo", "I was being"], ["Pasado perfecto", "I had been"],
                                ["Futuro simple", "I will be"], ["Going to", "I am going to be"],
                                ["Futuro perfecto", "I will have been"], ["Condicional", "I would be"],
                                ["Condicional perfecto", "I would have been"], ["Imperativo", "Be …! · Don't be …!"]]}
        p1, pp1 = _first(past), _first(pp)
        raiz = b.split()[0]
        estado = raiz in ESTADO
        intransitivo = raiz in INTRANSITIVOS and " " not in b
        tiempos = [
            ["Presente simple", f"I {b} · she {s3} · she doesn't {b}"],
            ["Presente continuo", f"I am {ing} · they are {ing}"],
            ["Presente perfecto", f"I have {pp1} · she has {pp1}"],
            ["Presente perfecto continuo", f"I have been {ing}"],
            ["Pasado simple", f"I {p1} · I didn't {b} · did you {b}?"],
            ["Pasado continuo", f"I was {ing} · they were {ing}"],
            ["Pasado perfecto", f"I had {pp1}"],
            ["Pasado perfecto continuo", f"I had been {ing}"],
            ["Futuro simple", f"I will {b}"],
            ["Going to", f"I am going to {b}"],
            ["Futuro continuo", f"I will be {ing}"],
            ["Futuro perfecto", f"I will have {pp1}"],
            ["Condicional", f"I would {b}"],
            ["Condicional perfecto", f"I would have {pp1}"],
            ["Voz pasiva", f"it is {pp1} · it was {pp1}"],
            ["Imperativo", f"{b.capitalize()}! · Don't {b}!"],
        ]
        notas = []
        if estado:  # verbos de estado: los tiempos continuos suenan mal (✗ I am knowing)
            tiempos = [t for t in tiempos if "continuo" not in t[0]]
            notas.append(f"Verbo de estado: normalmente NO se usa en continuo (✗ I am {ing}). Usa el simple: I {b}.")
        if intransitivo:  # sin objeto directo: no hay voz pasiva (✗ it was {pp1})
            tiempos = [t for t in tiempos if t[0] != "Voz pasiva"]
            notas.append(f"No lleva objeto directo, así que no tiene voz pasiva (✗ it was {pp1}).")
        if raiz in AMBIGUOS:
            notas.append(AMBIGUOS[raiz])
        return {"formas": [["Infinitivo", "to " + b], ["3ª persona", s3], ["Pasado simple", past.replace("/", " / ")],
                           ["Participio", pp.replace("/", " / ")], ["Gerundio", ing]],
                "irregular": f.get("irregular", False), "notas": notas, "tiempos": tiempos}
    if t == "modal":
        return {"formas": [["Verbo modal", "no se conjuga: igual para todas las personas, sin “to” y seguido de infinitivo"]],
                "tiempos": []}
    if t == "sustantivo":
        return {"formas": [["Plural", f["pl"] or "incontable (sin plural)"]], "tiempos": []}
    if t == "adjetivo":
        return {"formas": [["Comparativo", f["comp"].replace("/", " / ")], ["Superlativo", f["sup"].replace("/", " / ")]],
                "tiempos": []}
    return None


def resumen(f):
    """Texto corto para listas: 'go · went · gone' / 'pl. children' / 'bigger · the biggest'."""
    if not f:
        return ""
    t = f.get("t")
    if t == "verbo":
        return " · ".join(x.replace("/", " / ") for x in (f["base"], f["past"], f["pp"]))
    if t == "sustantivo":
        return "pl. " + f["pl"] if f.get("pl") else "incontable"
    if t == "adjetivo":
        return f"{f['comp']} · {f['sup']}".replace("/", " / ")
    if t == "modal":
        return "modal"
    return ""


def cargar(txt):
    try:
        return json.loads(txt) if txt else None
    except ValueError:
        return None
