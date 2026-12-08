"""Palabras extra escritas a mano: phrasal verbs, expresiones e idioms, y collocations.
Genera vocab_extra.json (ids x1, x2…). Formato: nivel | palabra | traducciones (;) | tipo
Ejecutar: python herramientas/extra_fuente.py
"""
import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PHRASAL = """
A2|get up|levantarse
A2|wake up|despertarse
A2|sit down|sentarse
A2|stand up|ponerse de pie; levantarse
A2|turn on|encender; prender
A2|turn off|apagar
A2|put on|ponerse (ropa)
A2|take off|quitarse (ropa); despegar (avión)
A2|come back|volver; regresar
A2|go out|salir
A2|come in|entrar; pasar
A2|look for|buscar
A2|look at|mirar
A2|find out|averiguar; descubrir
A2|give back|devolver
A2|pick up|recoger; levantar
A2|write down|anotar; apuntar
A2|try on|probarse (ropa)
A2|turn up|subir (volumen); aparecer
A2|turn down|bajar (volumen); rechazar
A2|grow up|crecer; criarse
A2|hurry up|darse prisa
A2|wait for|esperar (a)
A2|listen to|escuchar
A2|fill in|rellenar (un formulario)
A2|throw away|tirar (a la basura)
A2|go on|continuar; pasar (ocurrir)
A2|look after|cuidar
A2|check in|registrarse (hotel, aeropuerto)
A2|check out|dejar el hotel; echar un vistazo
B1|give up|rendirse; dejar (un hábito)
B1|look forward to|esperar con ganas
B1|get on with|llevarse bien con
B1|run out of|quedarse sin
B1|carry on|continuar; seguir
B1|set up|montar; establecer
B1|work out|hacer ejercicio; resolver; salir bien
B1|figure out|entender; resolver
B1|come up with|ocurrírsele; idear
B1|put off|posponer; aplazar
B1|call off|cancelar
B1|bring up|criar; sacar (un tema)
B1|break down|averiarse; romper a llorar
B1|get over|superar; recuperarse de
B1|look up|buscar (en un diccionario o en internet)
B1|look up to|admirar
B1|look down on|menospreciar
B1|make up|inventar; reconciliarse; maquillarse
B1|put up with|aguantar; soportar
B1|take after|parecerse a (un familiar)
B1|take up|empezar (una afición); ocupar (espacio)
B1|get along|llevarse bien
B1|show up|aparecer; presentarse
B1|show off|presumir; lucirse
B1|calm down|calmarse
B1|cheer up|animar(se)
B1|end up|acabar (en una situación)
B1|catch up|ponerse al día; alcanzar
B1|keep up with|seguir el ritmo de
B1|drop off|dejar (a alguien en un lugar); quedarse dormido
B1|get back|volver; recuperar
B1|go back|regresar
B1|hang out|pasar el rato
B1|hang up|colgar (el teléfono)
B1|hold on|esperar un momento; agarrarse
B1|let down|decepcionar; defraudar
B1|move in|mudarse (a un lugar)
B1|move out|mudarse (de un lugar)
B1|pay back|devolver (dinero)
B1|put away|guardar; recoger
B1|put out|apagar (fuego o cigarro)
B1|run into|encontrarse con (por casualidad)
B1|sort out|resolver; organizar
B1|take care of|cuidar de; encargarse de
B1|think over|pensarlo bien
B1|turn into|convertirse en
B1|use up|agotar; gastar del todo
B1|work on|trabajar en; mejorar
B1|break up|romper (una relación); terminar
B1|cut down on|reducir (el consumo de)
B1|fall out|pelearse; enemistarse
B1|go off|sonar (alarma); explotar; echarse a perder
B1|get rid of|deshacerse de
B1|look into|investigar; examinar
B2|bring about|provocar; causar
B2|carry out|llevar a cabo; realizar
B2|come across|encontrarse con; dar la impresión de
B2|come down with|enfermarse de
B2|count on|contar con
B2|deal with|tratar con; ocuparse de
B2|do without|arreglárselas sin
B2|fall behind|quedarse atrás; atrasarse
B2|fall through|fracasar; no concretarse
B2|get away with|salirse con la suya
B2|get across|hacer entender; transmitir
B2|give in|ceder; rendirse
B2|go through|pasar por (una experiencia); revisar
B2|hold back|contener(se); retener
B2|kick off|comenzar
B2|lay off|despedir (por recorte de personal)
B2|leave out|omitir; dejar fuera
B2|live up to|estar a la altura de
B2|make out|distinguir; entender
B2|pass away|fallecer
B2|pass out|desmayarse
B2|point out|señalar; indicar
B2|pull over|detenerse a un lado (vehículo)
B2|put forward|proponer; plantear
B2|rule out|descartar
B2|set off|salir de viaje; hacer estallar
B2|stand out|destacar; sobresalir
B2|stand for|significar (siglas); tolerar
B2|step down|dimitir; renunciar
B2|take on|asumir; contratar
B2|take over|tomar el control; asumir
B2|talk into|convencer de
B2|turn out|resultar
B2|wear out|desgastar; agotar
B2|back up|respaldar; hacer una copia de seguridad
B2|blow up|explotar; enfadarse
B2|break into|entrar a robar; irrumpir
B2|bring in|introducir; generar (ingresos)
B2|call for|exigir; requerir
B2|come up|surgir
B2|cut off|cortar (suministro); aislar
B2|drop out|abandonar (estudios)
B2|fill up|llenar (el tanque)
B2|get by|arreglárselas
B2|hand in|entregar (un trabajo)
B2|keep on|seguir (haciendo algo)
B2|look out|tener cuidado
B2|make up for|compensar
B2|own up|confesar; admitir
B2|put across|transmitir (una idea)
B2|run over|atropellar
B2|settle down|establecerse; calmarse
B2|slow down|ir más despacio; frenar
B2|speak up|hablar más alto; dar su opinión
B2|take in|engañar; asimilar
B2|tell off|regañar
B2|throw up|vomitar
B2|try out|probar
C1|account for|explicar; representar (una proporción)
C1|brush up on|repasar; refrescar (conocimientos)
C1|bring forward|adelantar (una fecha)
C1|come round|volver en sí; cambiar de opinión
C1|cut back|recortar
C1|draw up|redactar
C1|fend off|repeler; esquivar
C1|iron out|resolver (detalles)
C1|jot down|apuntar rápidamente
C1|lash out|arremeter; atacar verbalmente
C1|phase out|eliminar gradualmente
C1|play down|restar importancia
C1|pull through|recuperarse; salir adelante
C1|single out|destacar; señalar (a alguien)
C1|stem from|provenir de; derivar de
C1|wind down|relajarse; ir terminando
C1|zero in on|centrarse en
C1|boil down to|reducirse a
C1|chip in|contribuir; aportar
C1|crack down on|tomar medidas enérgicas contra
C1|weigh up|sopesar; evaluar
C1|bottle up|reprimir (emociones)
C1|kick in|empezar a surtir efecto
C1|follow through|llevar hasta el final; cumplir
C2|egg on|incitar; animar (a hacer algo malo)
C2|fob off|dar largas; despachar con excusas
C2|gloss over|pasar por alto; minimizar
C2|hammer out|negociar con esfuerzo; acordar
C2|peter out|ir desapareciendo; agotarse
C2|rake in|ganar mucho dinero
C2|stave off|evitar; contener
C2|tide over|sacar de un apuro (temporalmente)
C2|whip up|preparar rápidamente; avivar
C2|muddle through|arreglárselas como sea
"""

EXPRESIONES = """
A2|by the way|por cierto
A2|of course|por supuesto; claro
A2|at least|al menos; por lo menos
A2|as soon as possible|lo antes posible
A2|for example|por ejemplo
A2|on time|a tiempo; puntual
A2|at the moment|en este momento
A2|in fact|de hecho
A2|right now|ahora mismo
A2|see you later|hasta luego
A2|never mind|no importa; olvídalo
A2|no problem|no hay problema
A2|take a break|tomarse un descanso
A2|make a mistake|cometer un error
A2|have fun|divertirse
A2|take a photo|tomar una foto
A2|go shopping|ir de compras
A2|do homework|hacer los deberes
B1|on the other hand|por otro lado
B1|as well as|además de; así como
B1|as long as|siempre que; mientras
B1|in other words|en otras palabras
B1|at first|al principio
B1|in the end|al final
B1|by heart|de memoria
B1|on purpose|a propósito
B1|by accident|por accidente; sin querer
B1|in a hurry|con prisa
B1|it's up to you|depende de ti; tú decides
B1|make a decision|tomar una decisión
B1|pay attention|prestar atención
B1|keep in touch|mantenerse en contacto
B1|change your mind|cambiar de opinión
B1|make sense|tener sentido
B1|take part in|participar en
B1|take place|tener lugar; ocurrir
B1|make an effort|hacer un esfuerzo
B1|do your best|hacer lo mejor posible
B1|catch a cold|resfriarse
B1|lose weight|bajar de peso
B1|break the rules|romper las reglas
B1|save time|ahorrar tiempo
B1|waste time|perder el tiempo
B1|tell the truth|decir la verdad
B1|keep a secret|guardar un secreto
B1|feel like|tener ganas de
B1|be used to|estar acostumbrado a
B1|get used to|acostumbrarse a
B1|piece of cake|pan comido; muy fácil
B1|break the ice|romper el hielo
B2|as a matter of fact|de hecho; en realidad
B2|in the long run|a la larga
B2|on the whole|en general
B2|by and large|en general; en términos generales
B2|to some extent|hasta cierto punto
B2|in terms of|en cuanto a; en términos de
B2|regardless of|independientemente de
B2|take into account|tener en cuenta
B2|take for granted|dar por sentado
B2|come to terms with|aceptar; asumir
B2|make ends meet|llegar a fin de mes
B2|get the hang of|agarrarle el truco a
B2|keep an eye on|vigilar; echar un ojo a
B2|once in a blue moon|muy de vez en cuando
B2|hit the nail on the head|dar en el clavo
B2|under the weather|algo enfermo; indispuesto
B2|call it a day|dejarlo por hoy
B2|cost an arm and a leg|costar un ojo de la cara
B2|the last straw|la gota que colmó el vaso
B2|beat around the bush|andarse con rodeos
B2|on the same page|en la misma sintonía; de acuerdo
B2|a blessing in disguise|una bendición disfrazada; no hay mal que por bien no venga
B2|get out of hand|descontrolarse
B2|in the meantime|mientras tanto
B2|sooner or later|tarde o temprano
B2|meet a deadline|cumplir un plazo
B2|raise awareness|concienciar; crear conciencia
B2|pose a threat|suponer una amenaza
B2|play a role|desempeñar un papel
B2|run a risk|correr un riesgo
B2|draw a conclusion|sacar una conclusión
B2|heavy traffic|tráfico denso
B2|strong coffee|café cargado
B2|highly likely|muy probable
B2|bitterly disappointed|profundamente decepcionado
C1|by no means|de ninguna manera; en absoluto
C1|for the time being|por el momento
C1|in the wake of|a raíz de; tras
C1|on the verge of|al borde de; a punto de
C1|with regard to|con respecto a
C1|in light of|a la luz de; considerando
C1|bear in mind|tener presente
C1|come to light|salir a la luz
C1|go out of your way|hacer todo lo posible; desvivirse
C1|jump to conclusions|sacar conclusiones precipitadas
C1|keep a low profile|pasar desapercibido
C1|pull someone's leg|tomarle el pelo a alguien
C1|cut corners|hacer las cosas a medias; ahorrar esfuerzo
C1|bite off more than you can chew|abarcar demasiado
C1|the elephant in the room|el tema que nadie quiere tocar
C1|a double-edged sword|un arma de doble filo
C1|turn a blind eye|hacer la vista gorda
C1|play it by ear|improvisar sobre la marcha
C1|get cold feet|echarse para atrás (por miedo)
C1|in a nutshell|en pocas palabras
C1|a far cry from|muy distinto de
C1|draw the line|poner límites
C1|be on the fence|estar indeciso
C1|wishful thinking|ilusiones; hacerse ilusiones
C1|vested interest|interés personal
C1|bear the brunt of|llevarse la peor parte de
C2|to all intents and purposes|a efectos prácticos
C2|by the same token|del mismo modo; por la misma razón
C2|be that as it may|sea como sea
C2|a moot point|un tema discutible
C2|the tip of the iceberg|la punta del iceberg
C2|lose sleep over|quitarle el sueño (algo)
C2|a foregone conclusion|un resultado previsible
C2|par for the course|lo normal; lo esperable
C2|rest on your laurels|dormirse en los laureles
C2|sit on the fence|no tomar partido
C2|throw caution to the wind|lanzarse sin pensar en los riesgos
C2|the lion's share|la mayor parte
C2|a red herring|una pista falsa; una distracción
C2|split hairs|buscarle tres pies al gato
C2|err on the side of caution|pecar de prudente
"""


def filas(txt, tipo):
    for linea in txt.strip().splitlines():
        nivel, palabra, tr = (x.strip() for x in linea.split("|"))
        yield {"w": palabra, "pos": tipo, "lvl": nivel, "tr": [t.strip() for t in tr.split(";") if t.strip()], "rev": 1}


if __name__ == "__main__":
    vistos, salida = set(), []
    for e in [*filas(PHRASAL, "verbo frasal"), *filas(EXPRESIONES, "expresión")]:
        if e["w"].lower() in vistos:
            continue
        vistos.add(e["w"].lower())
        e["id"] = f"x{len(salida) + 1}"
        salida.append(e)
    with open(os.path.join(RAIZ, "vocab_extra.json"), "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=0)
    print(len(salida), "palabras extra -> vocab_extra.json")
