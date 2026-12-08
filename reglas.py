"""Reglas para aprender vocabulario: estrategias generales y reglas de las palabras por nivel (A1–C2).

Cada regla tiene un id estable: las tarjetas de estudio y los retos enlazan a /vocab/reglas#<id>.
"""

GENERALES = [
    {"id": "g-recordar", "titulo": "Intenta recordar antes de ver la respuesta",
     "texto": "El esfuerzo de recordar es lo que fija la palabra (recuerdo activo). Releer una lista se siente "
              "productivo pero se olvida rápido. Antes de voltear la tarjeta, di la respuesta en voz alta o escríbela.",
     "ejemplos": []},
    {"id": "g-repasos", "titulo": "Los repasos primero, siempre",
     "texto": "El repaso espaciado funciona si repasas el día que toca. Si un día tienes poco tiempo, haz solo "
              "los repasos y no agregues nuevas: así no se te acumulan.",
     "ejemplos": []},
    {"id": "g-pocas", "titulo": "Pocas palabras nuevas, todos los días",
     "texto": "10–20 nuevas al día es lo sostenible. 15 al día son unas 5.000 palabras en un año. "
              "Cada palabra nueva genera repasos los días siguientes; subir de golpe a 50 te ahoga en repasos.",
     "ejemplos": []},
    {"id": "g-frecuencia", "titulo": "Primero las palabras más frecuentes",
     "texto": "Las ~2.000 palabras más comunes cubren alrededor del 80 % de un texto cotidiano. Por eso el mazo "
              "va de A1 a C2: no saltes a palabras raras antes de dominar las básicas.",
     "ejemplos": []},
    {"id": "g-contexto", "titulo": "Aprende la palabra dentro de una frase",
     "texto": "Una palabra suelta se olvida; una frase se recuerda. Inventa una frase corta y personal con cada "
              "palabra nueva, y agrega a tu mazo las palabras que encuentres leyendo o viendo series.",
     "ejemplos": ["afford → I can't afford a new car right now.", "struggle → I struggle to wake up early."]},
    {"id": "g-chunks", "titulo": "Aprende bloques, no palabras sueltas",
     "texto": "Los nativos usan combinaciones fijas (collocations). Aprende la combinación completa y sonarás natural.",
     "ejemplos": ["make a decision (no «do a decision»)", "heavy rain (no «strong rain»)", "fall asleep, take a break"]},
    {"id": "g-voz", "titulo": "Escucha y repite en voz alta",
     "texto": "Si no sabes cómo suena una palabra, no la reconocerás al escucharla. Pulsa 🔊, repítela imitando "
              "el acento y marca la sílaba fuerte: PHOtograph, phoTOgrapher, photoGRAPHic.",
     "ejemplos": []},
    {"id": "g-familias", "titulo": "Aprende familias de palabras",
     "texto": "Cuando aprendas una palabra, mira sus parientes: con un solo esfuerzo aprendes 3 o 4.",
     "ejemplos": ["decide → decision → decisive → indecisive", "able → ability → enable → unable"]},
    {"id": "g-producir", "titulo": "Reconocer no es lo mismo que usar",
     "texto": "Elegir la traducción correcta (reconocer) es fácil; escribir la palabra tú mismo (producir) es lo que "
              "la vuelve tuya. Usa los Retos de «Escribir» y «Formas»: cuestan más y por eso fijan mejor.",
     "ejemplos": []},
    {"id": "g-usar", "titulo": "Úsala en las siguientes 24 horas",
     "texto": "Escribe un mensaje, una nota en tu diario o di una frase en voz alta con la palabra nueva. "
              "Usarla pronto multiplica las probabilidades de recordarla.",
     "ejemplos": []},
    {"id": "g-corto", "titulo": "Sesiones cortas y dormir bien",
     "texto": "Dos sesiones de 10–15 minutos rinden más que una de una hora. El sueño consolida lo aprendido: "
              "repasar un poco antes de dormir funciona muy bien.",
     "ejemplos": []},
]

POR_NIVEL = {
    "A1": [
        {"id": "plural", "titulo": "Plural regular",
         "texto": "Se agrega -s. Si termina en -s, -x, -z, -ch o -sh, se agrega -es. Si termina en consonante + y, "
                  "la y cambia a -ies. Si termina en vocal + y, solo -s.",
         "ejemplos": ["book → books", "box → boxes, watch → watches", "city → cities", "day → days"]},
        {"id": "plural-irregular", "titulo": "Plurales irregulares",
         "texto": "Algunos sustantivos muy comunes no siguen la regla: memorízalos. Varios terminados en -f/-fe "
                  "cambian a -ves.",
         "ejemplos": ["man → men, woman → women", "child → children, person → people",
                      "foot → feet, tooth → teeth, mouse → mice", "knife → knives, leaf → leaves, life → lives"]},
        {"id": "a-an", "titulo": "«a» o «an» según el SONIDO",
         "texto": "Se usa «an» antes de sonido de vocal y «a» antes de sonido de consonante, aunque la letra diga otra cosa.",
         "ejemplos": ["an apple, an hour (la h no suena)", "a university, a European (suenan «yu»)"]},
        {"id": "tercera", "titulo": "Presente simple: -s en he / she / it",
         "texto": "En presente simple, la 3ª persona singular agrega -s (o -es / -ies con las mismas reglas del plural).",
         "ejemplos": ["I work → she works", "I watch → he watches", "I study → she studies",
                      "have → has, do → does, go → goes"]},
        {"id": "adjetivos", "titulo": "El adjetivo va antes y no cambia",
         "texto": "En inglés el adjetivo va ANTES del sustantivo y nunca lleva plural.",
         "ejemplos": ["a red car → two red cars (no «reds cars»)", "an interesting book"]},
        {"id": "incontables", "titulo": "Contables e incontables",
         "texto": "Algunas palabras que en español tienen plural son incontables en inglés: no llevan -s ni «a». "
                  "Usa some / much / a piece of.",
         "ejemplos": ["information, advice, news, furniture, luggage, homework, money",
                      "some advice / a piece of advice (no «an advice», no «advices»)"]},
    ],
    "A2": [
        {"id": "pasado-ed", "titulo": "Pasado regular: -ed",
         "texto": "Se agrega -ed. Si termina en -e, solo -d. Consonante + y → -ied. Si termina en consonante-vocal-"
                  "consonante y esa sílaba es la acentuada, se DUPLICA la última consonante (nunca w, x, y).",
         "ejemplos": ["work → worked, live → lived", "study → studied (pero play → played)",
                      "stop → stopped, plan → planned, prefer → preferred",
                      "visit → visited, open → opened (el acento no está al final)",
                      "En EE. UU. no se duplica la -l sin acento: travel → traveled, cancel → canceled"]},
        {"id": "pronunciacion-ed", "titulo": "Cómo suena el -ed",
         "texto": "Tres sonidos: /ɪd/ solo después de t o d (agrega una sílaba); /t/ después de sonidos sordos "
                  "(p, k, s, sh, ch, f); /d/ en el resto. Error típico: decir «work-ed» con dos sílabas.",
         "ejemplos": ["wanted, needed → /ɪd/ (want-id)", "worked, stopped, watched → /t/ (workt)",
                      "played, lived, cleaned → /d/"]},
        {"id": "irregulares", "titulo": "Verbos irregulares: apréndelos por grupos",
         "texto": "No tienen regla, pero sí patrones. Aprende las 3 formas juntas (base · pasado · participio) "
                  "y agrúpalos por cómo suenan.",
         "ejemplos": ["Iguales: cut · cut · cut, put · put · put, let · let · let",
                      "-ought/-aught: buy · bought · bought, think · thought, teach · taught",
                      "i · a · u: sing · sang · sung, drink · drank · drunk, swim · swam · swum",
                      "-en: write · wrote · written, take · took · taken, speak · spoke · spoken"]},
        {"id": "gerundio", "titulo": "Gerundio: -ing",
         "texto": "Se agrega -ing. La -e muda se quita; -ie cambia a -ying; consonante-vocal-consonante acentuada se duplica.",
         "ejemplos": ["make → making (pero see → seeing)", "lie → lying, die → dying",
                      "run → running, begin → beginning", "visit → visiting"]},
        {"id": "comparativos", "titulo": "Comparativo y superlativo",
         "texto": "1 sílaba: -er / the -est (duplicando si es consonante-vocal-consonante). 2 sílabas terminadas "
                  "en -y: -ier / the -iest. 2 o más sílabas: more / the most. Hay irregulares.",
         "ejemplos": ["tall → taller → the tallest", "big → bigger → the biggest, nice → nicer",
                      "happy → happier → the happiest", "expensive → more expensive → the most expensive",
                      "good → better → the best, bad → worse → the worst, far → farther → the farthest"]},
        {"id": "adverbios-ly", "titulo": "Adverbios con -ly",
         "texto": "Adjetivo + -ly. -y → -ily; -le → -ly; -ic → -ically. Ojo con los irregulares.",
         "ejemplos": ["quick → quickly", "happy → happily", "gentle → gently", "basic → basically",
                      "good → well · fast → fast · hard → hard (hardly = «apenas», no «duramente»)"]},
    ],
    "B1": [
        {"id": "participio", "titulo": "Participio y tiempos perfectos",
         "texto": "Los tiempos perfectos usan have / has / had + participio (la 3ª forma). En los regulares el "
                  "participio es igual al pasado; en los irregulares muchas veces no.",
         "ejemplos": ["I have worked / she has worked", "I went (pasado) · I have gone (participio)",
                      "I saw (pasado) · I have seen (participio)", "I had already eaten when she arrived."]},
        {"id": "gerundio-infinitivo", "titulo": "Verbo + -ing o verbo + to",
         "texto": "Cada verbo exige una forma. Apréndelo junto al verbo. Algunos cambian de significado.",
         "ejemplos": ["+ -ing: enjoy, avoid, finish, mind, keep, suggest → I enjoy reading.",
                      "+ to: want, decide, hope, plan, need, promise → I decided to stay.",
                      "stop smoking (dejar de fumar) ≠ stop to smoke (parar para fumar)",
                      "remember to call (no olvidarse) ≠ remember calling (recordar haberlo hecho)"]},
        {"id": "phrasal", "titulo": "Phrasal verbs",
         "texto": "Verbo + partícula cambia el significado: apréndelos como palabras nuevas. En los separables, "
                  "si el objeto es un pronombre va EN MEDIO.",
         "ejemplos": ["look for (buscar) · look after (cuidar) · look forward to (esperar con ganas)",
                      "give up (rendirse), find out (averiguar), get along (llevarse bien)",
                      "turn off the light / turn it off (no «turn off it»)"]},
        {"id": "make-do", "titulo": "make o do",
         "texto": "make = crear, producir algo; do = actividades, tareas, trabajo. Muchas son fijas: memorízalas.",
         "ejemplos": ["make: a decision, a mistake, money, noise, an effort, a phone call",
                      "do: homework, exercise, the dishes, a favor, business, your best"]},
        {"id": "ed-ing", "titulo": "Adjetivos -ed / -ing",
         "texto": "-ed describe cómo te SIENTES; -ing describe cómo ES algo o alguien.",
         "ejemplos": ["I'm bored (estoy aburrido) · The movie is boring (es aburrida)",
                      "interested / interesting, tired / tiring, confused / confusing"]},
        {"id": "falsos-amigos", "titulo": "Falsos amigos",
         "texto": "Se parecen al español pero significan otra cosa. Son causa de errores muy comunes.",
         "ejemplos": ["actually = en realidad (actualmente = currently)", "embarrassed = avergonzado (embarazada = pregnant)",
                      "library = biblioteca (librería = bookstore)", "realize = darse cuenta (realizar = carry out)",
                      "sensible = sensato (sensible = sensitive)", "success = éxito (exit = salida)",
                      "assist = ayudar (asistir a = attend)", "carpet = alfombra (carpeta = folder)"]},
        {"id": "preposiciones-tiempo", "titulo": "at / on / in para tiempo",
         "texto": "at = hora exacta y momentos puntuales; on = días y fechas; in = meses, años, estaciones y partes del día.",
         "ejemplos": ["at 5 p.m., at noon, at night", "on Monday, on May 5, on my birthday, on the weekend",
                      "in July, in 2025, in summer, in the morning"]},
    ],
    "B2": [
        {"id": "sufijos", "titulo": "Formar palabras con sufijos",
         "texto": "Con pocos sufijos conviertes una palabra en sustantivo, adjetivo o verbo. Reconocerlos te deja "
                  "adivinar palabras que nunca viste.",
         "ejemplos": ["Sustantivo: -tion/-sion (decide → decision), -ment (develop → development), -ness (happy → happiness), -ity (able → ability)",
                      "Adjetivo: -ful/-less (care → careful / careless), -able (rely → reliable), -ous (danger → dangerous), -ive (create → creative)",
                      "Verbo: -ize (modern → modernize), -en (wide → widen), -ify (simple → simplify)"]},
        {"id": "prefijos", "titulo": "Prefijos negativos y de significado",
         "texto": "un- es el más común. in- cambia a im- antes de p/b/m, a il- antes de l y a ir- antes de r.",
         "ejemplos": ["unhappy, unusual, unable", "impossible, imbalance · illegal · irregular · inaccurate",
                      "dis-: disagree, dishonest · mis- (mal): misunderstand, mislead",
                      "re- (otra vez): rewrite · over-/under- (demasiado/poco): overcook, underestimate"]},
        {"id": "preposiciones-dependientes", "titulo": "Preposiciones que van con cada palabra",
         "texto": "Muchos verbos y adjetivos llevan una preposición fija que casi nunca coincide con el español. "
                  "Aprende la palabra + su preposición.",
         "ejemplos": ["depend on (no «depend of»)", "interested in, good at, afraid of, proud of",
                      "responsible for, apologize for, insist on, consist of, arrive at/in"]},
        {"id": "confusiones", "titulo": "Pares que se confunden",
         "texto": "Pares típicos que en español son una sola palabra o se parecen mucho.",
         "ejemplos": ["lend (prestar) / borrow (pedir prestado)", "say something / tell someone something",
                      "rob a place/person / steal a thing", "rise (subir, sin objeto) / raise (subir algo)",
                      "lose (perder) / loose (suelto)", "affect (verbo) / effect (sustantivo)"]},
        {"id": "collocations", "titulo": "Collocations: combinaciones naturales",
         "texto": "Algunos adjetivos y adverbios «van» con ciertos sustantivos. Traducir palabra por palabra suena raro.",
         "ejemplos": ["heavy rain, heavy traffic · strong coffee, strong wind", "highly likely, deeply regret, fully aware",
                      "take a risk, pay attention, catch a cold, keep a promise"]},
        {"id": "registro", "titulo": "Registro: formal e informal",
         "texto": "Muchas palabras cotidianas (a menudo phrasal verbs) tienen un equivalente formal de origen latino, "
                  "parecido al español. Usa el formal en emails de trabajo y ensayos.",
         "ejemplos": ["get → obtain/receive, buy → purchase", "help → assist, need → require",
                      "find out → discover, put off → postpone, go up → increase"]},
    ],
    "C1": [
        {"id": "idioms", "titulo": "Expresiones idiomáticas",
         "texto": "No se traducen palabra por palabra: aprende la expresión entera, su significado y cuándo usarla.",
         "ejemplos": ["on the other hand, by and large, in the long run", "break the ice, a piece of cake, hit the nail on the head",
                      "under the weather (algo enfermo), call it a day (dejarlo por hoy)"]},
        {"id": "connotacion", "titulo": "Sinónimos con distinto matiz",
         "texto": "Muchos «sinónimos» tienen carga positiva, neutra o negativa. Elegir mal puede sonar a insulto.",
         "ejemplos": ["slim (+) · thin (neutro) · skinny (−)", "determined (+) / stubborn (−)",
                      "thrifty (+) / stingy (−)", "famous (+) / notorious (−, famoso por algo malo)"]},
        {"id": "nominalizacion", "titulo": "Nominalización en estilo formal",
         "texto": "El inglés académico y profesional convierte verbos en sustantivos para sonar objetivo y conciso.",
         "ejemplos": ["We decided to… → The decision was made to…", "Because prices rose… → Due to the rise in prices…",
                      "They failed to agree → Their failure to reach an agreement…"]},
        {"id": "hedging", "titulo": "Suavizar afirmaciones (hedging)",
         "texto": "En contextos formales se evita sonar absoluto. Estas palabras matizan lo que dices.",
         "ejemplos": ["tend to, seem to, appear to", "arguably, presumably, to some extent", "It could be argued that…"]},
        {"id": "conectores", "titulo": "Conectores formales",
         "texto": "Aprende el significado y la puntuación: muchos van al inicio de la oración seguidos de coma.",
         "ejemplos": ["Contraste: however, nevertheless, whereas, although", "Adición: furthermore, moreover, in addition",
                      "Consecuencia: therefore, consequently, as a result"]},
    ],
    "C2": [
        {"id": "precision", "titulo": "Precisión: el verbo exacto",
         "texto": "En C2 se elige la palabra que expresa exactamente la actitud o el grado.",
         "ejemplos": ["say (neutro) · claim (sin pruebas) · allege (acusación) · assert (con firmeza)",
                      "look · glance (rápido) · stare (fijo) · glare (con enojo) · peer (con dificultad)",
                      "walk · stroll (paseando) · stride (pasos largos) · stagger (tambaleando)"]},
        {"id": "extremos", "titulo": "Adjetivos extremos y sus adverbios",
         "texto": "Los adjetivos extremos no se usan con «very»: van con absolutely, utterly, completely.",
         "ejemplos": ["very cold → absolutely freezing", "very tired → utterly exhausted",
                      "very bad → absolutely awful · very good → absolutely fantastic"]},
        {"id": "polisemia", "titulo": "Una palabra, muchos sentidos",
         "texto": "Las palabras más comunes tienen significados poco evidentes. En C2 importan tanto como las raras.",
         "ejemplos": ["run a company (dirigir), run out of (quedarse sin), a run in your pantyhose (carrera en las medias)",
                      "address a problem (abordar), a sharp mind / a sharp increase"]},
        {"id": "bre-ame", "titulo": "Inglés británico y americano",
         "texto": "Reconoce ambas variantes y sé consistente en lo que escribes. Taap usa el inglés de EE. UU.",
         "ejemplos": ["flat / apartment, lift / elevator, queue / line", "colour / color, organise / organize, travelled / traveled"]},
        {"id": "estilo", "titulo": "Estructuras de énfasis",
         "texto": "Palabras que activan la inversión o el énfasis, típicas de escritos y discursos.",
         "ejemplos": ["Never have I seen… · Little did I know… · Not only… but also…",
                      "What I need is… · It was John who…"]},
    ],
}

NIVELES = list(POR_NIVEL)
TODAS = {r["id"]: {**r, "nivel": nv} for nv, rs in POR_NIVEL.items() for r in rs}
TODAS.update({r["id"]: {**r, "nivel": "General"} for r in GENERALES})

# Falsos amigos: aviso en la tarjeta cuando aparece la palabra.
FALSOS_AMIGOS = {
    "actually": "No es «actualmente» (= currently). Significa «en realidad».",
    "actual": "No es «actual» (= current). Significa «real, verdadero».",
    "embarrassed": "No es «embarazada» (= pregnant). Significa «avergonzado».",
    "library": "No es «librería» (= bookstore). Significa «biblioteca».",
    "realize": "No es «realizar» (= carry out). Significa «darse cuenta».",
    "sensible": "No es «sensible» (= sensitive). Significa «sensato».",
    "exit": "No es «éxito» (= success). Significa «salida».",
    "success": "Significa «éxito» (no confundir con «suceso» = event).",
    "assist": "No es «asistir a» (= attend). Significa «ayudar».",
    "attend": "Significa «asistir a» (un evento), no «atender».",
    "carpet": "No es «carpeta» (= folder). Significa «alfombra».",
    "constipated": "No es «estar constipado» (= to have a cold). Significa «estreñido».",
    "fabric": "No es «fábrica» (= factory). Significa «tela».",
    "large": "No es «largo» (= long). Significa «grande».",
    "introduce": "No es «introducir» (= insert). Significa «presentar a alguien».",
    "eventually": "No es «eventualmente». Significa «finalmente, al final».",
    "pretend": "No es «pretender» (= intend). Significa «fingir».",
    "argument": "Además de «argumento», muy a menudo significa «discusión, pelea».",
    "career": "No es «carrera universitaria» (= degree). Significa «trayectoria profesional».",
    "college": "No es «colegio» (= school). Significa «universidad / instituto superior».",
    "commodity": "No es «comodidad» (= comfort). Significa «materia prima, mercancía».",
    "deception": "No es «decepción» (= disappointment). Significa «engaño».",
    "molest": "No es «molestar» (= bother). Significa «abusar sexualmente».",
    "parents": "No es «parientes» (= relatives). Significa «padres».",
    "record": "No es «recordar» (= remember). Significa «grabar» o «registro».",
    "lecture": "No es «lectura» (= reading). Significa «clase magistral, conferencia».",
    "resume": "No es «resumir» (= summarize). Significa «reanudar».",
    "sympathetic": "No es «simpático» (= nice). Significa «comprensivo, compasivo».",
    "casualty": "No es «casualidad» (= coincidence). Significa «víctima, baja».",
    "compromise": "No es «compromiso» (= commitment). Significa «acuerdo con concesiones, ceder».",
    "disgust": "No es «disgusto» (= upset). Significa «asco».",
    "ignore": "No es «ignorar» en el sentido de no saber (= not know). Significa «no hacer caso».",
    "terrific": "No es «terrorífico». Significa «estupendo».",
    "rope": "No es «ropa» (= clothes). Significa «cuerda».",
}


def regla_para(formas):
    """Regla más útil para una palabra según sus formas (para enlazar desde la tarjeta o el reto)."""
    if not formas:
        return None
    t = formas.get("t")
    if t == "verbo":
        return "irregulares" if formas.get("irregular") else "pasado-ed"
    if t == "sustantivo":
        pl = formas.get("pl")
        if not pl:
            return "incontables"
        if pl.endswith(("ies", "es")) and not pl.endswith("ves"):
            return "plural"
        return None if pl.endswith("s") and not pl.endswith("ves") else "plural-irregular"
    if t == "adjetivo":
        return "comparativos"
    return None


def resumen(rid):
    r = TODAS.get(rid)
    return {"id": rid, "titulo": r["titulo"], "texto": r["texto"], "nivel": r["nivel"]} if r else None
