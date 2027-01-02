#!/usr/bin/env python3
"""Importa el volumen «TREBEP · Apuntes» a la pestaña Apuntes y a los botones «Consultar apuntes».

Uso (desde la raíz del repo):  python3 -I tools/volumen.py <carpeta con los PDF de las hojas>

La carpeta es 2_Apuntes_por_bloques: un PDF por hoja, con nombre NN_titulo.pdf (NN = número de hoja; 05b va entre la 05 y la 06).
Antes hay que haber ejecutado tools/construir.py, porque la relación pregunta -> apuntes se calcula
con las preguntas que ya están en data/trebep.js.

Hace tres cosas:
  1. Convierte cada hoja a WebP (2400 px de ancho) en img/esquemas/<id>-1.webp.
  2. Escribe data/esquemas.js con tres cosas:
       window.ESQUEMAS  el catálogo (título, imagen, artículos que cubre)
       window.APUNTES   los bloques de la pestaña Apuntes, con su teoría y su práctica
       window.ESQ_PREG  pregunta -> todas las hojas que cubren los artículos de su precepto
  3. Las hojas de entrada, cierre y práctica salen en Apuntes pero no cuelgan de ninguna pregunta.

Para añadir una hoja nueva: ponla en la carpeta, añade una línea a HOJAS y vuelve a ejecutar.
Sube el número ?v= de esquemas.js en index.html para que el móvil no use la versión guardada.
"""
import glob, json, os, re, sys

import fitz  # PyMuPDF
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "tools"))
from marcas import citas, _specs, _toca  # artículos que cita un precepto y cómo se comparan

ANCHO = 2400          # píxeles de ancho: suficiente para acercar el zoom sin ver borroso
MAX_POR_PREGUNTA = None  # sin tope: el visor recorre todas las hojas deslizando
CUADROS = {"t21-cuadro-figuras"}  # hojas que se ofrecen siempre que encajen
CUADRO_FIGURAS = "t21-cuadro-figuras"
# Las figuras del cuadro: redistribución, reasignación, cambio de adscripción, reingreso, adscripción provisional,
# comisión de servicios, cooperación internacional, atribución temporal, movilidad por salud o violencia de género.
FIGURAS = re.compile(r"redistribuci|reasignaci|cambio de adscripci|adscripci[oó]n provisional|adscrit\w* provisionalmente|"
                     r"comisi[oó]n de servicios|cooperaci[oó]n internacional|atribuci[oó]n temporal|movilidad por (?:causa de )?salud|"
                     r"rehabilitaci[oó]n de la salud", re.I)
# «Reingreso» y «violencia de género» también salen en las situaciones administrativas y en los permisos del TREBEP:
# solo cuentan cuando la pregunta es del RD 364/1995.
FIGURAS_RD364 = re.compile(r"reingres|violencia de g[eé]nero", re.I)
RANGO_MAX = 40        # un precepto con un rango más ancho no apunta a nada concreto

# número de hoja -> (id, título, artículos que cubre, tipo)
# tipo: "entrada" y "cierre" salen en su bloque; "teoria" y "practica" van en su bloque de temario.
# Los artículos se escriben como "10", "14-15" o varios separados por comas.
HOJAS = {
    "01": ("portada", "Portada e índice", "", "entrada"),
    "02": ("metodo", "Método del supuesto práctico", "", "entrada"),
    "03": ("senuelos", "Los señuelos que más se repiten", "", "entrada"),
    "04": ("t1-arranque", "El arranque del Estatuto", "1,6,7", "teoria"),
    "05": ("t1-aplica", "¿A quién se aplica el Estatuto?", "2,3", "teoria"),
    "05b": ("t1-esquema", "Ámbito subjetivo de aplicación: el esquema", "2-5,7", "teoria"),
    "06": ("t1-propia", "¿Quién tiene ley propia?", "4,5", "teoria"),
    "07": ("t1-practica", "Práctica y trampas del ámbito", "1-7", "practica"),
    "08": ("t2-clases", "Las cuatro clases de empleados", "8,9,12,13", "teoria"),
    "08b": ("t2-cuadro", "Cuadro comparativo de las cuatro clases", "9-12", "teoria"),
    "09": ("t2-interinos", "Los interinos del art. 10", "10", "teoria"),
    "09b": ("t2-interinos-cese", "Funcionarios interinos: nombramiento, cese y régimen", "10", "teoria"),
    "10": ("t2-laboral", "Laboral, eventual y directivo", "11-13", "teoria"),
    "10b": ("t2-eventual", "Personal eventual: organización, nombramiento y cese", "12", "teoria"),
    "11": ("t2-practica", "Práctica: qué empleado es y cómo cesa", "8-13", "practica"),
    "12": ("t3-14-15", "Art. 14 frente al art. 15", "14,15", "teoria"),
    "13": ("t3-practica", "Práctica: ¿art. 14 o art. 15?", "14,15", "practica"),
    "14": ("t4-escalera", "La escalera de la carrera profesional", "16", "teoria"),
    "15": ("t4-promocion", "Promoción interna y evaluación del desempeño", "17-20", "teoria"),
    "16": ("t4-practica", "Práctica: qué modalidad de carrera es", "16-20", "practica"),
    "17": ("t5-estructura", "La estructura retributiva", "21,22", "teoria"),
    "18": ("t5-basicas", "Básicas frente a complementarias", "23,24", "teoria"),
    "19": ("t5-otros", "Quién cobra qué: interinos, prácticas, laboral y diferidas", "25-27,29", "teoria"),
    "20": ("t5-indemnizaciones", "Indemnizaciones y deducción de retribuciones", "28,30", "teoria"),
    "21": ("t5-practica", "Práctica: qué cobra y qué se le descuenta", "21-30", "practica"),
    "22": ("cifras", "Cifras y plazos", "", "cierre"),
    "22b": ("cifras-2", "Cifras y plazos: arts. 31 a 51", "", "cierre"),
    "22c": ("cifras-3", "Cifras y plazos: arts. 52 a 84", "", "cierre"),
    "23b": ("decide-2", "Quién decide: arts. 31 a 51", "", "cierre"),
    "23c": ("decide-3", "Quién decide: arts. 52 a 84", "", "cierre"),
    "23": ("decide", "Quién decide y qué no se aplica", "", "cierre"),
    "24": ("t6-derechos", "Tres derechos del art. 31", "31", "teoria"),
    "25": ("t6-quien", "Quién negocia y cómo", "32,33", "teoria"),
    "26": ("t6-mesas", "Las cuatro mesas", "34,36", "teoria"),
    "27": ("t6-arranque", "Cómo arranca una mesa", "34,35", "teoria"),
    "28": ("t6-materias", "Qué se negocia y qué no", "37", "teoria"),
    "29": ("t6-pactos", "Pactos y acuerdos", "38", "teoria"),
    "30": ("t6-reglas", "Reglas de pactos y acuerdos", "38", "teoria"),
    "31": ("t6-practica", "Práctica: test de los arts. 31 a 38", "31-38", "practica"),
    "32": ("t7-delegados", "Delegados y juntas de personal", "39", "teoria"),
    "33": ("t7-credito", "Crédito horario y garantías", "41", "teoria"),
    "34": ("t7-funciones", "Qué hacen y qué no hacen", "40", "teoria"),
    "35": ("t7-elecciones", "Elecciones y mandato", "42-44", "teoria"),
    "36": ("t7-conflictos", "Conflictos y reuniones", "45,46", "teoria"),
    "37": ("t7-practica", "Práctica: test de los arts. 39 a 46", "39-46", "practica"),
    "38": ("t8-jornada", "Jornada y teletrabajo", "47", "teoria"),
    "39": ("t8-nacimiento", "Permiso por nacimiento", "49", "teoria"),
    "40": ("t8-adopcion", "Adopción y reglas comunes", "49", "teoria"),
    "41": ("t8-otros", "Otros permisos del art. 49", "49", "teoria"),
    "42": ("t8-fallecimiento", "Enfermedad grave y fallecimiento", "48", "teoria"),
    "43": ("t8-resto", "El resto de permisos del art. 48", "48", "teoria"),
    "44": ("t8-vacaciones", "Vacaciones y días por antigüedad", "50,51,DA 13,DA 14", "teoria"),
    "45": ("t8-cambios", "Qué cambió el 26 de noviembre", "48,49", "teoria"),
    "46": ("t8-practica", "Práctica: test de los arts. 47 a 51", "47-51", "practica"),
    "47": ("t9-principios", "Principios éticos y PIP del art. 53", "53", "teoria"),
    "48": ("t9-conducta", "¿Ético o de conducta? Arts. 52 a 54", "52-54", "teoria"),
    "49": ("t10-requisitos", "Requisitos de acceso", "56", "teoria"),
    "50": ("t10-principios", "Principios de acceso y los tres impedimentos", "55,56", "teoria"),
    "51": ("t10-nacionalidad", "Nacionalidad para acceder", "57,58", "teoria"),
    "52": ("t10-discapacidad", "Personas con discapacidad", "59", "teoria"),
    "53": ("t10-seleccion", "Órganos y sistemas de selección", "60,61", "teoria"),
    "54": ("t10-condicion", "Adquirir la condición de funcionario", "62", "teoria"),
    "55": ("t10-practica", "Práctica: ¿puedo presentarme?", "55-62", "practica"),
    "56": ("t11-causas", "Causas de pérdida de la condición", "63", "teoria"),
    "57": ("t11-renuncia", "La renuncia", "64", "teoria"),
    "58": ("t11-nacionalidad", "Pérdida de nacionalidad e inhabilitación", "65,66", "teoria"),
    "59": ("t11-jubilacion", "La jubilación", "67", "teoria"),
    "60": ("t11-rehabilitacion", "La rehabilitación", "68", "teoria"),
    "61": ("t12-planificacion", "Planificación de recursos humanos", "69", "teoria"),
    "62": ("t12-oferta", "Oferta de empleo y registros de personal", "70,71", "teoria"),
    "63": ("t12-puestos", "Puestos, cuerpos y escalas", "72-75", "teoria"),
    "64": ("t12-grupos", "Los grupos de clasificación", "76,DA 6", "teoria"),
    "65": ("t13-provision", "Provisión de puestos", "78", "teoria"),
    "66": ("t13-concurso", "Concurso frente a libre designación", "79,80", "teoria"),
    "67": ("t13-movilidad", "Movilidad", "81,83", "teoria"),
    "68": ("t13-violencia", "Violencia de género y terrorismo", "82", "teoria"),
    "69": ("t13-entre-admin", "Movilidad entre administraciones", "84", "teoria"),
    "70": ("ciclo-vida", "El ciclo de vida del funcionario", "", "cierre"),
    # Bloque 14. Un apartado ("87.1") afina: la hoja va antes en las preguntas de ese apartado.
    # "RD365 12" es el art. 12 del RD 365/1995, no el del TREBEP.
    "71": ("t14-mapa", "El mapa de las situaciones", "85,86,91,92,RD365 2,RD365 23", "teoria"),
    "72": ("t14-especiales", "Servicios especiales: los supuestos", "87.1,RD365 4,RD365 5,RD365 6,L30 29", "teoria"),
    "73": ("t14-frontera", "¿Activo o especiales? Los casos frontera", "87.1,RD365 3,RD365 4", "teoria"),
    "74": ("t14-especiales-vuelta", "Servicios especiales: efectos y vuelta", "87.2,87.3,RD365 7,RD365 8,RD365 9", "teoria"),
    "75": ("t14-otras-aapp", "¿Sin examen o con examen? Otras AAPP o sector público", "88,RD365 10,RD365 11,RD365 15", "teoria"),
    "76": ("t14-escalera", "La escalera de las excedencias", "89.1", "teoria"),
    "77": ("t14-evip", "EVIP y agrupación familiar", "89.2,89.3,RD365 16,RD365 17", "teoria"),
    "78": ("t14-cuidado", "Excedencia por cuidado de familiares", "89.4,RD365 14", "teoria"),
    "79": ("t14-violencia", "Excedencia por violencia de género, sexual o terrorista", "89.5,89.6", "teoria"),
    "80": ("t14-suspension", "Suspensión de funciones", "90,RD365 2.k,RD365 21,RD365 22", "teoria"),
    "81": ("t14-reasignacion", "La reasignación de efectivos", "RD365 3,RD365 12", "teoria"),
    "82": ("t14-expectativa", "Expectativa, forzosa e incentivada", "RD365 12,RD365 13,RD365 18", "teoria"),
    "83": ("t14-pasarelas", "Todos los caminos llevan a la EVIP", "89.2", "teoria"),
    "84": ("t14-matriz", "Reserva y cómputo", "85-90", "teoria"),
    "22d": ("cifras-4", "Cifras y plazos: arts. 85 a 92", "", "cierre"),
    "23d": ("decide-4", "Quién decide: arts. 85 a 92", "", "cierre"),
    # Bloque 15. Régimen disciplinario.
    "85": ("t15-vistazo", "El régimen disciplinario de un vistazo", "93-98", "teoria"),
    "86": ("t15-quien", "¿Quién responde?", "93", "teoria"),
    "87": ("t15-tres", "Un hecho, tres responsabilidades", "94.1,94.3", "teoria"),
    "88": ("t15-principios", "Los cinco principios", "94.2", "teoria"),
    "89": ("t15-muy-graves", "Las faltas muy graves", "95.2", "teoria"),
    "90": ("t15-clases", "Muy grave, grave o leve", "95.1,95.2,95.3,95.4", "teoria"),
    "91": ("t15-sanciones", "La escalera de las sanciones", "96.1", "teoria"),
    "92": ("t15-separacion", "Separación frente a despido", "96.1,96.2,96.3", "teoria"),
    "93": ("t15-prescripcion", "Los dos relojes de la prescripción", "97", "teoria"),
    "94": ("t15-procedimiento", "Procedimiento y suspensión provisional", "98", "teoria"),
    "22e": ("cifras-5", "Cifras y plazos: arts. 93 a 98", "", "cierre"),
    # Bloque 16. Cooperación y disposiciones adicionales (arts. 99 y 100, DA 8, 9, 16 y 17).
    "95": ("t16-cooperacion", "Quién coopera y dónde", "99,100", "teoria"),
    "96": ("t16-da-carrera", "El suelo de la carrera", "DA 8,DA 9", "teoria"),
    "97": ("t16-da-gestacion", "La gestación y las siete disposiciones", "DA 16", "teoria"),
    "98": ("t16-da-temporalidad", "Control de la temporalidad", "DA 17", "teoria"),
    # Bloque 17. RD 33/1986 (el prefijo "RD33 " es el artículo del reglamento, no el del TREBEP).
    "99": ("t17-descarte", "El reparto por descarte", "95.1,RD33 7,RD33 8", "teoria"),
    "100": ("t17-leves-graves", "Las leves y las graves que se preguntan", "RD33 7,RD33 8", "teoria"),
    "100b": ("t17-muy-graves", "Las muy graves del RD 33/1986", "RD33 6,RD33 7,RD33 8", "teoria"),
    "100c": ("t17-graves-completas", "Las diecisiete graves del RD 33/1986", "RD33 7", "teoria"),
    "101": ("t17-suspension-traslado", "Suspensión y traslado: cuántos años", "96.1,RD33 14,RD33 15,RD33 16,RD33 17", "teoria"),
    "102": ("t17-extincion", "Cómo se extingue la responsabilidad", "RD33 10,RD33 11,RD33 19,RD33 20", "teoria"),
    "103": ("t17-procedimiento", "Procedimiento y quién decide", "RD33 23,RD33 29,RD33 30,RD33 47", "teoria"),
    # Bloque 18. Decreto 315/1964 ("DEC315 ").
    "104": ("t18-permuta", "La permuta", "DEC315 62", "teoria"),
    "157": ("l30-organos", "El Gobierno y sus dos órganos", "L30 3,L30 6,L30 9", "teoria"),
    "158": ("l30-rpt-oep", "Las RPT y la Oferta de Empleo Público", "L30 15,L30 18", "teoria"),
    "159": ("l30-retribuciones", "Básicas y complementarias", "L30 23,L30 24", "teoria"),
    "160": ("rd2271-reserva", "Reserva de plazas para personas con discapacidad", "RD2271 1,RD2271 2,RD2271 3,RD2271 4,RD2271 5,RD2271 6", "teoria"),
    "161": ("rd2271-adaptaciones", "Adaptaciones, destinos y puestos", "RD2271 7,RD2271 8,RD2271 9,RD2271 10,RD2271 11,RD2271 12,RD2271 13", "teoria"),
    "105": ("t18-vigente", "Qué sigue vigente del Decreto", "DEC315 62,DEC315 66,DEC315 72,DEC315 73,DEC315 77", "teoria"),
    # Bloque 19. RD 364/1995, arts. 1 a 27 (el prefijo "RD364 " es el artículo del reglamento, no el del TREBEP).
    "106": ("t19-mapa", "Mapa del RD 364/1995 y planificación", "RD364 1,RD364 2", "teoria"),
    "107": ("t19-sistemas", "Sistemas selectivos y pruebas", "RD364 3,RD364 4,RD364 5,RD364 6", "teoria"),
    "108b": ("t19-verbos", "Oferta, convocar y nombrar: quién hace cada cosa", "RD364 7,RD364 8,RD364 9,RD364 15,RD364 25,RD364 27", "teoria"),
    "109": ("t19-organos", "Órganos de selección, tribunal y CPS", "RD364 10,RD364 11,RD364 12,RD364 13,RD364 14", "teoria"),
    "110": ("t19-plazos", "Plazos del procedimiento selectivo", "RD364 16.j,RD364 17,RD364 18,RD364 19,RD364 20,RD364 21,RD364 22,RD364 23,RD364 24", "teoria"),
    "111": ("t19-nombra", "Quién nombra: carrera e interinos", "RD364 24,RD364 25,RD364 26,RD364 27", "teoria"),
    "22f": ("cifras-6", "Cifras y plazos: arts. 99 y 100, RD 33/1986 y Decreto 315/1964", "", "cierre"),
    "112": ("t19-laboral", "Personal laboral: ingreso y contratación", "RD364 28,RD364 29,RD364 30,RD364 31,RD364 32,RD364 33,RD364 34,RD364 35", "teoria"),
    "113": ("t20-mapa", "Mapa de la provisión de puestos", "RD364 36,RD364 37,RD364 38", "teoria"),
    "114b": ("t20-escalera", "La escalera del ministerio: quién hace qué y cómo se cubre cada puesto", "RD364 51", "teoria"),
    "115": ("t20-convoca", "Quién convoca y quién concursa", "RD364 39,RD364 40,RD364 41", "teoria"),
    "116": ("t20-meritos", "Los cinco méritos y sus límites", "RD364 42,RD364 43,RD364 44", "teoria"),
    "117": ("t20-conciliacion", "Conciliación y convivencia familiar", "RD364 41.3,RD364 44.2", "teoria"),
    "118": ("t20-general-especifico", "Concurso general y específico", "RD364 45", "teoria"),
    "119": ("t20-comision", "Comisión de valoración", "RD364 46", "teoria"),
    "120": ("t20-boe-posesion", "Del BOE a la toma de posesión", "RD364 47,RD364 48", "teoria"),
    "121": ("t20-cese", "Dos relojes: cese y toma de posesión", "RD364 48", "teoria"),
    "122": ("t20-remocion", "Destinos y remoción", "RD364 49,RD364 50", "teoria"),
    "123": ("t20-libre-designacion", "Libre designación: qué puestos", "RD364 51", "teoria"),
    "123b": ("t20-raya-alto-cargo", "La raya del alto cargo: libre designación o concurso en las secretarías", "RD364 51", "teoria"),
    "124": ("t20-procedimiento-ld", "Procedimiento de libre designación", "RD364 52,RD364 53,RD364 54,RD364 55,RD364 56,RD364 57", "teoria"),
    "125": ("t20-cese-ld", "El cese y los dos sistemas", "RD364 58", "teoria"),
    "22g": ("cifras-7", "Cifras y plazos: arts. 28 a 58, RD 364/1995", "", "cierre"),
    "23f": ("decide-6", "Quién decide: arts. 28 a 58, RD 364/1995", "", "cierre"),
    # Bloque 21. RD 364/1995, arts. 59 a 69 ("66" incluye el 66 bis y el 66 ter: el lector los trata como el art. 66).
    "126": ("t21-mapa", "Mapa de las otras formas de provisión", "RD364 59,RD364 60,RD364 61,RD364 62,RD364 63,RD364 64,RD364 65,RD364 66", "teoria"),
    "127": ("t21-redistribucion", "Redistribución de efectivos", "RD364 59", "teoria"),
    "128": ("t21-quien-decide", "Quién decide según dónde te mueven", "RD364 59,RD364 64,RD364 66", "teoria"),
    "129": ("t21-reasignacion", "Reasignación de efectivos", "RD364 60", "teoria"),
    "130": ("t21-tres-figuras", "Las tres que se confunden: redistribución, reasignación y adscripción", "RD364 59,RD364 60,RD364 61", "teoria"),
    "131": ("t21-reingreso", "Reingreso y adscripción provisional", "RD364 62,RD364 63", "teoria"),
    "132": ("t21-comision", "Comisión de servicios", "RD364 64", "teoria"),
    "133": ("t21-cooperacion", "Cooperación internacional y atribución temporal", "RD364 65,RD364 66", "teoria"),
    "134": ("t21-salud-violencia", "Movilidad por salud y por violencia de género", "RD364 66", "teoria"),
    "135": ("t21-comunidades", "Provisión en Comunidades Autónomas", "RD364 67,RD364 68,RD364 69", "teoria"),
    "136": ("t21-cuadro-figuras", "Cuadro comparativo de las figuras", "RD364 59,RD364 60,RD364 61,RD364 62,RD364 63,RD364 64,RD364 65,RD364 66,RD364 69", "teoria"),
    "137": ("t21-decide-cobras", "Quién decide y cuánto cobras", "RD364 59,RD364 60,RD364 61,RD364 63,RD364 64,RD364 65,RD364 66,RD364 69", "teoria"),
    "22h": ("cifras-8", "Cifras y plazos: arts. 59 a 69, RD 364/1995", "", "cierre"),
    "23g": ("decide-7", "Quién decide: arts. 59 a 69, RD 364/1995", "", "cierre"),
    "138": ("t21-matriz", "Matriz de sí o no de las figuras", "RD364 59,RD364 60,RD364 61,RD364 62,RD364 63,RD364 64,RD364 65,RD364 66,RD364 69", "teoria"),
    # Bloque 22. RD 364/1995, arts. 70 a 72 (grado personal y garantías).
    "139": ("t22-intervalos", "Intervalos de niveles", "RD364 71", "teoria"),
    "140": ("t22-escalera", "La escalera del grado", "RD364 70.1,RD364 70.2", "teoria"),
    "141": ("t22-inicial", "Grado personal inicial", "RD364 70.3", "teoria"),
    "142": ("t22-comision", "Cuenta la comisión de servicios", "RD364 70.6", "teoria"),
    "143": ("t22-lineas", "Casos de comisión en líneas del tiempo", "RD364 70.6", "teoria"),
    "144": ("t22-subir-bajar", "Subir y bajar de puesto", "RD364 70.4,RD364 70.5", "teoria"),
    "145": ("t22-culpa", "El termómetro de la culpa", "RD364 70.7,RD364 70.8,RD364 70.9", "teoria"),
    "146": ("t22-reconoce", "Quién reconoce el grado y qué da", "RD364 70.10,RD364 70.11,RD364 70.12", "teoria"),
    "147": ("t22-garantias", "Garantías del puesto de trabajo", "RD364 72", "teoria"),
    "22i": ("cifras-9", "Cifras y plazos: arts. 70 a 72, RD 364/1995", "", "cierre"),
    "23h": ("decide-8", "Quién decide: arts. 70 a 72, RD 364/1995", "", "cierre"),
    # Bloque 23. RD 364/1995, arts. 73 a 80 y disposiciones adicionales 2.ª, 5.ª y 9.ª ("RD364 DA 5" es la DA del reglamento).
    "148": ("t23-mapa", "Mapa de la promoción interna", "RD364 73,RD364 74", "teoria"),
    "149": ("t23-convocatorias", "Convocatorias y plazas", "RD364 74,RD364 75,RD364 79", "teoria"),
    "150": ("t23-dos-anos", "Los dos años de antigüedad", "RD364 76", "teoria"),
    "151": ("t23-vertical-horizontal", "Vertical frente a horizontal", "RD364 77,RD364 80", "teoria"),
    "152": ("t23-preferencia-destino", "Preferencia y mismo destino", "RD364 78.1,RD364 78.2", "teoria"),
    "153": ("t23-grado", "Grado conservado", "RD364 78.3", "teoria"),
    "154": ("t23-da2", "DA 2.ª: funcionarios en puestos de personal eventual", "RD364 DA 2,RD364 71", "teoria"),
    "155": ("t23-da5", "DA 5.ª: permiso retribuido al acceder a otro cuerpo", "RD364 DA 5", "teoria"),
    "156": ("t23-da9", "DA 9.ª: promoción interna del C2 al C1", "RD364 DA 9", "teoria"),
    "22j": ("cifras-10", "Cifras y plazos: arts. 73 a 80, RD 364/1995", "", "cierre"),
    "23i": ("decide-9", "Quién decide: arts. 73 a 80, RD 364/1995", "", "cierre"),
    "23e": ("decide-5", "Quién decide: arts. 99 y 100, RD 33/1986 y Decreto 315/1964", "", "cierre"),
}

# bloques de la pestaña Apuntes: (id, etiqueta, nombre, descripción, hojas)
BLOQUES = [
    ("0", "00", "Entrada", "Portada, método del supuesto práctico y los señuelos que más se repiten. Para empezar.", ["01", "02", "03"]),
    ("1", "01", "Ámbito de aplicación", "Arts. 1 a 7. Qué regula el Estatuto, a quién se aplica y quién tiene legislación propia.", ["04", "05", "05b", "06", "07"]),
    ("2", "02", "Clases de empleados públicos", "Arts. 8 a 13. Las cuatro clases de empleados, con su cuadro, los interinos y el personal eventual.", ["08", "08b", "09", "09b", "10", "10b", "11"]),
    ("3", "03", "Derechos de los empleados", "Arts. 14 y 15. Derechos individuales y derechos individuales ejercidos colectivamente.", ["12", "13"]),
    ("4", "04", "Carrera profesional", "Arts. 16 a 20. Carrera, promoción interna y evaluación del desempeño.", ["14", "15", "16"]),
    ("5", "05", "Retribuciones", "Arts. 21 a 30. Estructura retributiva, sueldos, indemnizaciones y deducciones.", ["17", "18", "19", "20", "21"]),
    ("6", "06", "Negociación colectiva", "Arts. 31 a 38. Derechos de negociación, representación y participación, las mesas, pactos y acuerdos.", ["24", "25", "26", "27", "28", "29", "30", "31"]),
    ("7", "07", "Representación", "Arts. 39 a 46. Delegados y juntas de personal, garantías, elecciones, conflictos y reuniones.", ["32", "33", "34", "35", "36", "37"]),
    ("8", "08", "Jornada, permisos y vacaciones", "Arts. 47 a 51. Jornada y teletrabajo, permisos y vacaciones.", ["38", "39", "40", "41", "42", "43", "44", "45", "46"]),
    ("9", "09", "Código de conducta", "Arts. 52 a 54. Deberes, principios éticos y de conducta, y qué es cada cosa.", ["47", "48"]),
    ("10", "10", "Acceso al empleo público", "Arts. 55 a 62. Principios, requisitos, nacionalidad, discapacidad, selección y toma de la condición de funcionario.", ["49", "50", "51", "52", "53", "54", "55"]),
    ("11", "11", "Pérdida y rehabilitación", "Arts. 63 a 68. Causas de pérdida de la condición, renuncia, inhabilitación, jubilación y rehabilitación.", ["56", "57", "58", "59", "60"]),
    ("12", "12", "Planificación y estructura", "Arts. 69 a 77. Planificación, oferta de empleo, registros, puestos, cuerpos y grupos de clasificación.", ["61", "62", "63", "64"]),
    ("13", "13", "Provisión y movilidad", "Arts. 78 a 84. Provisión de puestos, concurso y libre designación, movilidad y movilidad entre administraciones.", ["65", "66", "67", "68", "69"]),
    ("14", "14", "Situaciones administrativas", "Arts. 85 a 92 y RD 365/1995. Las situaciones, servicios especiales, otras administraciones, excedencias, suspensión, reasignación y el embudo del funcionario que sobra.", ["71", "72", "73", "74", "75", "76", "77", "78", "79", "80", "81", "82", "83", "84"]),
    ("15", "15", "Régimen disciplinario", "Arts. 93 a 98. Quién responde, los principios, las faltas muy graves, las sanciones, la prescripción, el procedimiento y la suspensión provisional.", ["85", "86", "87", "88", "89", "90", "91", "92", "93", "94"]),
    ("16", "16", "Cooperación y disposiciones adicionales", "Arts. 99 y 100 y las DA 8.ª, 9.ª, 16.ª y 17.ª. Los órganos de cooperación, el suelo de la carrera, el permiso en gestación y el control de la temporalidad.", ["95", "96", "97", "98"]),
    ("17", "17", "RD 33/1986 · Régimen disciplinario", "Cómo se reparten las faltas, las leves, las graves y las muy graves, cuántos años de suspensión y traslado, la extinción de la responsabilidad y el procedimiento.", ["99", "100", "100b", "100c", "101", "102", "103"]),
    ("18", "18", "Decreto 315/1964", "La permuta y lo que sigue vigente de la Ley articulada de Funcionarios Civiles del Estado: recompensas, licencias y deber de residencia.", ["104", "105"]),
    ("19", "19", "RD 364/1995 · Ingreso (arts. 1 a 35)", "Qué regula el reglamento, los sistemas selectivos, la oferta y quién convoca, el tribunal y la CPS, los plazos del procedimiento, quién nombra a funcionarios de carrera e interinos y el ingreso del personal laboral.", ["106", "107", "108b", "109", "110", "111", "112"]),
    ("20", "20", "RD 364/1995 · Provisión de puestos (arts. 36 a 58)", "Concurso y libre designación: quién es quién en el ministerio, quién convoca y quién puede concursar, los méritos, la comisión de valoración, los plazos del cese y la toma de posesión, la remoción y la libre designación.", ["113", "114b", "115", "116", "117", "118", "119", "120", "121", "122", "123", "123b", "124", "125"]),
    ("21", "21", "RD 364/1995 · Otras formas de provisión (arts. 59 a 69)", "Redistribución, reasignación y cambio de adscripción, reingreso y adscripción provisional, comisión de servicios, cooperación internacional, atribución temporal, salud y violencia de género, y la provisión en Comunidades Autónomas, con quién decide en cada caso.", ["126", "127", "128", "129", "130", "131", "132", "133", "134", "135", "136", "137", "138"]),
    ("gr", "22", "RD 364/1995 · Grado personal (arts. 70 a 72)", "Los intervalos de niveles, cómo se consolida el grado, qué cuenta la comisión de servicios, quién reconoce el grado y las garantías del puesto de trabajo.", ["139", "140", "141", "142", "143", "144", "145", "146", "147"]),
    ("pi", "23", "RD 364/1995 · Promoción interna (arts. 73 a 80) y DA", "Sistemas y convocatorias, los dos años de antigüedad, vertical frente a horizontal, los tres derechos del art. 78, y las DA 2.ª (personal eventual), 5.ª (permiso al cambiar de cuerpo) y 9.ª (del C2 al C1).", ["148", "149", "150", "151", "152", "153", "154", "155", "156"]),
    ("l30", "24", "Ley 30/1984 · Reforma de la función pública", "Lo que sigue preguntándose de la Ley 30/1984: quién decide la política de personal, las relaciones de puestos y la oferta de empleo, y las retribuciones básicas y complementarias.", ["157", "158", "159"]),
    ("rd2271", "25", "RD 2271/2004 · Personas con discapacidad", "Acceso al empleo público de las personas con discapacidad: el cupo de reserva, los tipos de convocatoria, las adaptaciones, la elección de destino y la adaptación del puesto.", ["160", "161"]),
    ("22", "26", "Cierre", "Cifras y plazos, quién decide y el ciclo de vida del funcionario, de los arts. 1 a 100 y del RD 364/1995 (arts. 1 a 80). Para repasar.", ["22", "22b", "22c", "22d", "22e", "22f", "22g", "22h", "22i", "22j", "23", "23b", "23c", "23d", "23e", "23f", "23g", "23h", "23i", "70"]),
]


def articulos(spec):
    """'8-9,12-13' -> {8, 9, 12, 13}: los artículos del TREBEP, sin apartados ni los del RD."""
    return {int(a) for a, _ in _specs(spec) if ":" not in a}


def rd(spec):
    """'87.1,RD365 4,RD365 12' -> [4, 12]"""
    return sorted({int(a[6:]) for a, _ in _specs(spec) if a.startswith("RD365:")})


def con_prefijo(spec, pre):
    """'RD33 7,RD33 8,DA 8' con pre 'RD33:' -> [7, 8]"""
    return sorted({int(a[len(pre):]) for a, _ in _specs(spec) if a.startswith(pre) and a[len(pre):].isdigit()})


def compactar(nums):
    """[4, 5, 6, 91, 92] -> '4-6,91,92'"""
    out, nums = [], sorted(nums)
    for n in nums:
        if out and out[-1][1] == n - 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    # dos seguidos van sueltos («14, 15»); desde tres, en rango («4 a 6»)
    return ",".join(str(a) if a == b else "%d,%d" % (a, b) if b == a + 1 else "%d-%d" % (a, b) for a, b in out)


def encaje(cs, spec):
    """Cuánto encaja una hoja con las citas de una pregunta: None si no toca; si toca, cuántas citas
    caen en un apartado que la hoja nombra (más es más concreta). Una cita sin apartado toca cualquier
    hoja de su artículo."""
    ss = _specs(spec)
    toca = finos = 0
    for c in cs:
        for s_ in ss:
            if _toca(c, s_):
                toca += 1
                finos += bool(s_[1])
                break
            if c[0] == s_[0] and not c[1]:
                toca += 1
                break
    return finos if toca else None


def convertir(pdf, destino):
    doc = fitz.open(pdf)
    pag = doc[0]
    z = ANCHO / pag.rect.width
    pix = pag.get_pixmap(matrix=fitz.Matrix(z, z), alpha=False)
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    im.save(destino, "WEBP", quality=85, method=6)
    return im.width, im.height


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    carpeta = sys.argv[1]
    salida = os.path.join(RAIZ, "img", "esquemas")
    os.makedirs(salida, exist_ok=True)

    catalogo = {}
    for n, (eid, titulo, arts, tipo) in HOJAS.items():
        pdfs = glob.glob(os.path.join(carpeta, "%s_*.pdf" % n))
        if len(pdfs) != 1:
            sys.exit("Falta la hoja %s (o hay más de una) en %s" % (n, carpeta))
        w, h = convertir(pdfs[0], os.path.join(salida, eid + "-1.webp"))
        catalogo[eid] = {"titulo": titulo, "paginas": [{"src": "img/esquemas/%s-1.webp?v=20" % eid, "w": w, "h": h}], "a": compactar(articulos(arts))}
        if rd(arts):
            catalogo[eid]["rd"] = compactar(rd(arts))
        for clave, pre in (("rd33", "RD33:"), ("rd364", "RD364:"), ("rd364da", "RD364:DA:"), ("d315", "DEC315:"), ("l30", "L30:"), ("rd2271", "RD2271:"), ("da", "DA:")):
            if con_prefijo(arts, pre):
                catalogo[eid][clave] = compactar(con_prefijo(arts, pre))

    # quita las imágenes de hojas que ya no existen (por ejemplo, si cambia un id)
    for f in os.listdir(salida):
        if f.endswith("-1.webp") and f[:-len("-1.webp")] not in catalogo:
            os.remove(os.path.join(salida, f))

    apuntes = []
    for bid, etq, nombre, desc, hojas in BLOQUES:
        grupos = []
        teoria = [HOJAS[n][0] for n in hojas if HOJAS[n][3] in ("teoria", "entrada", "cierre")]
        practica = [HOJAS[n][0] for n in hojas if HOJAS[n][3] == "practica"]
        if practica:
            grupos = [{"nombre": "Teoría", "ids": teoria}, {"nombre": "Práctica", "ids": practica}]
        else:
            grupos = [{"nombre": None, "ids": teoria}]
        apuntes.append({"id": bid, "etq": etq, "nombre": nombre, "desc": desc, "grupos": grupos})

    # pregunta -> hojas que cubren los artículos de su precepto (primero las más concretas)
    s = open(os.path.join(RAIZ, "data", "trebep.js"), encoding="utf-8").read()
    # el banco tiene un bloque por norma (TREBEP, RD 365/1995, RD 33/1986...): se leen todos
    preguntas, dec, pos = [], json.JSONDecoder(), 0
    while True:
        i = s.find("window.BANCO.push(", pos)
        if i < 0:
            break
        bloque, pos = dec.raw_decode(s, i + len("window.BANCO.push("))
        preguntas += bloque["preguntas"]
    candidatas = [(len(_specs(a)), n, eid, a) for n, (eid, t, a, tipo) in HOJAS.items() if tipo == "teoria" and a]
    por_pregunta = {}
    for p in preguntas:
        cs = citas(p.get("precepto", ""))
        trebep = [int(a) for a, _ in cs if ":" not in a]
        # Un rango ancho ("arts. 1 a 100") no apunta a nada concreto; unos pocos artículos sueltos ("arts. 7, 10.5 y 49") sí.
        if not cs or (trebep and max(trebep) - min(trebep) > RANGO_MAX and re.search(r"\d\s*(?:a|-)\s*\d", p.get("precepto", ""))):
            continue
        ok = []
        for tam, n, eid, a in candidatas:
            e = encaje(cs, a)
            if e is not None:
                ok.append((-e, tam, n, eid))
        if ok:
            ids = [eid for *_, eid in sorted(ok)]
            # los cuadros comparativos sirven para muchas preguntas pero abarcan tantos artículos que
            # quedarían siempre los últimos y fuera del tope: se les reserva sitio, justo tras la hoja más concreta
            cuadros = [e for e in ids if e in CUADROS]
            resto = [e for e in ids if e not in CUADROS]
            por_pregunta[p["id"]] = (resto[:1] + cuadros + resto[1:])[:MAX_POR_PREGUNTA]

    # El cuadro de las figuras (hoja 136) se añade, al final y sin quitar nada, a toda pregunta que hable de alguna de ellas,
    # aunque su precepto cite otro artículo (por ejemplo el 41.2 con una adscripción provisional en el enunciado).
    for p in preguntas:
        txt = " ".join([p.get("enunciado", ""), p.get("precepto", "")] + p.get("opciones", []))
        if FIGURAS.search(txt) or ("364/1995" in txt and FIGURAS_RD364.search(txt)):
            ids = por_pregunta.setdefault(p["id"], [])
            if CUADRO_FIGURAS not in ids:
                ids.append(CUADRO_FIGURAS)

    with open(os.path.join(RAIZ, "data", "esquemas.js"), "w", encoding="utf-8") as f:
        f.write("window.ESQUEMAS = " + json.dumps(catalogo, ensure_ascii=False) + ";\n")
        f.write("window.APUNTES = " + json.dumps(apuntes, ensure_ascii=False) + ";\n")
        f.write("window.ESQ_PREG = " + json.dumps(por_pregunta, ensure_ascii=False) + ";\n")
    print("hojas:", len(catalogo), "· preguntas con apuntes:", len(por_pregunta), "de", len(preguntas))


if __name__ == "__main__":
    main()
