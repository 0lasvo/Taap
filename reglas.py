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

# ---------------- Más a fondo ----------------
# Contenido ampliado de cada regla (se muestra en «Más a fondo» en la página de Reglas):
#   detalle: matices, excepciones y el porqué · errores: (mal, bien) típicos de hispanohablantes · truco: para recordarla.
# Las tarjetas y los retos solo muestran el título y el texto corto.
GENERALES += [
    {"id": "g-profundidad", "titulo": "Saber una palabra es más que su traducción",
     "texto": "Conocer una palabra de verdad es saber cómo suena, cómo se escribe, qué significa en cada contexto, "
              "con qué palabras se combina y en qué situaciones se usa. La traducción es solo el primer paso.",
     "ejemplos": ["Significado: «run» = correr, pero también dirigir (run a business) y funcionar (the engine is running)",
                  "Gramática: «advice» es incontable → some advice, no «an advice»",
                  "Combinaciones: «make a mistake», no «do a mistake»",
                  "Registro: «kids» (informal) / «children» (neutro) / «offspring» (formal)"]},
    {"id": "g-calificar", "titulo": "Califica con honestidad (Otra vez · Difícil · Bien · Fácil)",
     "texto": "El repaso espaciado solo funciona si tu calificación refleja lo que de verdad pasó. Si te mientes "
              "para avanzar más rápido, la palabra vuelve cuando ya la olvidaste.",
     "ejemplos": []},
    {"id": "g-lectura", "titulo": "Lee mucho y a tu nivel",
     "texto": "Las tarjetas te dan el primer contacto; la lectura te da los otros 10 o 15 encuentros que necesita "
              "una palabra para quedarse. Lee textos donde entiendas casi todo.",
     "ejemplos": []},
    {"id": "g-sonidos", "titulo": "Los sonidos que el español no tiene",
     "texto": "Muchas palabras «no se entienden» al escucharlas porque tienen sonidos que en español no existen. "
              "Si aprendes a distinguirlos, el inglés hablado se vuelve mucho más claro.",
     "ejemplos": ["ship /ɪ/ vs sheep /iː/ · full /ʊ/ vs fool /uː/", "cat /æ/ vs cut /ʌ/ vs cart /ɑː/",
                  "think /θ/ (lengua entre los dientes) vs this /ð/", "very /v/ (labio con dientes) vs berry /b/"]},
    {"id": "g-atascadas", "titulo": "Ataca las palabras atascadas",
     "texto": "Si una palabra falla una y otra vez, repetirla igual no sirve: cambia la forma de aprenderla. "
              "Taap las marca como «Atascadas» en la lista de palabras.",
     "ejemplos": []},
    {"id": "g-interferencia", "titulo": "No aprendas juntas palabras que se parecen",
     "texto": "Si aprendes el mismo día dos palabras muy parecidas (lend / borrow, affect / effect), el cerebro "
              "las mezcla. Aprende bien una y, días después, la otra comparándola con la primera.",
     "ejemplos": ["Primero «borrow» (pedir prestado); cuando ya sea sólida, «lend» (prestar)",
                  "Contraste en una sola frase: Can you lend me your pen? / Can I borrow your pen?"]},
]

PROFUNDO = {
    # ----- Cómo aprender -----
    "g-recordar": {
        "detalle": ["Se llama «efecto de evocación» (testing effect): cada vez que sacas una palabra de tu memoria, el "
                    "camino hacia ella se hace más fuerte. Ver la respuesta no fortalece casi nada.",
                    "Fallar también ayuda: intentar recordar, equivocarte y luego ver la respuesta fija mejor que "
                    "ver la respuesta sin intentarlo.",
                    "Date 3 a 5 segundos de esfuerzo real. Si no sale, voltea: más tiempo casi no aporta.",
                    "Recordar la palabra en inglés a partir del español (producir) es más difícil y más útil que al revés."],
        "errores": [("Voltear la tarjeta en cuanto aparece", "Decir la respuesta (aunque sea mal) y después voltear"),
                    ("Releer listas de palabras", "Taparte la traducción y ponerte a prueba")],
        "truco": "Si no te costó nada recordarla, casi no aprendiste nada en ese repaso."},
    "g-repasos": {
        "detalle": ["La curva del olvido: sin repasar, a las 24 horas se pierde gran parte de lo nuevo. Cada repaso "
                    "a tiempo aplana la curva y alarga el siguiente intervalo (1 día → 3 → 8 → 20…).",
                    "Un repaso atrasado unos días no es grave, pero varias semanas sin repasar te obligan a volver a "
                    "aprender muchas palabras.",
                    "Si vuelves tras una pausa larga con cientos de repasos: pon 0 nuevas por día hasta ponerte al "
                    "día y haz un bloque fijo de repasos diarios (por ejemplo 100)."],
        "errores": [("Agregar nuevas cuando hay repasos acumulados", "Primero repasos; nuevas solo si te sobra tiempo")],
        "truco": "Piensa en los repasos como los intereses de una deuda: si no los pagas hoy, mañana son más."},
    "g-pocas": {
        "detalle": ["Cálculo útil: cada nueva diaria acaba generando unos 8–10 repasos diarios. Con 15 nuevas "
                    "tendrás unos 120–150 repasos al día tras unas semanas (unos 20–25 minutos).",
                    "La constancia gana a la intensidad: 10 nuevas los 365 días son más que 50 durante dos semanas "
                    "y luego abandonar.",
                    "Ajusta el número a tu tiempo real, no a tu entusiasmo del primer día."],
        "truco": "Si los repasos del día te toman más de 30 minutos, baja las nuevas una semana."},
    "g-frecuencia": {
        "detalle": ["Cobertura aproximada: las 1.000 palabras más comunes cubren cerca del 80 % de una conversación "
                    "y unas 3.000 cubren alrededor del 95 % de un texto general. Para leer con comodidad hace falta "
                    "conocer ~98 % de las palabras de un texto (unas 8.000–9.000 familias de palabras en novelas).",
                    "Las palabras raras aparecen poco, así que se olvidan aunque las estudies: dales prioridad solo "
                    "cuando las necesites (trabajo, estudios, un tema que te guste).",
                    "Excepción: el vocabulario de TU vida (tu profesión, tus aficiones) vale oro aunque no sea "
                    "frecuente. Agrégalo como palabra propia en «Palabras»."],
        "truco": "Pregúntate: «¿la voy a ver o usar este mes?». Si no, puede esperar."},
    "g-contexto": {
        "detalle": ["Una frase da al cerebro varias pistas para recuperar la palabra: la situación, las palabras de "
                    "alrededor, la emoción. Una palabra suelta tiene una sola pista.",
                    "Hazla personal y concreta: «I can't afford a new laptop» se recuerda más que «He can't afford it».",
                    "Copia frases reales de lo que lees o escuchas: así aprendes también la gramática que la rodea.",
                    "En Taap puedes guardar «Mi frase» en cada tarjeta: aparece cuando vuelve la palabra."],
        "errores": [("Frases genéricas: «This is a table»", "Frases tuyas: «My desk is covered in papers»")],
        "truco": "Frase = quién + hace qué + cuándo o dónde. Si sale alguien que conoces, mejor."},
    "g-chunks": {
        "detalle": ["Una collocation es una combinación que los nativos siempre usan junta. No hay lógica: se dice "
                    "«fast food» pero no «quick food», «heavy rain» pero no «strong rain».",
                    "Tipos frecuentes: verbo + sustantivo (take a photo), adjetivo + sustantivo (strong coffee), "
                    "adverbio + adjetivo (deeply sorry), verbo + preposición (depend on).",
                    "Los chunks también son frases enteras: «How's it going?», «It depends», «I'm not sure about "
                    "that». Aprenderlas completas te hace hablar más rápido."],
        "errores": [("do a photo", "take a photo"), ("say a lie", "tell a lie"), ("make a question", "ask a question"),
                    ("win money (trabajando)", "earn money (win = ganar un premio)")],
        "truco": "Cuando busques una palabra, anota también la palabra con la que suele ir."},
    "g-voz": {
        "detalle": ["La sílaba acentuada se dice más fuerte, más larga y más aguda, y las demás se reducen. Si "
                    "acentúas mal, aunque pronuncies bien cada sonido, no te entienden.",
                    "La vocal de las sílabas sin acento suele ser la schwa /ə/, un sonido neutro y corto: "
                    "banana /bəˈnænə/, about /əˈbaʊt/.",
                    "Repite imitando la melodía completa, no solo los sonidos (eso es el Shadowing de Práctica).",
                    "Si te cuesta entender la voz, empieza con «Voz fácil» y sube a «Difícil» cuando la entiendas sin esfuerzo."],
        "errores": [("comfortable «com-for-TA-ble»", "/ˈkʌmf.tə.bəl/: 3 sílabas, acento en la 1ª"),
                    ("vegetable «ve-ge-TA-ble»", "/ˈvedʒ.tə.bəl/"), ("hotel «JO-tel»", "/hoʊˈtel/: acento en la 2ª")],
        "truco": "Da un golpecito en la mesa en la sílaba fuerte mientras repites la palabra."},
    "g-familias": {
        "detalle": ["Una familia es la palabra base y sus derivadas con prefijos y sufijos. El vocabulario se mide "
                    "en familias porque, si conoces una palabra, reconoces sus parientes.",
                    "El acento puede moverse dentro de la familia: PHOtograph, phoTOgrapher, photoGRAPHic.",
                    "Algunas familias cambian la ortografía: pronounce → pronunciation (no «pronounciation»), "
                    "explain → explanation, maintain → maintenance."],
        "truco": "Al aprender un sustantivo, busca el verbo y el adjetivo de la misma familia."},
    "g-producir": {
        "detalle": ["El vocabulario receptivo (lo que entiendes) siempre es mayor que el productivo (lo que usas). "
                    "Es normal entender 3.000 palabras y usar la mitad.",
                    "Para pasar una palabra de receptiva a productiva tienes que sacarla tú: escribirla, decirla, "
                    "usarla en una frase. Elegir entre opciones no basta.",
                    "En los Retos, «Escribir», «Dictado» y «Formas» entrenan la producción; «Traducción» y "
                    "«Emparejar», el reconocimiento."],
        "truco": "Una palabra es tuya cuando la usas sin pensarla en una conversación."},
    "g-usar": {
        "detalle": ["Ideas rápidas: un mensaje a un amigo, una nota en el Registro del día, describir en voz alta lo "
                    "que haces («I'm struggling to…»), un comentario en inglés en una red social.",
                    "Un diario corto con las palabras de la semana es una de las técnicas más eficaces.",
                    "Hablar solo cuenta: piensa en voz alta en inglés mientras cocinas o caminas."],
        "truco": "Elige 3 palabras nuevas por la mañana y úsalas antes de dormir."},
    "g-corto": {
        "detalle": ["La atención baja mucho tras 20–25 minutos de tarjetas: más tiempo rinde menos por minuto.",
                    "Repartir la práctica en varios días gana a concentrarla en uno (estudiar «de atracón») para "
                    "la memoria a largo plazo.",
                    "Mientras duermes, el cerebro consolida lo aprendido: dormir poco borra parte de lo que estudiaste.",
                    "Combina: tarjetas 10–15 min + un reto corto + algo de lectura o escucha."],
        "truco": "Usa el Pomodoro: un bloque de 25 minutos bien enfocado vale más que una hora con distracciones."},
    "g-profundidad": {
        "detalle": ["Forma: cómo se pronuncia, dónde va el acento y cómo se escribe.",
                    "Significado: el principal y los otros sentidos frecuentes; sus sinónimos y su contrario.",
                    "Uso: con qué palabras se combina, qué preposición lleva, si es contable o no, si es formal, "
                    "informal, ofensiva o anticuada.",
                    "No tienes que aprenderlo todo de golpe: cada repaso y cada encuentro leyendo añade una capa."],
        "truco": "Cuando una palabra te parezca «fácil», busca un segundo significado: casi siempre lo tiene."},
    "g-calificar": {
        "detalle": ["Otra vez: no la recordaste o la recordaste mal. Vuelve a salir en la misma sesión.",
                    "Difícil: la recordaste, pero con mucho esfuerzo o tardando. El intervalo crece poco.",
                    "Bien: la recordaste tras pensar un momento. Es la respuesta normal y debería ser la mayoría.",
                    "Fácil: salió al instante, sin esfuerzo. Úsalo con moderación: alarga mucho el intervalo.",
                    "Si aciertas más del 95 %, tus repasos son demasiado fáciles; si aciertas menos del 80 %, "
                    "estás agregando demasiadas nuevas."],
        "errores": [("Marcar «Bien» porque «casi» la sabías", "Si te equivocaste, es «Otra vez», aunque fuera por poco"),
                    ("Marcar «Fácil» casi siempre", "«Bien» es el botón por defecto")],
        "truco": "Pregúntate: «¿la habría entendido en una conversación real?». Si no, no es «Bien»."},
    "g-lectura": {
        "detalle": ["Lectura extensiva: mucho texto fácil, por placer, sin diccionario a cada línea. Construye "
                    "vocabulario y fluidez.",
                    "Lectura intensiva: un texto corto y difícil, analizando cada palabra. Es útil, pero cansa y avanza poco.",
                    "Para la extensiva, el texto debe ser fácil: si hay más de 1 o 2 palabras desconocidas por línea, "
                    "baja de nivel (graded readers, noticias simplificadas, las Lecturas de Práctica).",
                    "No busques todas las palabras: adivina por el contexto y busca solo las que se repiten o te "
                    "impiden entender."],
        "truco": "Regla de los 5 dedos: si en una página hay 5 palabras que no conoces, es demasiado difícil para leer por placer."},
    "g-sonidos": {
        "detalle": ["Vocales largas y cortas: el inglés tiene unas 12 vocales (más los diptongos) contra 5 del "
                    "español. /iː/ es larga y tensa (sheep); /ɪ/ es corta y relajada, casi una «e» (ship).",
                    "Schwa /ə/: la vocal más frecuente del inglés. Aparece en sílabas sin acento: the, a, to "
                    "(«go to school» suena /tə/), about, problem.",
                    "Consonantes finales: el inglés las pronuncia (cat, dog, worked), también en grupo (texts, "
                    "months). Si las omites, cambias la palabra.",
                    "La s inicial no lleva «e»: school /skuːl/, no «eschool»; Spain, student, street.",
                    "/h/ es suave, como una «j» muy débil (house, hello); la «j» española fuerte suena rara.",
                    "/ʃ/ (she, shop) no es /tʃ/ (cheap, chop): ship ≠ chip."],
        "errores": [("«eschool», «espeak»", "school, speak (sin «e» al principio)"),
                    ("beach con /ɪ/ corta", "beach con /iː/ larga (corta suena a una palabrota)"),
                    ("sheet con /ɪ/ corta", "sheet con /iː/ larga (mismo problema)")],
        "truco": "Para /iː/ sonríe tensando los labios; para /ɪ/ relaja la boca como si estuvieras cansado."},
    "g-atascadas": {
        "detalle": ["Crea una imagen absurda que una el sonido con el significado (método de la palabra clave): "
                    "«sew» (coser) suena como «so»: imagina a alguien cosiendo y diciendo «so, so, so…».",
                    "Busca la raíz: muchas palabras «raras» vienen del latín y se parecen al español "
                    "(ubiquitous ↔ ubicuo, lucid ↔ lúcido).",
                    "Cambia la frase de ejemplo por una tuya, más emocional o graciosa.",
                    "Si dos palabras se pelean entre sí, suspende una (ver «No aprendas juntas palabras que se parecen»).",
                    "Si aun así no entra y no la necesitas ahora, suspéndela: no todas valen el esfuerzo hoy."],
        "truco": "Cuanto más absurda sea la imagen mental, mejor se recuerda."},
    "g-interferencia": {
        "detalle": ["Se llama interferencia: los recuerdos parecidos compiten entre sí y se confunden.",
                    "Pasa con palabras de forma parecida (desert / dessert), de significado parecido (lend / borrow) "
                    "y con contrarios (left / right, buy / sell).",
                    "Cuando ya domines una, aprende la otra en contraste directo, con una frase que muestre la diferencia."],
        "truco": "desert / dessert: el postre (dessert) lleva dos «s» porque siempre quieres repetir."},
    # ----- A1 -----
    "plural": {
        "detalle": ["Cómo suena: /s/ tras sonidos sordos (cats, books), /z/ tras sonoros (dogs, days) y /ɪz/ tras "
                    "s, z, sh, ch, x, ge (buses, watches, oranges), que agrega una sílaba.",
                    "Terminadas en -o: la mayoría solo -s (photos, pianos, radios); algunas comunes llevan -es: "
                    "potatoes, tomatoes, heroes, echoes.",
                    "Los nombres propios terminados en -y solo llevan -s: the Kennedys, two Marys."],
        "errores": [("two book", "two books (con número, siempre plural)"), ("citys", "cities"), ("tomatos", "tomatoes")],
        "truco": "Si al decir el plural agregas una sílaba (bus-es, watch-es), casi seguro se escribe -es."},
    "plural-irregular": {
        "detalle": ["Iguales en singular y plural: sheep, fish, deer, series, species, aircraft.",
                    "Siempre en plural (no tienen singular): clothes, jeans, pants, glasses, scissors, police. "
                    "Llevan el verbo en plural: My jeans are new. The police are coming.",
                    "Algunas en -f solo agregan -s: roofs, chiefs, beliefs, chefs, cliffs.",
                    "Plurales latinos y griegos en textos formales: criterion → criteria, phenomenon → phenomena, "
                    "analysis → analyses, crisis → crises."],
        "errores": [("childrens, peoples (por «personas»)", "children, people (ya son plurales)"),
                    ("the police is", "the police are"), ("a jean", "a pair of jeans")],
        "truco": "people ya es plural: «two people»; «persons» solo se ve en textos legales."},
    "a-an": {
        "detalle": ["Importa el sonido, no la letra. La «u» puede sonar /juː/ (a university, a uniform, a useful "
                    "tool) o /ʌ/ (an umbrella, an uncle).",
                    "h muda: an hour, an honest man, an honor, an heir. h que suena: a house, a hotel, a happy kid.",
                    "Siglas que se deletrean: an FBI agent (/ef/), an MBA, an X-ray; pero a UFO (/juː/).",
                    "«one» suena /wʌn/: a one-way street."],
        "errores": [("a hour", "an hour"), ("an university", "a university"), ("an European", "a European")],
        "truco": "Dilo en voz alta: si la palabra empieza con sonido de vocal, el «an» sale solo para que no choquen."},
    "tercera": {
        "detalle": ["La -s va solo en el presente simple afirmativo con he / she / it o un sustantivo singular "
                    "(my mother works).",
                    "En negativas y preguntas la -s pasa al auxiliar: She doesn't work (no «doesn't works»); "
                    "Does he like it? (no «Does he likes»).",
                    "Los modales nunca llevan -s: she can, he must, it will.",
                    "Se pronuncia igual que el plural: works /s/, plays /z/, watches /ɪz/."],
        "errores": [("She work here", "She works here"), ("He doesn't likes", "He doesn't like"),
                    ("She cans swim", "She can swim"), ("My family live (inglés de EE. UU.)", "My family lives")],
        "truco": "Una sola -s por frase: si ya está en does / doesn't, el verbo va sin -s."},
    "adjetivos": {
        "detalle": ["Con varios adjetivos hay un orden: opinión · tamaño · edad · forma · color · origen · material · "
                    "propósito + sustantivo: a beautiful big old round red Italian wooden dining table.",
                    "Después de be, look, seem, feel, smell, taste el adjetivo va solo: She looks tired. The soup "
                    "smells good (no «well»).",
                    "Un sustantivo puede hacer de adjetivo y tampoco va en plural: a shoe store, a ten-dollar bill, "
                    "a five-year-old boy."],
        "errores": [("a car red", "a red car"), ("two differents options", "two different options"),
                    ("a ten-years-old boy", "a ten-year-old boy")],
        "truco": "Orden de los adjetivos: OSASCOMP (Opinion, Size, Age, Shape, Colour, Origin, Material, Purpose)."},
    "incontables": {
        "detalle": ["Incontables típicos que en español sí se cuentan: information, advice, news, furniture, "
                    "luggage / baggage, equipment, homework, research, evidence, progress, knowledge, traffic, "
                    "work (trabajo).",
                    "Llevan el verbo en singular: The news is good. Your advice was helpful.",
                    "Cuantificadores: much (incontable) / many (contable); little / few; an amount of / a number of. "
                    "some, any, a lot of y plenty of sirven para los dos.",
                    "Para contarlos, usa una unidad: a piece of news, a slice of bread, a cup of coffee, "
                    "a piece of furniture, a bottle of water.",
                    "Algunas son contables o no según el sentido: coffee (el café) / two coffees (dos tazas); "
                    "paper (papel) / a paper (un periódico o artículo); time (tiempo) / three times (veces)."],
        "errores": [("an information", "some information / a piece of information"), ("the news are", "the news is"),
                    ("many furnitures", "a lot of furniture"), ("a work (un empleo)", "a job")],
        "truco": "Si en inglés no puedes ponerle un número delante (two advices ✗), usa «some» o «a piece of»."},
    # ----- A2 -----
    "pasado-ed": {
        "detalle": ["Negativas y preguntas usan did + verbo base, sin -ed: I didn't work. Did you finish? "
                    "(no «didn't worked», no «did you finished»).",
                    "Verbos en -c agregan k: panic → panicked, picnic → picnicked.",
                    "La duplicación depende del acento: preFER → preferred, pero OFfer → offered; "
                    "beGIN → beginning, pero LISten → listening.",
                    "En inglés británico sí se duplica la -l: travelled, cancelled. Las dos formas son correctas según la variante."],
        "errores": [("I didn't went", "I didn't go"), ("studyed", "studied"), ("stoped", "stopped"),
                    ("planed (por «planeado»)", "planned")],
        "truco": "Con did ya marcaste el pasado: el verbo vuelve a su forma base."},
    "pronunciacion-ed": {
        "detalle": ["Sonidos sordos (la garganta no vibra): /p/, /k/, /s/, /ʃ/, /tʃ/, /f/, /θ/. Después de ellos el "
                    "-ed suena /t/: hoped, laughed, missed, washed, watched.",
                    "Sonidos sonoros (la garganta vibra) y vocales → /d/: called, robbed, used, enjoyed, judged.",
                    "Solo la /t/ y la /d/ finales agregan la sílaba /ɪd/: started, decided, waited, ended.",
                    "Algunos adjetivos en -ed siempre suenan /ɪd/: naked, wicked, beloved, learned (sabio), "
                    "aged (anciano): an aged man /ˈeɪdʒɪd/."],
        "errores": [("work-ed (2 sílabas)", "workt (1 sílaba)"), ("ask-ed", "askt"), ("liv-ed", "livd")],
        "truco": "Pon la mano en la garganta: si vibra en el último sonido del verbo, el -ed es /d/; si no, /t/."},
    "irregulares": {
        "detalle": ["Los ~100 irregulares más comunes son también los verbos más usados del idioma: aprenderlos rinde muchísimo.",
                    "-ew / -own: know · knew · known, grow · grew · grown, throw · threw · thrown, fly · flew · flown.",
                    "Pasado = participio con -t: sleep · slept, keep · kept, feel · felt, leave · left, mean · meant.",
                    "Pasado = participio con -d: say · said, pay · paid, tell · told, sell · sold, hear · heard, make · made.",
                    "Muy irregulares y muy frecuentes: go · went · gone, be · was/were · been, do · did · done, see · saw · seen.",
                    "«read» se escribe igual pero suena distinto: read /riːd/ · read /red/ · read /red/."],
        "errores": [("I have went", "I have gone"), ("I seen it", "I saw it / I have seen it"),
                    ("brang, brung", "brought"), ("teached", "taught")],
        "truco": "Recita los grupos en voz alta con ritmo, como una canción: «sing-sang-sung, ring-rang-rung, drink-drank-drunk»."},
    "gerundio": {
        "detalle": ["Usos del -ing: tiempos continuos (I'm reading), como sustantivo (Swimming is fun) y después de "
                    "preposición (before leaving, interested in learning).",
                    "Después de una preposición SIEMPRE va -ing, nunca el infinitivo: thank you for coming, "
                    "I'm good at cooking, I look forward to seeing you.",
                    "Verbos de estado que casi no se usan en continuo: know, like, love, want, need, believe, own, "
                    "understand: I know her (no «I'm knowing her»).",
                    "-c → -cking: picnic → picnicking, panic → panicking."],
        "errores": [("writting, comming", "writing, coming"), ("I'm wanting a coffee", "I want a coffee"),
                    ("before to leave", "before leaving")],
        "truco": "¿Hay una preposición justo antes? Entonces -ing."},
    "comparativos": {
        "detalle": ["Para comparar se usa «than»: She's taller than me. Igualdad con «as … as»: as tall as, not as expensive as.",
                    "Los adjetivos de 2 sílabas que no terminan en -y suelen ir con more: more modern, more careful. "
                    "Algunos aceptan las dos formas: quieter / more quiet, simpler / more simple.",
                    "Para intensificar: much / far / a lot + comparativo (much bigger, far more expensive). "
                    "Para matizar: a bit / slightly (a bit cheaper).",
                    "«the + comparativo, the + comparativo»: The more you practice, the better you get.",
                    "far tiene dos formas: farther (distancia física) / further (distancia o «adicional»: further information)."],
        "errores": [("more bigger", "bigger"), ("more good", "better"), ("the most fast", "the fastest"),
                    ("taller that me", "taller than me")],
        "truco": "Nunca juntes «more» y «-er»: es uno u otro."},
    "adverbios-ly": {
        "detalle": ["Los adverbios de modo describen verbos (She drives carefully); los adjetivos describen "
                    "sustantivos (a careful driver).",
                    "Algunas palabras en -ly son adjetivos, no adverbios: friendly, lovely, lonely, ugly, silly, "
                    "likely. Para el adverbio: in a friendly way.",
                    "Pares con significado distinto: hard (duro) / hardly (apenas); late (tarde) / lately "
                    "(últimamente); near (cerca) / nearly (casi); high / highly (muy, altamente).",
                    "Los de frecuencia van antes del verbo principal (I always eat…) pero después de be (She is always late)."],
        "errores": [("He speaks English very good", "He speaks English very well"), ("I work hardly", "I work hard"),
                    ("She talked friendly", "She talked in a friendly way")],
        "truco": "well es el adverbio de good; pero «I'm well» (estoy bien de salud) también es correcto."},
    # ----- B1 -----
    "participio": {
        "detalle": ["El present perfect (have/has + participio) une el pasado con el presente: experiencias (I've "
                    "been to Mexico), algo que empezó y sigue (I've lived here for 5 years) o un resultado actual "
                    "(I've lost my keys → ahora no las tengo).",
                    "Pasado simple: acción terminada en un momento concreto. Si dices CUÁNDO (yesterday, in 2020, "
                    "last week, ago), usa el pasado simple, nunca el present perfect.",
                    "for = duración (for two hours, for years); since = punto de inicio (since Monday, since 2019).",
                    "Past perfect (had + participio): una acción anterior a otra del pasado.",
                    "El participio también forma la voz pasiva: The house was built in 1990. English is spoken here."],
        "errores": [("I have seen him yesterday", "I saw him yesterday"), ("I live here since 2020", "I've lived here since 2020"),
                    ("I have been in Paris last year", "I was in Paris last year"), ("since three years", "for three years")],
        "truco": "Si la frase tiene una fecha o un «ago», olvídate del have."},
    "gerundio-infinitivo": {
        "detalle": ["Más verbos + -ing: admit, consider, deny, imagine, miss, practice, risk, can't stand, "
                    "can't help, it's worth, there's no point in.",
                    "Más verbos + to: agree, afford, arrange, choose, expect, fail, learn, manage, offer, refuse, seem, tend.",
                    "Verbo + persona + to: want / ask / tell / expect / allow someone to do: I want you to come "
                    "(no «I want that you come»).",
                    "Con las dos formas y casi sin cambio: begin, start, continue, like, love, hate, prefer.",
                    "Con cambio de significado: try to do (intentar) / try doing (probar algo para ver si funciona); "
                    "forget to do (olvidar hacerlo) / forget doing (olvidar que lo hiciste); regret to tell "
                    "(lamentar informar) / regret telling (arrepentirse de haberlo dicho).",
                    "make y let van con el verbo sin «to»: She made me laugh. Let me help."],
        "errores": [("I want that you come", "I want you to come"), ("I enjoy to read", "I enjoy reading"),
                    ("She made me to wait", "She made me wait"),
                    ("I'm looking forward to see you", "I'm looking forward to seeing you")],
        "truco": "Los verbos que miran al futuro (want, hope, plan, decide) suelen ir con «to»; los que hablan de "
                 "algo que ya pasa o existe (enjoy, finish, avoid) suelen ir con -ing."},
    "phrasal": {
        "detalle": ["Separables (el objeto puede ir en medio): turn on/off, pick up, put on, take off, give back, "
                    "call off, fill in, look up. Con pronombre, OBLIGATORIO en medio: pick it up.",
                    "Inseparables (el objeto siempre va después): look after, look for, get over, run into, come across, "
                    "deal with: look after them.",
                    "Los de tres palabras son inseparables: look forward to, get along with, run out of, come up with, put up with.",
                    "Intransitivos (sin objeto): wake up, grow up, give up, break down (averiarse), show up (aparecer).",
                    "La partícula da pistas: up = completar o aumentar (eat up, speed up); out = hasta el final o "
                    "hacia fuera (sell out, find out); off = separarse o cancelar (take off, call off); "
                    "on = continuar (go on, carry on)."],
        "errores": [("pick up it", "pick it up"), ("look the kids after", "look after the kids"),
                    ("I look forward to hear from you", "I look forward to hearing from you")],
        "truco": "Aprende cada phrasal verb con un sinónimo de una sola palabra: put off = postpone, find out = discover."},
    "make-do": {
        "detalle": ["Más con make: make a plan, make progress, make friends, make an appointment, make a suggestion, "
                    "make a complaint, make sure, make sense, make the bed, make up your mind.",
                    "Más con do: do research, do the shopping, do the laundry, do damage, do harm, do well / badly, "
                    "do someone a favor, do your hair, do a course.",
                    "Para actividades sin especificar se usa do + something / anything / nothing / what: "
                    "What are you doing? I didn't do anything."],
        "errores": [("do a mistake", "make a mistake"), ("make homework", "do homework"), ("do a decision", "make a decision"),
                    ("make sport", "do sport / play sports")],
        "truco": "Si el resultado es algo que antes no existía (un plan, un ruido, un pastel), es make."},
    "ed-ing": {
        "detalle": ["El -ing es la causa; el -ed, el efecto en la persona: The class is boring (causa) → "
                    "the students are bored (efecto).",
                    "Más pares: excited / exciting, embarrassed / embarrassing, surprised / surprising, "
                    "disappointed / disappointing, frightened / frightening, annoyed / annoying, "
                    "relaxed / relaxing, worried / worrying.",
                    "Una persona también puede ser -ing: He's boring = es aburrido (aburre a los demás)."],
        "errores": [("I'm boring (por «estoy aburrido»)", "I'm bored"),
                    ("I'm very interesting in music", "I'm very interested in music"),
                    ("It was a very excited game", "It was a very exciting game")],
        "truco": "«I'm boring» es una confesión, no un estado de ánimo."},
    "falsos-amigos": {
        "detalle": ["La pestaña «Falsos amigos» tiene la lista completa; cuando aparecen en una tarjeta o un reto, Taap te avisa.",
                    "Hay falsos amigos «parciales»: «argument» significa argumento, pero muy a menudo «discusión»; "
                    "«discuss» es hablar de un tema, no pelear.",
                    "Muchos cognados sí son amigos de verdad: important, possible, family, problem, natural. No "
                    "desconfíes de todos: sospecha solo cuando el significado no encaje en la frase."],
        "errores": [("I'm embarrassed (por «embarazada»)", "I'm pregnant"),
                    ("Actually I work in a bank (por «actualmente»)", "Currently I work in a bank"),
                    ("I want to assist to the meeting", "I want to attend the meeting")],
        "truco": "Si la traducción literal da una frase rara, sospecha de un falso amigo."},
    "preposiciones-tiempo": {
        "detalle": ["Sin preposición delante de this, next, last, every, tomorrow, yesterday: I'll see you next "
                    "Monday (no «on next Monday»), I go every day.",
                    "Excepciones: at night, pero in the morning / afternoon / evening; at the weekend (británico) = "
                    "on the weekend (americano); at Christmas (la temporada) / on Christmas Day (el día).",
                    "in + periodo en el futuro = «dentro de»: I'll be back in ten minutes.",
                    "on time (puntual) ≠ in time (a tiempo, con margen)."],
        "errores": [("in Monday", "on Monday"), ("on next week", "next week"), ("in the night", "at night"),
                    ("at 2020", "in 2020")],
        "truco": "Pirámide: in (lo más grande: años, meses) → on (días) → at (lo más pequeño: horas exactas)."},
    # ----- B2 -----
    "sufijos": {
        "detalle": ["Sustantivos de persona: -er / -or (teacher, actor), -ist (artist, scientist), -ee (employee: "
                    "quien recibe la acción), -ian (musician).",
                    "-tion, -sion, -ic y -ity llevan el acento a la sílaba anterior: eDUcate → educAtion, "
                    "ECOnomy → ecoNOmic, PERsonal → persoNALity.",
                    "-ful y -less son opuestos (careful / careless, useful / useless), pero no siempre existe el "
                    "par: «beautiful» no tiene «beautiless».",
                    "La ortografía cambia a menudo: happy → happiness, decide → decision, admit → admission."],
        "errores": [("He is very responsability", "He is very responsible"),
                    ("The develop of the city", "The development of the city"),
                    ("an inform", "a report (inform es un verbo)")],
        "truco": "Ante una palabra desconocida, quítale el sufijo: muchas veces descubres una que ya conoces."},
    "prefijos": {
        "detalle": ["non- es un «no» neutro, sin juicio: non-smoker, non-profit. un- e in- suelen expresar lo "
                    "contrario (unfair, inefficient).",
                    "Otros prefijos frecuentes: pre- (antes: preview), post- (después: postwar), co- (juntos: "
                    "coworker), ex- (antiguo: ex-boss), inter- (entre: international), anti- (contra), "
                    "multi- (muchos), semi- (medio).",
                    "in- no siempre es negativo: inflammable = inflamable (¡no «no inflamable»!), invaluable = de "
                    "valor incalculable, inside, input."],
        "errores": [("unpossible", "impossible"), ("inlegal", "illegal"), ("unresponsible", "irresponsible")],
        "truco": "im- antes de p, b, m: los labios ya están cerrados para la letra siguiente."},
    "preposiciones-dependientes": {
        "detalle": ["Verbos: listen to, wait for, belong to, believe in, succeed in, concentrate on, rely on, "
                    "complain about, dream of / about, approve of, agree with (una persona) / agree on (un tema).",
                    "Adjetivos: fond of, aware of, tired of, keen on, similar to, different from, famous for, "
                    "worried about, married to, capable of.",
                    "Sustantivos: reason for, solution to, increase in, damage to, advantage of, relationship with.",
                    "Algunos verbos no llevan preposición en inglés aunque en español sí: discuss a topic (no "
                    "«discuss about»), enter a room (no «enter in»), marry someone (no «marry with»), "
                    "call someone, answer a question."],
        "errores": [("depend of", "depend on"), ("discuss about the plan", "discuss the plan"),
                    ("married with her", "married to her"), ("different of", "different from"),
                    ("arrive to the airport", "arrive at the airport")],
        "truco": "Guarda la preposición en la misma tarjeta: «depend ON», nunca «depend» sola."},
    "confusiones": {
        "detalle": ["make / let: make someone do = obligar; let someone do = permitir.",
                    "remember / remind: remember = recordar tú; remind = recordarle algo a otro (Remind me to call her).",
                    "fun / funny: fun = divertido (se pasa bien); funny = gracioso (da risa).",
                    "win / earn: win = ganar un premio o un partido; earn = ganar dinero trabajando.",
                    "see / look at / watch: see = percibir; look at = dirigir la vista; watch = mirar con atención "
                    "algo en movimiento (la tele, un partido).",
                    "hear / listen to: hear = percibir un sonido; listen to = escuchar con atención.",
                    "already / yet / still: already = ya (antes de lo esperado); yet = ya / todavía en preguntas y "
                    "negativas; still = todavía (algo continúa)."],
        "errores": [("Can you borrow me your car?", "Can you lend me your car?"), ("She said me", "She told me / She said to me"),
                    ("Remember me to buy milk", "Remind me to buy milk"),
                    ("The party was very funny", "The party was a lot of fun")],
        "truco": "tell siempre necesita a la persona (tell me); say no la necesita (say something)."},
    "collocations": {
        "detalle": ["Adjetivos de intensidad: heavy smoker, deep sleep, bitter cold, high price (no «expensive "
                    "price»), strong accent, bright future.",
                    "Verbos «comodín» con combinaciones fijas: have (a shower, a break, fun), take (a seat, time), "
                    "get (ready, lost, married), keep (calm, in touch).",
                    "Para comprobar una combinación, búscala entre comillas y compara cuántos resultados tiene, o mira "
                    "los ejemplos de un diccionario de collocations."],
        "errores": [("strong rain", "heavy rain"), ("make a photo", "take a photo"), ("big traffic", "heavy traffic"),
                    ("expensive prices", "high prices")],
        "truco": "Aprende el sustantivo con su verbo y su adjetivo típicos: pay attention, close attention."},
    "registro": {
        "detalle": ["Lo informal tiene contracciones (I'm, don't), phrasal verbs, palabras cortas y un «you» directo.",
                    "Lo formal evita las contracciones y usa verbos de una palabra de origen latino, voz pasiva y "
                    "sustantivos abstractos.",
                    "Más pares: ask for → request, think about → consider, talk about → discuss, look into → "
                    "investigate, set up → establish, give back → return, enough → sufficient, start → commence.",
                    "No exageres en lo cotidiano: «I purchased a sandwich» suena pomposo; lo natural es «I bought a sandwich»."],
        "errores": [("Hey, I wanna ask about the job (en un email formal)", "I am writing to enquire about the position"),
                    ("I require a coffee (con amigos)", "I need a coffee")],
        "truco": "En un email de trabajo, si existe una palabra parecida al español, suele ser la formal."},
    # ----- C1 -----
    "idioms": {
        "detalle": ["Muchos idioms tienen equivalente en español con otra imagen: «it's raining cats and dogs» = llueve "
                    "a cántaros; «kill two birds with one stone» = matar dos pájaros de un tiro.",
                    "Fíjate en el registro: muchos son informales y suenan raros en un ensayo («a piece of cake»).",
                    "Usados en exceso suenan artificiales: mejor dominar 50 frecuentes que meter uno en cada frase.",
                    "Más frecuentes: get the hang of (agarrarle el truco), cost an arm and a leg (costar un ojo de la "
                    "cara), once in a blue moon (muy de vez en cuando), on the fence (indeciso), cut corners "
                    "(hacer algo mal para ahorrar)."],
        "errores": [("It's a cake piece", "It's a piece of cake (la forma es fija)")],
        "truco": "Aprende cada idiom con la situación en que lo oíste: el contexto te dice cuándo usarlo."},
    "connotacion": {
        "detalle": ["Más series: cheap (−, mala calidad) / inexpensive / affordable (+); old (neutro) / elderly "
                    "(respetuoso); smell (neutro) / scent, fragrance (+) / stink, stench (−).",
                    "confident (+) / arrogant (−); curious (+) / nosy (−); assertive (+) / aggressive (−).",
                    "La connotación depende del contexto: «ambitious» puede ser un elogio o una crítica."],
        "errores": [("You look skinny! (como cumplido)", "You look slim!")],
        "truco": "Entre dos sinónimos, pregúntate: ¿cuál le diría a la cara a esa persona?"},
    "nominalizacion": {
        "detalle": ["Ventaja: permite convertir la idea en sujeto y añadirle información (the rapid growth of online sales).",
                    "Riesgo: si abusas, el texto se vuelve pesado. Úsala para lo importante, no en cada frase.",
                    "Patrones: verbo → sustantivo (analyze → analysis, fail → failure, approve → approval) y "
                    "adjetivo → sustantivo (important → importance, able → ability)."],
        "truco": "Para formalizar, pregúntate «¿qué cosa pasó?» en lugar de «¿quién hizo qué?»."},
    "hedging": {
        "detalle": ["Modales: may, might, could (This may explain…).",
                    "Adverbios: possibly, probably, apparently, relatively, generally, somewhat.",
                    "Frases: There is some evidence that…, It seems likely that…, In most cases…",
                    "En la conversación también existe: kind of, sort of, I guess, I'd say, a bit."],
        "errores": [("This proves that all people…", "This suggests that most people…")],
        "truco": "En un ensayo, cambia «always / never / all» por «often / rarely / most» salvo que puedas probarlo."},
    "conectores": {
        "detalle": ["although / even though + oración: Although it rained, we went out. despite / in spite of + "
                    "sustantivo o -ing: Despite the rain… / Despite feeling tired… (nunca «despite of»).",
                    "however suele ir tras un punto o un punto y coma, con coma después: It was late; however, we continued.",
                    "whereas / while contrastan dos hechos en la misma oración.",
                    "Para concluir: in conclusion, to sum up, overall. Para ejemplos: for instance, such as, namely."],
        "errores": [("Despite of the rain", "Despite the rain / In spite of the rain"),
                    ("Although it was late, but we continued", "Although it was late, we continued"),
                    ("However the price is high", "However, the price is high")],
        "truco": "although y but no van juntos en la misma oración: elige uno."},
    # ----- C2 -----
    "precision": {
        "detalle": ["Verbos de habla: whisper (susurrar), mutter (murmurar con molestia), yell (gritar), "
                    "stammer (tartamudear), boast (presumir), admit (reconocer), deny (negar).",
                    "Verbos de cambio: increase (neutro) / soar, skyrocket (mucho y rápido) / edge up (un poco); "
                    "decrease (neutro) / plummet, plunge (mucho y rápido) / dip (un poco).",
                    "Verbos de opinión: think (neutro) / reckon (informal) / maintain (sostener) / contend (afirmar en un debate)."],
        "truco": "Cuando escribas un verbo general (say, go, look, get), pregúntate si hay uno que diga cómo."},
    "extremos": {
        "detalle": ["Los adjetivos graduables (cold, big, tired) van con very, extremely, a bit.",
                    "Los extremos (freezing, huge, exhausted, delicious, terrifying) van con absolutely, utterly, "
                    "totally, completely. «really» y «pretty» sirven con los dos tipos.",
                    "Pares: big / huge, small / tiny, hungry / starving, angry / furious, scared / terrified, "
                    "interesting / fascinating, dirty / filthy, surprised / astonished."],
        "errores": [("very delicious", "absolutely delicious / really delicious"),
                    ("absolutely cold", "very cold / absolutely freezing")],
        "truco": "Si el adjetivo ya significa «muy X», no le pongas «very»."},
    "polisemia": {
        "detalle": ["get: obtener, llegar (get home), volverse (get tired), entender (I don't get it).",
                    "fair: justo, una feria, claro de piel o pelo (fair skin), bastante (a fair amount).",
                    "mean: significar, tacaño o cruel (He's mean), la media (the mean).",
                    "Usa el contexto: si la traducción que conoces no tiene sentido en la frase, probablemente es otro significado."],
        "truco": "Las palabras más cortas y frecuentes son las que más significados tienen."},
    "bre-ame": {
        "detalle": ["Ortografía: -our / -or (colour / color), -ise / -ize (realise / realize), -re / -er "
                    "(centre / center), -ll- / -l- (travelling / traveling), -ence / -ense (defence / defense), "
                    "programme / program.",
                    "Vocabulario: holiday / vacation, mobile / cell phone, autumn / fall, rubbish / trash, chips / "
                    "fries, crisps / chips, biscuit / cookie, trousers / pants, underground / subway, petrol / gas.",
                    "Gramática: el británico usa más el present perfect (I've just eaten) donde el americano usa "
                    "pasado (I just ate); have got (UK) / have (US).",
                    "Pronunciación: en EE. UU. la r final suena (car, water) y la t entre vocales suena como una d "
                    "suave (water, better)."],
        "truco": "Lo importante es no mezclar en el mismo texto: elige una variante y sé constante."},
    "estilo": {
        "detalle": ["Inversión tras expresiones negativas o restrictivas al inicio (Never, Rarely, Seldom, Hardly… "
                    "when, No sooner… than, Not until, Only then, Under no circumstances): Not until I arrived "
                    "did I realize… (el auxiliar va antes del sujeto).",
                    "Oraciones hendidas (cleft sentences): It was Maria who called (y no otra persona). "
                    "What surprised me was the price.",
                    "do enfático: I DO like it (sí que me gusta). She DID call you."],
        "errores": [("Never I have seen", "Never have I seen"), ("No sooner I arrived than", "No sooner had I arrived than")],
        "truco": "La inversión se ordena como una pregunta: «Never have I…» suena como «Have I…?»."},
}

for _r in GENERALES + [r for rs in POR_NIVEL.values() for r in rs]:
    _r.update(PROFUNDO.get(_r["id"], {}))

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
