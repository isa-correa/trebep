#!/usr/bin/env python3
"""Une preguntas y respuestas razonadas en data/trebep.js. Solo entran las preguntas con respuesta.
Si algo no cuadra, avisa y para. Uso (desde la raíz): python3 tools/construir.py"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from marcas import marca  # lo que el profesor marca como muy preguntado o poco preguntado
from notas import estructurar, añadir  # la nota «Ojo» en apartados y viñetas, y lo que le añaden los ajustes

D = json.load(open("tools/preguntas.json", encoding="utf8"))
R = {}
for f in sorted(glob.glob("tools/respuestas/*.json")):
    R.update(json.load(open(f, encoding="utf8")))
# Ajustes: cambios sueltos sobre respuestas ya escritas, sin tocar su lote (tools/ajustes/*.json, por id).
# Los campos «razona», «truco» y «en_clase» añaden pasos o viñetas a la nota «Ojo»; cualquier otro campo
# (precepto, bloque, ojo...) sustituye al del lote.
EXTRAS = ("razona", "truco", "en_clase")
AJUSTES = {}
for f in sorted(glob.glob("tools/ajustes/*.json")):
    for k, v in json.load(open(f, encoding="utf8")).items():
        if k not in R:
            sys.exit(f"{f}: el id {k} no tiene respuesta (los ajustes van sobre el primer id de una pregunta repetida)")
        AJUSTES.setdefault(k, {}).update(v)
        R[k] = {**R[k], **{c: x for c, x in v.items() if c not in EXTRAS}}

BLOQUES = [("ambito", "Ámbito de aplicación (arts. 1 a 7)"), ("clases", "Clases de personal (arts. 8 a 13)"),
           ("derechos", "Derechos y deberes (arts. 14 a 20)"), ("retribuciones", "Retribuciones (arts. 21 a 30)"),
           ("negociacion", "Negociación colectiva (arts. 31 a 38)"),
           ("representacion", "Representación y derecho de reunión (arts. 39 a 46)"),
           ("jornada", "Jornada, permisos y vacaciones (arts. 47 a 51)"),
           ("deberes", "Deberes y código de conducta (arts. 52 a 54)"),
           ("acceso", "Acceso al empleo público (arts. 55 a 62)"),
           ("adquisicion", "Adquisición y pérdida de la relación de servicio (arts. 63 a 68)"),
           ("provision", "Ordenación de la actividad profesional y provisión (arts. 69 a 84)"),
           ("situaciones", "Situaciones administrativas (arts. 85 a 92)"),
           ("disciplina", "Régimen disciplinario (arts. 93 a 98)"),
           ("otros", "Otras normas relacionadas"),
           # Normas que se estudian junto al TREBEP, cada una en su bloque y con su nombre, como salen en el test.
           ("rd365", "RD 365/1995 · Situaciones administrativas de los funcionarios de la AGE"),
           ("rd364", "RD 364/1995 · Reglamento de ingreso, provisión de puestos y promoción profesional en la AGE"),
           # El RD 364/1995 se divide como en las clases 6 a 8 del aula virtual. Las respuestas siguen llevando "rd364":
           # el bloque concreto se saca del primer artículo de su precepto (ver RD364_TRAMOS más abajo).
           ("rd364-1", "RD 364/1995 · Arts. 1 a 35"),
           ("rd364-2", "RD 364/1995 · Arts. 36 a 58"),
           ("rd364-3", "RD 364/1995 · Arts. 59 a 69"),
           ("rd364-4", "RD 364/1995 · Arts. 70 a 72"),
           ("rd364-5", "RD 364/1995 · Arts. 73 a 80 y disposiciones"),
           ("rd33", "RD 33/1986 · Régimen disciplinario de los funcionarios de la AGE"),
           ("d315", "Decreto 315/1964 · Ley de Funcionarios Civiles del Estado"),
           ("ley30", "Ley 30/1984 · Medidas para la reforma de la Función Pública"),
           ("rd2271", "RD 2271/2004 · Acceso al empleo público y provisión de puestos de personas con discapacidad")]
validos = {b for b, _ in BLOQUES}
# Calendarios que se abren desde «Ver calendario» en una pregunta (campo «calendario» de su ajuste). Sábados y domingos
# se pintan solos; aquí van los meses y los festivos que no caen en fin de semana (en estos meses no hay festivos nacionales).
CALENDARIOS = {
    "su-19-017": {"titulo": "De diciembre de 2026 a marzo de 2027", "year": 2026, "meses": [12, "2027-01", "2027-02", "2027-03"],
                  "festivos": ["2026-12-25", "2027-01-01", "2027-01-06"],
                  "nota": "El mes se cuenta de fecha a fecha: del martes 29 de diciembre al viernes 29 de enero, sin contar días hábiles. Dos meses llevarían al domingo 28 de febrero, que pasa al lunes 1 de marzo."},
    "su-20-007": {"titulo": "Febrero de 2028", "year": 2028, "meses": [2], "festivos": [],
                  "nota": "2028 es bisiesto: febrero tiene 29 días. El plazo empieza el martes 1 de febrero, día siguiente a la publicación del lunes 31 de enero."},
    "su-20-020": {"titulo": "Julio de 2028", "year": 2028, "meses": [7], "festivos": [],
                  "nota": "El plazo termina el lunes 31 de julio. Cuenta hacia atrás quince días hábiles: el primero es el siguiente a la publicación."},
}
norm = lambda x: re.sub(r"\W+", "", x.lower())
clave = lambda p: norm(p["enunciado"]) + "|" + "|".join(sorted(map(norm, p["opciones"])))
# Una pregunta repetida en otro test hereda la respuesta de la primera que se respondió.
primera = {}
porid = {p["id"]: p for p in D["preguntas"]}
for p in D["preguntas"]:
    if p["id"] in R:
        primera.setdefault(clave(p), p["id"])
for p in D["preguntas"]:
    if p["id"] not in R and clave(p) in primera:
        o = primera[clave(p)]
        r = dict(R[o])
        # Si las opciones vienen en otro orden, se recolocan por su texto.
        pos = {norm(t): i for i, t in enumerate(p["opciones"])}
        m = [pos[norm(t)] for t in porid[o]["opciones"]]
        if m != list(range(len(m))):
            j = [None] * len(m)
            for i, k in enumerate(m):
                j[k] = r["justificaciones"][i]
            r["justificaciones"] = j
            r["correcta"] = m[r["correcta"]]
            if "correctas" in r:
                r["correctas"] = sorted(m[i] for i in r["correctas"])
                r["correcta"] = r["correctas"][0]
        R[p["id"]] = r
err, salida = [], []
RD364_TRAMOS = [(35, "rd364-1"), (58, "rd364-2"), (69, "rd364-3"), (72, "rd364-4"), (80, "rd364-5")]
def tramo_rd364(precepto, id_, err):
    """Bloque del RD 364/1995 según el primer artículo del precepto; las disposiciones van con el último."""
    m = re.search(r"Arts?\.\s*(\d+)", precepto)
    if not m:
        if re.search(r"[Dd]isposici", precepto):
            return "rd364-5"
        err.append(f"{id_}: no se saca el artículo de «{precepto}»")
        return "rd364-1"
    n = int(m.group(1))
    for tope, b in RD364_TRAMOS:
        if n <= tope:
            return b
    err.append(f"{id_}: art. {n} fuera del RD 364/1995")
    return "rd364-5"
for p in D["preguntas"]:
    r = R.get(p["id"])
    if not r:
        continue
    if len(r["justificaciones"]) != len(p["opciones"]):
        err.append(f"{p['id']}: {len(r['justificaciones'])} justificaciones para {len(p['opciones'])} opciones")
    if not 0 <= r["correcta"] < len(p["opciones"]):
        err.append(f"{p['id']}: correcta fuera de rango")
    if "correctas" in r:
        c = r["correctas"]
        if not (isinstance(c, list) and len(c) >= 2 and c == sorted(set(c)) and all(isinstance(i, int) and 0 <= i < len(p["opciones"]) for i in c) and r["correcta"] == c[0]):
            err.append(f"{p['id']}: correctas no válidas")
    if r["bloque"] not in validos:
        err.append(f"{p['id']}: bloque {r['bloque']}")
    if re.search("[—–]", json.dumps(r, ensure_ascii=False)):
        err.append(f"{p['id']}: lleva raya o semirraya")
    q = {**p, **r}
    if q["bloque"] == "rd364":
        q["bloque"] = tramo_rd364(q["precepto"], p["id"], err)
    if q.get("ojo") or any(AJUSTES.get(p["id"], {}).get(c) for c in EXTRAS):
        q["ojo"] = estructurar(q.get("ojo") or "")
        if p["id"] in AJUSTES:
            q["ojo"] = añadir(q["ojo"], AJUSTES[p["id"]])
    m = marca(q)
    if m:
        q["marca"] = m
    salida.append(q)
# La misma pregunta en dos tests: misma respuesta, y en los exámenes solo sale una.
grupos = {}
for p in salida:
    grupos.setdefault(clave(p), []).append(p)
for g in grupos.values():
    if len(g) > 1:
        if len({norm(p["opciones"][p["correcta"]]) for p in g}) > 1:
            err.append("respuesta distinta en la misma pregunta: " + ", ".join(p["id"] for p in g))
        for p in g:
            p["dup"] = g[0]["id"]
fantasma = set(R) - {p["id"] for p in D["preguntas"]}
if fantasma:
    err.append(f"ids desconocidos: {sorted(fantasma)}")
if err:
    sys.exit("\n".join(err))

# Un supuesto solo sale cuando todas sus preguntas tienen respuesta.
total, hechas = {}, {}
for p in D["preguntas"]:
    if "caso" in p:
        total[p["caso"]] = total.get(p["caso"], 0) + 1
for p in salida:
    if "caso" in p:
        hechas[p["caso"]] = hechas.get(p["caso"], 0) + 1
casos = [c for k, c in D["casos"].items() if hechas.get(k) == total.get(k)]
ok = {c["id"] for c in casos}
salida = [p for p in salida if "caso" not in p or p["caso"] in ok]

# Supuestos va ordenado como «Clases prácticas Bloque IV» del aula virtual: por clase y en el mismo orden.
# Un cuestionario o un ejercicio entra como caso corto (sin enunciado común) con la lista de sus preguntas,
# que siguen saliendo también en Examen. Los supuestos y mini supuestos son los casos de preguntas.json.
CLASES = [
    ("Clase práctica nº 1 · Arts. 1 a 30", [
        ("ex-01", "Cuestionario 1 · Ámbito de aplicación (arts. 1 a 7)"),
        ("ex-02", "Cuestionario 2 · Personal con legislación específica (art. 4)"),
        ("caso-02", "Mini supuesto 1 · Ámbito subjetivo (arts. 1 a 7)"),
        ("ex-03", "Cuestionario 3 · Clases de empleados públicos (arts. 8 a 13)"),
        ("caso-03", "Mini supuesto 2"),
        ("ex-04", "Cuestionario 4 · Derechos de los empleados públicos (arts. 14 y 15)"),
        ("ex-05", "Cuestionario 5 · Carrera profesional (arts. 16 a 20)"),
        ("ex-06", "Cuestionario 6 · Derechos retributivos (arts. 21 a 30)"),
        ("caso-04", "Mini supuesto 3"),
    ]),
    ("Clase práctica nº 2 · Arts. 31 a 51", [
        ("ex-07", "Cuestionario teórico 1 · Artículos 1 a 30"),
        ("ex-08", "Cuestionario teórico 2 · Artículos 31 a 36"),
        ("ej-01", "Ejercicio 1 · Materias objeto de negociación (art. 37)"),
        ("ex-09", "Cuestionario teórico 3 · Pactos y acuerdos (art. 38)"),
        ("ej-02", "Ejercicio 2 · Órganos de representación y crédito horario"),
        ("ex-10", "Cuestionario teórico 4 · Representación y reunión (arts. 39 a 46)"),
        ("caso-05", "Mini supuesto 4 · Permisos del artículo 48.a"),
        ("caso-06", "Mini supuesto 5 · Permisos del artículo 48"),
        ("caso-01", "Supuesto práctico 1 · Permisos y vacaciones (arts. 49 y 50)"),
    ]),
    ("Clase práctica nº 3 · Arts. 55 a 84", [
        ("ex-11", "Cuestionario teórico 1 · Acceso y relación de servicio (arts. 55 a 68)"),
        ("caso-07", "Mini supuesto 1 · Acceso y relación de servicio (arts. 55 a 68)"),
        ("caso-08", "Supuesto práctico 1 · Repaso (arts. 1 a 68)"),
        ("ex-12", "Cuestionario 2 · Estructuración del empleo público (arts. 69 a 77)"),
        ("ex-13", "Cuestionario 3 · Provisión de puestos y movilidad (arts. 78 a 84)"),
    ]),
    ("Clase práctica nº 4 · Situaciones administrativas", [
        ("ex-14", "Cuestionario teórico 1 · TREBEP (arts. 85 a 92)"),
        ("caso-09", "Mini supuesto 1 · TREBEP (arts. 85 a 92)"),
        ("caso-10", "Mini supuesto 2 · TREBEP (arts. 85 a 92)"),
        ("ex-15", "Cuestionario teórico 2 · TREBEP (arts. 85 a 92)"),
        ("ex-16", "Cuestionario teórico 3 · TREBEP y RD 365/1995"),
        ("ex-17", "Cuestionario teórico 4 · TREBEP y RD 365/1995"),
        ("caso-11", "Mini supuesto 3 · TREBEP y RD 365/1995"),
        ("caso-12", "Mini supuesto 4 · TREBEP y RD 365/1995"),
    ]),
    ("Clase práctica nº 5 · Régimen disciplinario", [
        ("caso-13", "Mini supuesto 1 · Vacaciones y asuntos particulares"),
        ("ex-18", "Cuestionario teórico 1 · TREBEP (arts. 93 a 100)"),
        ("caso-14", "Mini supuesto 2 · TREBEP (régimen disciplinario)"),
        ("caso-15", "Mini supuesto 3 · TREBEP y RD 33/1986 (régimen disciplinario)"),
        ("caso-16", "Mini supuesto 4 · Disciplinario y situaciones administrativas"),
        ("caso-17", "Supuesto práctico 1 · TREBEP, RD 365/1995 y RD 33/1986"),
        ("caso-18", "Supuesto práctico 2 · TREBEP, RD 365/1995 y RD 33/1986"),
    ]),
    ("Clase práctica nº 6 · RD 364/1995 (arts. 1 a 69)", [
        ("ex-19", "Cuestionario teórico 1 · Ingreso (arts. 1 a 27)"),
        ("caso-19", "Supuesto práctico 1 · Ingreso (arts. 1 a 27)"),
        ("ex-20", "Cuestionario teórico 2 · Concurso y libre designación (arts. 36 a 58)"),
        ("caso-20", "Supuesto práctico 2 · Concurso y libre designación (arts. 36 a 58)"),
        ("ex-21", "Cuestionario teórico 3 · Otras formas de provisión (arts. 59 a 69)"),
        ("caso-21", "Supuesto práctico 3 · Otras formas de provisión (arts. 59 a 69)"),
    ]),
    ("Clase práctica nº 7 · Permisos, grado personal y repaso (arts. 48, 49 y 70 a 72)", [
        ("caso-22", "Mini supuesto 15 · Permisos (art. 48)"),
        ("caso-23", "Supuesto práctico 8 · Permisos por nacimiento y adopción (art. 49)"),
        ("caso-24", "Mini supuesto 16 · Grado personal (1)"),
        ("caso-25", "Mini supuesto 17 · Grado personal (2)"),
        ("caso-26", "Mini supuesto 18 · Grado personal (3)"),
        ("caso-27", "Mini supuesto 19 · Grado personal (4)"),
        ("caso-28", "Mini supuesto 20 · Grado personal (5)"),
        ("caso-29", "Supuesto práctico 9 · Repaso del TREBEP"),
        ("caso-30", "Supuesto práctico 10 · TREBEP y RD 364/1995"),
        ("caso-31", "Mini supuesto 21 · Situaciones administrativas"),
        ("caso-32", "Mini supuesto 22 · Régimen disciplinario"),
    ]),
]
porcaso = {c["id"]: c for c in casos}
for i, (_, items) in enumerate(CLASES):
    for j, (src, nombre) in enumerate(items):
        if src in porcaso:
            porcaso[src].update(clase=i, orden=j, titulo=nombre)
            continue
        ids = sorted(p["id"] for p in salida if p["id"].startswith(src + "-"))
        if ids:
            casos.append({"id": "cl-" + src, "titulo": nombre, "texto": "", "corto": True, "ids": ids, "clase": i, "orden": j})
# Cada norma anexa es un tema aparte en la app, con su único bloque; el TREBEP se queda con sus bloques y los supuestos.
ANEXOS = ["rd365", "rd364", "rd33", "d315", "ley30", "rd2271"]
TRAMOS364 = [b for b, _ in BLOQUES if b.startswith("rd364-")]
nombres = dict(BLOQUES)
temas = [{"id": "trebep", "nombre": "TREBEP, Estatuto Básico del Empleado Público",
          "bloques": [{"id": a, "nombre": b} for a, b in BLOQUES if a not in ANEXOS and a not in TRAMOS364],
          "calendarios": CALENDARIOS, "clases": [n for n, _ in CLASES], "casos": casos,
          "preguntas": [p for p in salida if p["bloque"] not in ANEXOS and p["bloque"] not in TRAMOS364]}]
for a in ANEXOS:
    ids = TRAMOS364 if a == "rd364" else [a]
    temas.append({"id": a, "nombre": nombres[a], "bloques": [{"id": b, "nombre": nombres[b]} for b in ids],
                  "calendarios": {}, "clases": [], "casos": [], "preguntas": [p for p in salida if p["bloque"] in ids]})
with open("data/trebep.js", "w", encoding="utf8") as f:
    f.write("window.BANCO = window.BANCO || [];\n")
    for t in temas:
        f.write("window.BANCO.push(" + json.dumps(t, ensure_ascii=False, separators=(",", ":")) + ");\n")
print(len(salida), "preguntas con respuesta de", len(D["preguntas"]), "·", len(ok), "supuestos completos ·",
      len(casos) - len(ok), "cuestionarios y ejercicios en Supuestos · data/trebep.js")
