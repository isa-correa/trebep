# Test de oposición C1 AGE: TREBEP

Exámenes tipo test del Estatuto Básico del Empleado Público (TREBEP, Bloque IV), con las respuestas explicadas. Misma app que [ley-39](https://github.com/isa-correa/ley-39): Examen y Supuestos, estadísticas y repaso de falladas, todo guardado en el navegador (claves `trebep-*`).

Se publica tal cual en GitHub Pages: no necesita compilar nada. Solo hay que subir `index.html`, `css`, `js` y `data`.

## Estado

- Las **1034 preguntas** del aula virtual están extraídas en `tools/preguntas.json` (con id estable): 16 tests de autoevaluación (275), 10 oficiales (195), 5 de votaciones (162), 17 exámenes (241), 2 ejercicios (27) y 12 supuestos (134).
- Las respuestas razonadas se van añadiendo en `tools/respuestas/*.json`. Solo entran en la web las preguntas con respuesta, y un supuesto solo sale cuando tiene todas las suyas.
- Los apuntes del profesor (`TREBEP_apuntes_fuente.html`) llegan al TREBEP completo (arts. 1 a 100 y las disposiciones adicionales de interés), el RD 365/1995, el RD 364/1995 (arts. 1 a 27), el RD 33/1986 y el Decreto 315/1964. Lo que marca como estrella, clave de examen o poco preguntado está en `tools/marcas.py`, y sus explicaciones y ejemplos de clase van en el campo `ojo` de cada pregunta, empezando por «En clase:». Las marcas reconocen también el RD 33/1986 (`RD33 19`), el RD 364/1995 (`RD364 25`), el Decreto 315/1964 (`DEC315 62`) y las disposiciones adicionales (`DA 17`), cada una con su prefijo. En los supuestos, cada pregunta lleva antes de las opciones «Cómo se razona» (pasos numerados) y «Truco para el examen»; son apartados que se escriben a mano en el `ojo` con líneas `# ` (ver `tools/notas.py`). Están hechos los de las clases prácticas 4 y 5.

## Flujo

1. `python3 tools/normalizar.py tools/origen-trebep-todo.json tools/preguntas.json` limpia el JSON de origen y asigna ids (`au-01-001`: origen, test, pregunta).
2. Las respuestas van en `tools/respuestas/lote-NN.json`, por id:
   ```json
   {"au-01-001": {"bloque": "ambito", "precepto": "Art. 1.1 del TREBEP", "correcta": 1,
                  "justificaciones": ["No. ...", "Es esta. ...", "No. ...", "No. ..."]}}
   ```
   `correcta` es el índice desde 0; `justificaciones` lleva una por opción. Opcionales: `ojo`, `revisar` y `correctas` (respuesta múltiple, solo en supuestos). También `enunciado` y `opciones`, que sustituyen a los del aula cuando una reforma los deja desfasados (como el RDL 42/2026). Una pregunta repetida en otro test hereda la respuesta de la primera.
3. Los cambios sueltos sobre una respuesta ya escrita van en `tools/ajustes/*.json`, por id, sin tocar su lote: `en_clase`, `truco` y `razona` (listas de textos) se añaden a los apartados «En clase», «Truco para el examen» y «Cómo se razona» de la nota; cualquier otro campo (`bloque`, `precepto`, `ojo`...) sustituye al del lote. El id tiene que ser el de la primera pregunta de las repetidas.
4. `python3 tools/construir.py` valida y genera `data/trebep.js`. Si algo no cuadra, avisa y para. Sube el número `?v=` en `index.html` cuando cambien los datos.

Bloques: `ambito`, `clases`, `derechos`, `retribuciones`, `negociacion`, `representacion`, `jornada`, `deberes`, `acceso`, `adquisicion`, `provision`, `situaciones`, `disciplina`, `otros`, `rd365`, `rd33`, `ley30` y `rd2271`, que reúnen las preguntas que solo citan el RD 365/1995, el RD 33/1986, la Ley 30/1984 o el RD 2271/2004 (nombres en `tools/construir.py`).

## Orígenes

Autoevaluación, Oficiales, Votaciones, Exámenes y Ejercicios salen en Examen. Supuestos va ordenado como «Clases prácticas Bloque IV» del aula virtual: un desplegable por clase práctica con sus cuestionarios (los Exámenes 1 a 17), ejercicios, mini supuestos y supuestos, en el mismo orden. El orden y los títulos están en `CLASES`, en `tools/construir.py`: cuando haya una clase nueva, se añade ahí. Los cuestionarios y ejercicios siguen saliendo también en Examen.

## Apuntes (tools/volumen.py)

La pestaña Apuntes lleva el volumen «TREBEP · Apuntes» (140 hojas A4 apaisadas, arts. 1 a 100, RD 365/1995, RD 364/1995 arts. 1 a 58, RD 33/1986 y Decreto 315/1964): una entrada con el método del supuesto y los señuelos, diecinueve bloques con su teoría y su práctica (ámbito, clases de empleados, derechos, carrera, retribuciones, negociación colectiva, representación, jornada, permisos y vacaciones, código de conducta, acceso, pérdida de la condición, planificación y estructura, provisión y movilidad, situaciones administrativas, régimen disciplinario, cooperación y disposiciones adicionales, RD 33/1986, Decreto 315/1964 y RD 364/1995) y un cierre con cifras y plazos, quién decide y el ciclo de vida del funcionario. Se importa con:

```bash
python3 tools/construir.py                                  # primero, para que data/trebep.js tenga las preguntas
mkdir -p /tmp/hojas && cp /ruta/a/2_Apuntes_por_bloques/*/*.pdf /tmp/hojas/
python3 -I tools/volumen.py /tmp/hojas                     # PDF -> img/esquemas/*.webp y data/esquemas.js
```

Hace falta PyMuPDF y Pillow. Cada hoja declara en `HOJAS` qué artículos cubre (con apartado, como `87.1`, si es más concreta; los del RD 365/1995 con prefijo, como `RD365 12`), y cada pregunta recibe hasta 5 hojas de teoría cuyos artículos coinciden con los de su precepto (las más concretas primero), que salen en el botón «Consultar apuntes». Las hojas de entrada, práctica y cierre salen en Apuntes pero no cuelgan de ninguna pregunta. Para añadir una hoja nueva: ponla en la carpeta con su número (una hoja intercalada lleva letra, como la 05b), añade una línea a `HOJAS` (y a `BLOQUES` si hay bloque nuevo) y vuelve a ejecutar. Sube el número `?v=` de `esquemas.js` en `index.html` para que el móvil no use la versión guardada.

## Movimiento

Las animaciones van en `js/movimiento.js`, con GSAP 3.13 y su plugin Flip copiados en `js/vendor/` (sin CDN). Con "reducir movimiento" activado no se anima nada.
