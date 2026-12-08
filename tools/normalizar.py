#!/usr/bin/env python3
"""Limpia el JSON de origen y deja las preguntas con un id estable.
Uso (desde la raíz): python3 tools/normalizar.py tools/origen-trebep-todo.json tools/preguntas.json"""
import json, re, sys

# clave del JSON de origen -> (origen en la app, prefijo del id)
GRUPOS = {"trebep_autoevaluacion": ("autoevaluacion", "au"), "trebep_oficiales": ("oficiales", "of"),
          "trebep_votaciones": ("votaciones", "vo"), "trebep_examenes": ("examenes", "ex"),
          "trebep_ejercicios": ("ejercicios", "ej"), "trebep_supuestos": ("supuestos", "su")}


def limpio(t):
    return re.sub(r"[ \t]+", " ", t.replace("\xa0", " ")).strip()


def parrafos(t):
    return "\n".join(limpio(x) for x in t.split("\n") if x.strip())


def titulo_caso(t):
    """'TREBEP (Mini supuesto 3)' -> 'Mini supuesto 3'."""
    m = re.match(r"^TREBEP \((.*)\)$", t)
    return m.group(1) if m else t


# Retoques puntuales sobre el texto del aula, por título del test y número de pregunta:
#   "negrita": líneas del enunciado que empiezan así van en negrita (lo que cambia de un caso a otro).
#   "cambios": (texto, por) que corrige una errata del aula.
RETOQUES = {
    # Seis casos de reingreso: 1 y 2 son la misma funcionaria con distinta forma de provisión, 3 y 4 igual,
    # y 5 y 6 solo cambian de grado. La 6 nombra a Abel Rosado, pero la ficha es de María Martín.
    "TREBEP (Mini supuesto 9)": {
        "negrita": {1: ["- Forma de provisión"], 2: ["- Forma de provisión"], 3: ["- Forma de provisión"],
                    4: ["- Forma de provisión"], 5: ["- Grado personal"], 6: ["- Grado personal"]},
        "cambios": {6: [("adjudicarse a Abel Rosado", "adjudicarse a María Martín")]},
    },
}


def retocar(test, n, texto):
    r = RETOQUES.get(test, {})
    for viejo, nuevo in r.get("cambios", {}).get(n, []):
        assert viejo in texto, (test, n, viejo)
        texto = texto.replace(viejo, nuevo)
    lineas = texto.split("\n")
    for i, l in enumerate(lineas):
        for ini in r.get("negrita", {}).get(n, []):
            if l.startswith(ini):
                lineas[i] = "- **" + l[2:] + "**" if l.startswith("- ") else "**" + l + "**"
    return "\n".join(lineas)


def main(origen, destino):
    d = json.load(open(origen, encoding="utf8"))
    preguntas, casos = [], {}
    for clave, (grupo, abr) in GRUPOS.items():
        for it, t in enumerate(d[clave], 1):
            cid = None
            if grupo == "supuestos":
                cid = f"caso-{it:02d}"
                casos[cid] = {"id": cid, "titulo": titulo_caso(t["test"]), "texto": parrafos(t.get("caso", ""))}
            for q in t["preguntas"]:
                r = {"id": f"{abr}-{it:02d}-{q['n']:03d}", "origen": grupo, "test": t["test"], "n": q["n"],
                     "enunciado": retocar(t["test"], q["n"], parrafos(q["enunciado"])), "opciones": [limpio(o) for o in q["opciones"]]}
                if cid:
                    r["caso"] = cid
                if re.search(r"pregunta anterior", r["enunciado"], re.I):
                    r["sigueA"] = f"{abr}-{it:02d}-{q['n']-1:03d}"
                preguntas.append(r)
    json.dump({"calendarios": {}, "casos": casos, "preguntas": preguntas},
              open(destino, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(len(preguntas), "preguntas,", len(casos), "casos,", sum("caso" in p for p in preguntas), "en casos")


main(sys.argv[1], sys.argv[2])
