"""Da forma de lista a la nota «Ojo» de cada pregunta para que se lea de un vistazo.

La nota se escribe en los lotes como texto corrido. Aquí se parte en dos apartados, «Ojo» (lo que va
antes de «En clase:») y «En clase» (lo que dijo el profesor), y cada frase pasa a ser una viñeta.
Una frase del tipo «Encabezado: paso uno; paso dos; paso tres» se abre en subviñetas, y las líneas
que empiezan por «a)», «b)»... cuelgan de la viñeta anterior.

Formato de salida, que pinta js/app.js:
  # Título del apartado
  - viñeta
    - subviñeta

Una nota que ya viene con ese formato en el lote (lleva líneas «# » o «- ») se deja tal cual: así se
puede escribir a mano la que pida más cuidado."""
import re

# Palabras tras las que un punto no cierra la frase.
ABREV = {"art", "arts", "núm", "apdo", "apdos", "pág", "págs", "sr", "sra", "d", "dña", "ss", "aprox",
         "máx", "mín", "p", "ej", "vid", "cfr", "disp", "adic", "trans", "transit", "ap", "apart", "lit"}
FIN = re.compile(r"[.?!](?:\*\*)?(?:»|\))?\s+(?=[«¿(*]*[A-ZÁÉÍÓÚÑ0-9])")
LETRA = re.compile(r"^\(?[a-z0-9]{1,2}\)\s")


def frases(t):
    """Parte un párrafo en frases sin cortar en «art. 14» ni dentro de paréntesis."""
    out, ini = [], 0
    for m in FIN.finditer(t):
        antes = t[ini:m.start() + 1]
        palabra = re.search(r"([\wÁÉÍÓÚÑáéíóúñ]+)\.$", antes.rstrip("*»)"))
        if palabra and (palabra.group(1).lower() in ABREV or len(palabra.group(1)) == 1):
            continue
        if antes.count("(") > antes.count(")"):
            continue
        out.append(t[ini:m.end()].strip())
        ini = m.end()
    out.append(t[ini:].strip())
    # Un rótulo suelto en negrita («**Clave.**») va con la frase que le sigue.
    junta = []
    for f in filter(None, out):
        if junta and re.fullmatch(r"\*\*[^*]{1,30}\*\*", junta[-1]):
            junta[-1] += " " + f
        else:
            junta.append(f)
    return junta


def partir(t, sep):
    """Parte por `sep` fuera de paréntesis."""
    trozos, nivel, cur = [], 0, ""
    for c in t:
        nivel += (c == "(") - (c == ")")
        if c == sep and nivel == 0:
            trozos.append(cur)
            cur = ""
        else:
            cur += c
    return trozos + [cur]


def mayuscula(t):
    i = 0
    while i < len(t) and t[i] in "«¿(*":
        i += 1
    return t[:i] + t[i:i + 1].upper() + t[i + 1:] if i < len(t) else t


def rotulo(t):
    """«Trampa del tramo: 503 y 587...» pone en negrita el rótulo corto que abre la viñeta."""
    if t.startswith("**"):
        return t
    m = re.match(r"([^:;,.()«»*]{2,45}):\s+(?=\S)", t)
    if m and len(m.group(1).split()) <= 6 and not re.search(r"\d", m.group(1)):
        return "**" + m.group(1) + ":** " + t[m.end():]
    return t


def vinetas(texto):
    """Convierte un apartado en una lista de (viñeta, [subviñetas])."""
    items = []
    for linea in filter(None, (l.strip() for l in texto.split("\n"))):
        if LETRA.match(linea) and items:
            items[-1][1].append(linea)
            continue
        if linea.startswith("· "):  # ya era una viñeta: entera, sin partir en frases
            v = rotulo(mayuscula(linea[2:].strip()))
            if items and items[-1][0].rstrip("*").endswith(":"):
                items[-1][1].append(v)
            else:
                items.append((v, []))
            continue
        for f in frases(linea):
            f = re.sub(r"^\*\*([^*:]{1,45}):\*\*\s*", r"\1: ", f)
            pasos = [p.strip() for p in partir(f, ";")]
            dos = partir(pasos[0], ":") if len(pasos) >= 3 else []
            if len(dos) >= 2 and dos[0] and len(dos[0].split()) <= 8:
                pasos[0] = ":".join(dos[1:]).strip()
                hijos = [mayuscula(re.sub(r"^y,?\s+", "", p)).rstrip(".") + "." for p in pasos if p]
                items.append(("**" + mayuscula(dos[0].strip()) + ":**", hijos))
            else:
                items.append((rotulo(mayuscula(f)), []))
    return items


def estructurar(ojo):
    if re.search(r"(^|\n)(# |- )", ojo):
        return ojo
    i = ojo.find("En clase:")
    partes = [("Ojo", ojo[:i] if i >= 0 else ojo), ("En clase", ojo[i + 9:] if i >= 0 else "")]
    out = []
    for titulo, texto in partes:
        items = vinetas(texto.strip())
        if not items:
            continue
        out.append("# " + titulo)
        for v, hijos in items:
            out.append("- " + v)
            out += ["  - " + h for h in hijos]
    return "\n".join(out)


if __name__ == "__main__":
    import glob, json, sys
    R = {}
    for f in sorted(glob.glob("tools/respuestas/*.json")):
        R.update(json.load(open(f, encoding="utf8")))
    for k in sys.argv[1:]:
        print(k + "\n" + estructurar(R[k]["ojo"]) + "\n")
