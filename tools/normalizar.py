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


# Supuestos que el aula repite pregunta a pregunta: la ficha y la instrucción comunes pasan al enunciado
# del caso y cada pregunta se queda con lo que cambia. Clave: título del test; "enunciados" va por número.
FICHA_REINGRESO = "Todos estaban en servicio activo antes de pasar a servicios especiales y su último puesto estaba en Murcia."
REESCRITOS = {
    "TREBEP (Mini supuesto 9)": {
        "caso": "\n".join([
            "A continuación, se presentan diversos supuestos en los que funcionarios de carrera que se encontraban en situación de servicios especiales solicitan su reingreso al servicio activo. " + FICHA_REINGRESO,
            "Teniendo en cuenta exclusivamente lo dispuesto en el artículo 7 del Real Decreto 365/1995, de 10 de marzo, indique, para cada supuesto, las características del puesto de trabajo que deberá adjudicarse al funcionario en el momento de su reingreso.",
            "Marta López",
            "- Grado personal: 22.",
            "- Último puesto: Jefa de Departamento, nivel 24, complemento específico de 10.000 euros, Ministerio de Turismo.",
            "Abel Rosado",
            "- Grado personal: 20.",
            "- Último puesto: Técnico de control, nivel 22, complemento específico de 6.500 euros, Ministerio de Consumo.",
            "Marta Marín",
            "- Grado personal: 20.",
            "- Último puesto: Jefa de Negociado, nivel 20, complemento específico de 7.000 euros, Ministerio del Interior.",
            "María Martín",
            "- Grado personal: 22.",
            "- Último puesto: Jefa de Negociado, nivel 20, complemento específico de 7.000 euros, Ministerio del Interior.",
        ]),
        # El aula pregunta por Abel Rosado en la 6, pero la ficha es de María Martín.
        "enunciados": {n: "%s obtuvo su último puesto por %s. ¿Qué características tendrá el puesto que se le adjudique al reingresar?" % x
                       for n, x in {1: ("Marta López", "libre designación"), 2: ("Marta López", "concurso"),
                                    3: ("Abel Rosado", "libre designación"), 4: ("Abel Rosado", "concurso"),
                                    5: ("Marta Marín", "concurso"), 6: ("María Martín", "concurso")}.items()},
    },
}


def main(origen, destino):
    d = json.load(open(origen, encoding="utf8"))
    preguntas, casos = [], {}
    for clave, (grupo, abr) in GRUPOS.items():
        for it, t in enumerate(d[clave], 1):
            cid = None
            if grupo == "supuestos":
                cid = f"caso-{it:02d}"
                casos[cid] = {"id": cid, "titulo": titulo_caso(t["test"]), "texto": parrafos(REESCRITOS.get(t["test"], {}).get("caso") or t.get("caso", ""))}
            for q in t["preguntas"]:
                r = {"id": f"{abr}-{it:02d}-{q['n']:03d}", "origen": grupo, "test": t["test"], "n": q["n"],
                     "enunciado": parrafos(REESCRITOS.get(t["test"], {}).get("enunciados", {}).get(q["n"]) or q["enunciado"]), "opciones": [limpio(o) for o in q["opciones"]]}
                if cid:
                    r["caso"] = cid
                if re.search(r"pregunta anterior", r["enunciado"], re.I):
                    r["sigueA"] = f"{abr}-{it:02d}-{q['n']-1:03d}"
                preguntas.append(r)
    json.dump({"calendarios": {}, "casos": casos, "preguntas": preguntas},
              open(destino, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(len(preguntas), "preguntas,", len(casos), "casos,", sum("caso" in p for p in preguntas), "en casos")


main(sys.argv[1], sys.argv[2])
