"""Lo que el profesor marca en TREBEP_apuntes_fuente.html como estrella, clave de examen o poco preguntado.

Los apuntes llegan al TREBEP completo (arts. 1 a 100, con las disposiciones adicionales de interés), al RD 365/1995,
al RD 364/1995 (arts. 1 a 27), al RD 33/1986 y al Decreto 315/1964, cada norma con su nombre. Cuando se actualice el HTML, se añaden aquí las marcas
nuevas y se vuelve a ejecutar tools/construir.py.

Cada marca se ata a artículos del TREBEP. Una pregunta recibe la marca si su precepto cita ese artículo
(o ese apartado: "10.4" atrapa "art. 10.4" y "art. 10.4.a)", pero no "art. 10.5").
Si a una pregunta le tocan varias, gana la de más nivel: estrella, luego clave, luego poco.
Entre dos del mismo nivel gana la que va antes en la lista: por eso las concretas van delante de las generales.

Para añadir una marca: una línea más en MARCAS con (nivel, artículos, lo que dice el profesor).
Los artículos van separados por comas; "75-83" es un rango de artículos enteros.
Los del RD 365/1995 llevan delante "RD365 " ("RD365 12, RD365 13"): así el art. 13 del RD no se confunde con
el art. 13 del TREBEP. Igual el RD 364/1995 ("RD364 25"). Igual el RD 33/1986 ("RD33 19"), el Decreto 315/1964 ("DEC315 62") y las disposiciones
adicionales del TREBEP ("DA 17"). Un precepto que cita otra norma (Ley 30/1984...) no recibe marcas del TREBEP.
Después, volver a ejecutar python3 tools/construir.py.
"""
import re

NIVELES = {"estrella": 3, "clave": 2, "poco": 1}

# ("estrella" | "clave" | "poco", "artículos", "lo que dice el profesor")
MARCAS = [
    # ---------- Estrella: el profesor dice que es casi seguro o «clarísima pregunta» ----------
    ("estrella", "4", "Artículo fundamental y de «casi seguro pregunta»: las ocho letras de personal con legislación propia, al que el Estatuto solo se aplica si esa legislación lo dice."),
    ("estrella", "11.1", "«Clarísima pregunta»: según la duración del contrato, el laboral es fijo, por tiempo indefinido o temporal."),

    # ---------- Clave de examen: lo que marca como importante, IMP o ya preguntado ----------
    ("clave", "2.3", "Pregunta típica: qué partes del TREBEP no se aplican al personal docente y estatutario de los Servicios de Salud."),
    ("clave", "6", "Marcado como importante: las leyes de Función Pública las aprueban las Cortes Generales y las asambleas legislativas autonómicas."),
    ("clave", "8", "«Pregunta regalo»: solo hay cuatro clases de empleados públicos y el personal directivo no es una de ellas."),
    ("clave", "10", "El profesor le da en torno a un 50 % de probabilidad de pregunta: los interinos, sus cuatro supuestos y plazos, el cese y su régimen."),
    ("clave", "13", "Marcado como importante, con la nota «no es empleado público». Trampa de test: en su designación falta la igualdad."),
    ("clave", "14.a", "Ya preguntado en Administrativo libre 2019 y en la estabilización de 2021: la inamovilidad es solo de los funcionarios de carrera."),
    ("clave", "14.p", "Marcado como IMP: la libre asociación profesional parece colectiva, pero es un derecho individual. Es trampa."),
    ("clave", "18", "Marcado como importante, con la nota «sí hay examen»: requisitos de ingreso, dos años en el subgrupo inferior y superar las pruebas."),

    # ---------- Arts. 31 a 84 (clases 2 y 3) ----------
    # Estrella
    ("estrella", "37", "El profesor lo llama «súper importante» y dice que es el artículo que más cae: preguntas de «cuál de estas materias se negocia y cuál no». Con las exclusiones del apartado 2 se contesta más del 90 %."),
    ("estrella", "39.5", "«Pregunta clarísima de examen» (Auxiliar, Administrativo e incluso Gestión): la escala de miembros de la junta de personal. Hay que saber dibujarla al empezar el examen."),
    ("estrella", "48.a", "Es el permiso que más preguntan: enfermedad grave, hospitalización o intervención, con 5 días hábiles en 1.er grado y 4 en 2.º."),
    ("estrella", "70.1", "«Preguntada cuatro o cinco veces literal»: la oferta de empleo público se ejecuta en un plazo improrrogable de tres años."),

    # Clave de examen
    ("clave", "48.i, 48.k, 48.l", "Marcados como IMP: reducción de hasta el 50 % con retribución íntegra (un mes), asuntos particulares (6 días) y matrimonio (15 días naturales)."),
    ("clave", "48", "El profesor lo marca como el artículo que más preguntan: permisos por días. Los grados de parentesco son la base de casi todas las preguntas."),
    ("clave", "35", "Marcado como importante: las mesas se constituyen con la mayoría absoluta sindical y ninguna parte supera los 15 miembros."),
    ("clave", "36", "«El legislador no ha estado muy afortunado»: tres mesas generales con nombres casi idénticos. En el examen se suele escribir «mesa general de funcionarios y laborales» o «la del art. 36.3»."),
    ("clave", "38", "Primera pregunta clásica: los funcionarios firman pactos y acuerdos, no convenios colectivos; el acuerdo necesita ratificación del órgano de gobierno."),
    ("clave", "39.1, 39.2, 39.3, 39.4", "Marcado como importante: delegados de personal (de 6 a 49 funcionarios) y juntas de personal (desde 50). Es la primera pregunta clásica del artículo."),
    ("clave", "40.1.c", "Marcado como IMP: se informa a la junta solo de las sanciones por faltas muy graves."),
    ("clave", "41.1.d", "Marcado como IMP: el crédito de horas mensuales (15, 20, 30, 35 y 40, por tramos de funcionarios)."),
    ("clave", "42", "Marcado como IMP: el mandato es de cuatro años, no cinco."),
    ("clave", "44", "Marcado como importante; la letra d (juntas con listas cerradas y proporcional, delegados con listas abiertas y mayoritario) como IMP."),
    ("clave", "46", "Marcada como pregunta habitual: quién puede convocar una reunión (incluido el 40 % de los empleados)."),
    ("clave", "47.2, 47.3", "El profesor dice que pueden preguntar el teletrabajo (art. 47 bis): voluntario, reversible y con los mismos deberes y derechos."),
    ("clave", "49.2, 49.d", "Marcados como IMP: las reglas comunes del disfrute interrumpido (preaviso de 15 días, semanas completas) y la reducción con retribución íntegra por violencia de género si es de un tercio o menos."),
    ("clave", "50.2", "Pregunta de examen: las vacaciones que un permiso o una baja impiden disfrutar se pueden tomar hasta 18 meses después del final del año."),
    ("clave", "50.3", "Marcado como IMP: las vacaciones no se compensan en dinero, salvo que la relación acabe por causas ajenas a la voluntad del funcionario."),
    ("clave", "57.5", "Marcado como IMP: solo por ley se puede eximir del requisito de la nacionalidad para acceder como funcionario."),
    ("clave", "59", "Marcado como IMP: cupo de reserva de al menos el 7 % para discapacidad (10 % en la AGE) y 2 % para discapacidad intelectual."),
    ("clave", "60", "Marcado como IMP: los órganos de selección son colegiados, a título individual, y no los integran altos cargos, interinos ni eventuales."),
    ("clave", "61.6, 61.7", "Marcados como IMP: el concurso solo es sistema selectivo de funcionarios por ley y de forma excepcional; el laboral fijo tiene oposición, concurso-oposición y concurso."),
    ("clave", "64", "Marcado como muy preguntado: la renuncia no puede aceptarse con expediente disciplinario ni con auto de procesamiento o de apertura de juicio oral."),
    ("clave", "70", "Marcado como IMP: oferta de empleo público de nuevo ingreso, hasta un 10 % adicional y tres años improrrogables."),
    ("clave", "71.3", "Pregunta de examen: los contenidos mínimos de los registros se fijan mediante convenio de Conferencia Sectorial."),
    ("clave", "73", "Marcado como IMP: derecho al desempeño de un puesto, movilidad funcional sin merma de retribuciones y agrupación de puestos."),
    ("clave", "75.2", "«Pregunta regalo»: los cuerpos y escalas se crean, modifican y suprimen por ley."),
    ("clave", "79.2", "Posible pregunta de examen: el plazo mínimo para volver a concursar lo fijan las leyes de Función Pública, no el TREBEP (en la AGE, dos años)."),
    ("clave", "82", "El profesor dice que es lo que se pregunta tal cual: traslado forzoso, y la víctima de violencia de género no necesita vacante de necesaria cobertura, la del terrorismo sí."),

    # ---------- Arts. 85 a 92 (clase 4, situaciones administrativas) ----------
    ("estrella", "87.1", "IMP y «pregunta clarísima»: la lista de servicios especiales es de las más repetidas, con matices cada vez más rebuscados (misión de más de seis meses, Tribunal de Cuentas, alcaldes con dedicación exclusiva, asesores de grupos parlamentarios)."),
    ("clave", "85", "Pregunta típica: cuál no es situación básica. Expectativa de destino, excedencia forzosa, incentivada y por servicios en el sector público son del RD 365/1995, no del art. 85.1."),
    ("clave", "87", "Servicios especiales, marcado como IMP: se cobra lo del cargo más los trienios, computa para todo y no hay reserva del puesto concreto."),
    ("clave", "88", "Se preguntaba a menudo con el nombre cambiado: es «servicio en otras Administraciones Públicas», no el antiguo «servicio en Comunidades Autónomas»."),
    ("clave", "89.2", "Marcada como IMP: la excedencia voluntaria por interés particular, con cinco años de servicios previos, sin derechos y sin poder concederse con un expediente disciplinario en curso."),
    ("clave", "89.4", "Pregunta de examen: los aspectos comunes de la excedencia por cuidado de familiares (periodo único por sujeto causante, cómputo y dos años de reserva)."),
    ("clave", "89.5", "Marcada como IMP: violencia de género o sexual, con dos meses de retribuciones íntegras y seis de reserva, prorrogables hasta dieciocho."),

    # ---------- RD 365/1995 (se estudia con el Título VI) ----------
    ("clave", "RD365 7", "Pregunta de examen y de caso práctico: a qué puesto se reingresa desde servicios especiales, según se obtuviera el último por libre designación o por concurso."),
    ("clave", "RD365 12", "Marcada como IMP: la expectativa de destino. El máximo de un año se ha preguntado cuatro o cinco veces."),
    ("clave", "RD365 13", "Marcada como IMP: la excedencia forzosa, a la que se llega tras la expectativa de destino o tras una suspensión sin puesto en seis meses."),
    ("clave", "RD365 15", "El profesor la llama «la más difícil» y está entre las tres situaciones no básicas más preguntadas: no confundirla con el servicio en otras AAPP."),
    ("clave", "RD365 22", "Pregunta de examen: el reingreso desde la suspensión firme se pide con un mes de antelación y la Administración tiene seis meses para dar puesto."),

    # ---------- Arts. 93 a 98 (clase 5, régimen disciplinario) ----------
    # El profesor: «casi seguro que cae al menos una» (más de un 90 %) y «carne de supuesto».
    ("estrella", "95.2.n", "«La más preguntada»: incumplir las incompatibilidades es muy grave solo si da lugar a una situación de incompatibilidad (no te la habrían concedido). Si te la habrían concedido y no la pediste, es grave."),
    ("estrella", "97", "IMP y «clarísima, pero clarísima pregunta de examen»: infracciones 3 años, 2 años y 6 meses; sanciones 3, 2 y 1 año. Truco: infracciones inferior, sanciones superior. La falta cuenta desde que se comete (si es continuada, desde que cesa); la sanción, desde la firmeza."),
    ("clave", "94.2", "IMP y «clara pregunta de examen»: los cinco principios. Ojo si dicen «irretroactividad» a secas: las disposiciones favorables sí son retroactivas."),
    ("clave", "94.3", "Pregunta de examen: con indicios de criminalidad se suspende el expediente y se avisa al Ministerio Fiscal, y los hechos probados por sentencia firme vinculan a la Administración."),
    ("clave", "95", "IMP y «pregunta de examen de manual»: saber si una falta es muy grave. El TREBEP solo lista las muy graves; las graves y leves están en el RD 33/1986."),
    ("clave", "96", "IMP: la separación del servicio solo por falta muy grave (también al interino), máximo de 6 años de suspensión y readmisión obligatoria del laboral fijo con despido improcedente."),
    ("clave", "98.3, 98.4", "IMP: la suspensión provisional, máximo 6 meses en el expediente (salvo paralización por el interesado) y lo que dure la prisión provisional en el proceso judicial, sin perder el puesto."),
    ("clave", "93", "Tres posibles preguntas de examen: se aplica también al laboral, el inductor responde igual que el autor y el encubridor solo si la falta consumada es muy grave o grave y causa daño grave."),

    # ---------- RD 33/1986 (reglamento disciplinario de la AGE, anexo del régimen disciplinario) ----------
    # Es normativa específica de los funcionarios del Estado: desarrolla el Título VII y el profesor lo da con su nombre.
    ("estrella", "RD33 19", "«Clarísima pregunta de examen»: la responsabilidad disciplinaria se extingue por cinco causas (cumplimiento de la sanción, muerte, prescripción de la falta, prescripción de la sanción e indulto o amnistía). Perder la condición de funcionario extingue el procedimiento, pero no la responsabilidad civil ni la penal."),
    ("clave", "RD33 7.g", "Marcada como «muy preguntada»: intervenir en un procedimiento cuando concurre una causa de abstención. En el RD 33/1986 es falta grave; el TREBEP no la lista entre las muy graves."),
    ("clave", "RD33 7.l, RD33 8.a", "El número que decide es 10 horas: el incumplimiento injustificado de la jornada, acumulado en un mes natural (del día 1 al último), es falta grave si llega a 10 horas y leve si no llega."),
    ("clave", "RD33 7.p", "Ejemplo que el profesor repite en clase: fichar por otro compañero o evadir el control horario es falta grave. Cree que está en el catálogo por el descrédito que supone para la imagen pública de la Administración."),
    ("clave", "RD33 7", "El TREBEP solo lista las muy graves; las graves están en el art. 7 del RD 33/1986 (hasta la letra q) y las leves en el art. 8 (cinco). Truco del profesor: la que no es ni muy grave ni leve, es grave. Los adjetivos deciden: grave desconsideración es grave, simple incorrección es leve."),
    ("clave", "RD33 8", "Las faltas leves son solo cinco: horario injustificado sin llegar a grave, un día de falta de asistencia, incorrección, descuido o negligencia y cualquier otro incumplimiento de deberes que no sea grave ni muy grave."),
    ("clave", "RD33 16", "Lo único que el profesor destaca de las sanciones son las duraciones que el TREBEP no da. Suspensión de funciones: de 3 a 6 años por falta muy grave y hasta 3 años por falta grave. Traslado con cambio de residencia: 3 años (muy grave) o 1 año (grave) sin poder obtener destino en esa localidad, contados desde que se hace efectivo el traslado."),
    ("clave", "RD33 15", "La separación del servicio solo se impone por faltas muy graves. La suspensión y el traslado, por graves o muy graves, nunca por leves."),
    ("clave", "RD33 29", "Posible pregunta de examen: quién ordena la incoación. Regla general, el subsecretario (jefe de personal del departamento); también el director general en su ámbito y los delegados del Gobierno en los servicios periféricos. Siempre de oficio y con instructor."),

    # ---------- Título VIII y disposiciones adicionales ----------
    ("poco", "99, 100", "El Título VIII es el último del TREBEP y el profesor dice que hasta ahora no se ha preguntado: basta con entender la idea y recordar el nombre de los dos órganos, la Conferencia Sectorial de Administración Pública y, dependiente de ella, la Comisión de Coordinación del Empleo Público (esta, «bastante menos importante»)."),
    ("poco", "DA 17", "De la compensación del laboral temporal el profesor dice que no la van a preguntar. Del interino destaca que son 20 días de retribuciones fijas por año de servicio, con tope de 12 mensualidades, solo por la última interinidad y sin derecho si el cese es disciplinario o por renuncia voluntaria."),

    # ---------- Decreto 315/1964 (derogado casi del todo; ninguna pregunta del aula lo cita todavía) ----------
    ("poco", "DEC315 62, DEC315 66, DEC315 72, DEC315 73, DEC315 77", "El profesor duda mucho que se pregunte: el Decreto está derogado casi del todo. Sigue vigente la permuta, las recompensas, la licencia para estudios, la licencia por asuntos propios no retribuida (la más importante: hasta 3 meses cada 2 años) y, en teoría, el deber de residencia."),

    # Poco preguntado
    ("poco", "31.6", "El profesor dice que no cree que lo pregunten, aunque viene en la ley: legitimación de los sindicatos más representativos para recurrir contra los órganos de selección."),
    ("poco", "39.6", "El profesor lo considera poco importante: el reglamento de la junta se aprueba con dos tercios de sus miembros."),
    ("poco", "96.3", "Criterios de graduación «menos preguntados»; y la diferencia entre reiteración y reincidencia, según el profesor, «no te lo van a preguntar»."),
    ("poco", "69.2", "El profesor dice que no es pregunta habitual: el contenido de los planes de ordenación de recursos humanos."),

    # ---------- RD 364/1995, arts. 1 a 27 (clase del anexo IV) ----------
    # Estrella
    ("estrella", "RD364 9", "Esto es fundamental y «no podemos fallar»: convoca el Subsecretario del departamento al que esté adscrito el cuerpo (Inspectores de Trabajo: el de Trabajo; Instituciones Penitenciarias: el de Interior). Con Auxiliar, Administrativo y Gestión, que son interdepartamentales y están adscritos a la Secretaría de Estado de Función Pública: su Secretario de Estado."),
    ("estrella", "RD364 24", "«Clarísima pregunta de examen»: a los funcionarios en prácticas de la AGE se les da de alta en MUFACE, igual que a los de carrera. Si no superan el curso o las prácticas, pierden el derecho al nombramiento."),
    ("estrella", "RD364 25", "«Clarísima pregunta»: al funcionario de carrera lo nombra siempre el Secretario de Estado de Función Pública, sea por acceso libre o por promoción interna y sea cual sea el cuerpo. Se publica en el BOE y no se puede nombrar a más que plazas."),
    ("estrella", "RD364 26", "«Clarísima pregunta»: el primer puesto se adjudica por las peticiones de los interesados según el orden obtenido, con carácter definitivo; y por eso hay que esperar dos años para volver a concursar."),
    ("estrella", "RD364 27", "«Clarísima pregunta de examen»: interino lo nombra el Director General de la Función Pública en nuestros cuerpos y el Subsecretario del departamento en los demás. Funcionario de carrera, siempre el Secretario de Estado. El profesor dedicó una votación entera a esto."),
    # Clave de examen
    ("clave", "RD364 7", "El profesor avisa de que se repite mucho: la oferta de empleo se pregunta con la redacción del TREBEP o con la del reglamento («las que no se puedan cubrir con los efectivos existentes»), que son lo mismo. Con crédito presupuestario y de necesaria cobertura."),
    ("clave", "RD364 8", "Aprueba el Gobierno mediante real decreto del Consejo de Ministros, en el primer trimestre de cada año, a propuesta del ministro de función pública y con informe favorable de Hacienda. Por urgencia puede haber ofertas por sectores, como la de policía."),
    ("clave", "RD364 4", "El profesor lo repasa rápido pero con un matiz importante: el TREBEP no elige sistema ordinario y el RD 364/1995 sí, la oposición. El concurso es excepcional y solo por ley."),
    ("clave", "RD364 11", "Pregunta de examen: el tribunal es de número impar no inferior a cinco, con el mismo número de suplentes, y todos con titulación igual o superior a la del cuerpo (Administrativo, C1: bachiller o técnico)."),
    ("clave", "RD364 12", "El profesor dice que en la práctica solo existe una CPS en el Estado, la de nuestra oposición, que es una posibilidad y no una obligación, y que se aprueba por Orden del ministerio de función pública."),
    ("clave", "RD364 13", "Marcado como importante: no pueden ser mayoría los del mismo cuerpo, no pueden ser miembros los preparadores de los cinco años anteriores («te lo van a poner literal») y los asesores especialistas no forman parte del órgano."),
    ("clave", "RD364 14", "Prevalece la Ley 39/2015 sobre el reglamento: la alzada va ante el órgano al que esté adscrito el tribunal o la CPS (el INAP) y, solo si no tiene adscripción, ante quien nombró al presidente."),
    ("clave", "RD364 16", "Datos que pregunta: no más aprobados que plazas (el TREBEP lo matiza) y entre ejercicios 72 horas como mínimo y 45 días naturales como máximo. En nuestra oposición solo hay un ejercicio."),
    ("clave", "RD364 18", "El plazo es de 20 días hábiles (orden de bases comunes de 2017), no los 20 naturales del reglamento. Basta la declaración responsable y los requisitos se cumplen el último día del plazo."),
    ("clave", "RD364 20, RD364 21, RD364 23", "Cifras de este tramo: lista de admitidos en un mes y 10 días hábiles para subsanar; anuncios con 12 y 24 horas; documentación en 20 días hábiles, no naturales."),
    # Poco preguntado
    ("poco", "RD364 2", "El profesor dice que los planes de empleo no los han preguntado nunca. Por si acaso: los aprueba el Secretario de Estado de Función Pública."),
    # ---------- RD 364/1995, arts. 36 a 58 (clase del anexo IV, provisión de puestos) ----------
    # Estrella
    ("estrella", "RD364 41.2", "Clave que el profesor marca con «muy atentos»: dos años en el destino definitivo para concursar, salvo en el ámbito de tu Secretaría de Estado (o de tu Ministerio si no hay Secretaría de Estado). La primera plaza tras la oposición ya es definitiva. Caso de examen «con mucha maldad»: de una Secretaría de Estado a la Subsecretaría hay que esperar dos años."),
    ("estrella", "RD364 47", "«Clarísima pregunta de examen»: el concurso se resuelve en dos meses desde el día siguiente al fin del plazo de solicitudes. En el supuesto práctico aparecen juntos los 15 días hábiles de solicitudes y los dos meses."),
    ("estrella", "RD364 48", "«Clarísima pregunta de examen»: tres días hábiles o un mes de plazo posesorio; cese ordinario en tres días hábiles, diferido hasta 20 días hábiles (Subsecretario de origen), aplazado hasta tres meses (Secretaría de Estado) y prórroga de incorporación de hasta 20 días hábiles (Subsecretario de destino). El plazo posesorio es servicio activo, salvo reingreso desde excedencia voluntaria o por cuidado de hijos pasado el primer año."),
    ("estrella", "RD364 51", "Donde el profesor pide «que no falles»: el Subdirector General se nombra por libre designación y no es alto cargo (de Director General para arriba son altos cargos). Las secretarías de altos cargos van por libre designación; la secretaría de un Subdirector General, por concurso."),
    ("estrella", "RD364 50", "«A fuego»: el removido recibe un puesto provisional de su Cuerpo o Escala, en el mismo municipio, no inferior en más de dos niveles a su grado personal (no al del puesto que ocupaba), con efectos desde el día siguiente al cese. Se remueve por alteración del contenido del puesto o por falta de capacidad manifiesta (rendimiento insuficiente que no comporta inhibición)."),
    # Clave de examen
    ("clave", "RD364 36", "El profesor insiste en que el concurso es el sistema normal y la libre designación el excepcional, para puestos de especial responsabilidad o confianza que fija la RPT (C o L). No se confunde con el personal eventual, que asesora a un político y no tiene por qué ser funcionario."),
    ("clave", "RD364 37", "«Será otra pregunta de examen»: cese y toma de posesión se anotan en el Registro Central de Personal, y lo comunica el órgano de personal del ministerio, no el funcionario, en tres días hábiles. La inscripción es el acto inicial (el nombramiento) y lo demás son anotaciones."),
    ("clave", "RD364 39, RD364 40", "«Esto te lo podrían preguntar»: la Secretaría de Estado de Función Pública autoriza, pero no convoca; convoca y resuelve el Subsecretario de cada departamento. Los concursos unitarios (auxiliares y administrativos de varios ministerios) los convoca el Ministerio de Función Pública."),
    ("clave", "RD364 41.1", "Pregunta que ya han hecho un par de veces: el único que no puede concursar es el suspenso en firme, mientras dure la suspensión. Un excedente por interés particular sí puede una vez cumplidos sus dos años."),
    ("clave", "RD364 41.3", "Convivencia familiar: la petición condicionada exige que los dos obtengan destino en el mismo municipio. O los dos o ninguno."),
    ("clave", "RD364 42", "«Clara pregunta de examen»: 15 días hábiles de solicitudes, igual en concurso general y específico, y también en la libre designación."),
    ("clave", "RD364 44", "Los cinco méritos y su orden, que sirve también para desempatar: específicos del puesto, grado personal, trabajo desarrollado, cursos y antigüedad. El profesor pide recordar al menos los dos primeros. Cada mérito, entre el 10 % y el 40 %. Las titulaciones académicas no se valoran."),
    ("clave", "RD364 45", "Dos fases con mínimo en cada una: en la primera, los méritos generales; en la segunda, solo los específicos adecuados, que no se compensan con otros. Gana quien suma más entre las dos. En los concursos hay que fijar siempre una puntuación mínima."),
    ("clave", "RD364 46", "«La pregunta de examen es quién integra la comisión»: mínimo cuatro miembros por la Administración (uno a propuesta del centro directivo de personal, y en los específicos otro del centro de los puestos), sindicatos con derecho pero sin obligación y siempre en minoría, con más del 10 % de representantes, y asesores con voz y sin voto. Todos de grupo igual o superior."),
    ("clave", "RD364 49", "Los destinos de concurso son irrenunciables y voluntarios, sin indemnización por traslado. Única excepción: otro destino obtenido por convocatoria pública antes de acabar el plazo posesorio."),
    ("clave", "RD364 52, RD364 53, RD364 54, RD364 56", "Libre designación: convocatoria pública en el BOE, 15 días hábiles de solicitudes, informes (titular del centro de destino y departamento de origen, que si no contesta en 15 días naturales se entiende favorable) y nombramiento en un mes prorrogable otro mes. Hay que motivarlo, y la motivación es que el elegido cumple los requisitos y es el órgano competente quien lo valora."),
    ("clave", "RD364 58", "Cesado en libre designación: mismo trato que el removido de concurso (puesto provisional, mismo municipio, no inferior en más de dos niveles a su grado personal). En el exterior no se aplica lo del mismo municipio. La libre designación implica libre cese, siempre motivado."),
    # ---------- RD 364/1995, arts. 59 a 69 (clase del anexo IV, otras formas de provisión) ----------
    # Estrella
    ("estrella", "RD364 63", "«Clarísima pregunta de examen»: la adscripción provisional solo cabe en tres casos (remoción o cese en un puesto de concurso o libre designación, supresión del puesto y reingreso de quien no tiene reserva). No es lo natural, es una solución de urgencia, y nunca se puede dar un puesto provisional a un funcionario de nuevo ingreso."),
    ("estrella", "RD364 64.3", "«Un año prorrogable por otro, clarísima pregunta de examen»: es la duración de la comisión de servicios si el puesto no se ha cubierto con carácter definitivo. Los dos años son de la que se hace a petición de una Comunidad Autónoma (art. 69)."),
    # Clave de examen
    ("clave", "RD364 59", "El profesor avisa de que es de lo más difícil del reglamento y de que el órgano competente es lo importante: Secretaría de Estado si se cambia de ministerio en servicios centrales, Subsecretario dentro del ministerio y sus organismos autónomos, presidente o director dentro de un organismo y Delegado del Gobierno en servicios periféricos. Es mismo municipio, mismo nivel y mismo específico."),
    ("clave", "RD364 60", "«Aquí tenemos que estar muy atentos»: reasignación y Plan de Empleo van siempre juntos. Seis meses con el Subsecretario, tres meses con la Secretaría de Estado de Función Pública y después la expectativa de destino. Las dos primeras fases son obligatorias en el mismo municipio."),
    ("clave", "RD364 61", "Se mueven a la vez el puesto y su titular, y sirve cuando en el destino no hay ningún puesto vacante (la redistribución sí lo exige). Con cambio de municipio hace falta la conformidad del titular, y con cambio de ministerio lo lleva a efecto Función Pública."),
    ("clave", "RD364 62", "El profesor dice que la vía normal para volver es el concurso o la libre designación, y que la adscripción provisional es lo excepcional. El puesto provisional se convoca en un año y hay obligación de pedirlo («en la práctica no se cumple, pero da igual»)."),
    ("clave", "RD364 64", "El profesor lo repasa con detalle aunque dice que no es lo más habitual: voluntaria (urgente e inaplazable necesidad) y forzosa (concurso desierto y urgencia), plazos de 3, 8 y 30 días, reserva del puesto de origen y retribuciones del puesto que realmente se desempeña."),
    # El parser trata "66 bis" y "66 ter" como el art. 66: una sola marca para los tres.
    ("clave", "RD364 66", "El profesor dice que la movilidad por salud (66 bis) es «otro de los que a veces pueden preguntar»: informe del servicio médico oficial siempre y, solo si los motivos son del propio funcionario, también el de prevención de riesgos laborales; el puesto nuevo con complemento de destino y específico iguales o inferiores, nunca superiores; plazos de tres días hábiles o un mes, como el concurso. La violencia de género (66 ter) sigue lo mismo y el traslado es forzoso. La atribución temporal de funciones (66) no es forma de provisión: no se cambia de puesto."),
    # Poco preguntado
    ("poco", "RD364 65", "El profesor dice que «podrían preguntarme, pero ciertamente es menos pregunta»: misiones de cooperación internacional, seis meses salvo casos excepcionales, con interés de la Administración según Exteriores. Si pasan de seis meses, servicios especiales."),
    ("poco", "RD364 67, RD364 68, RD364 69", "El profesor señala que el art. 68 es obsoleto («no está derogado pero no se usa») y que la comisión de servicios que se pregunta de verdad es la del Estado, un año prorrogable por otro. Lo suyo: en el concurso de una Comunidad Autónoma, dos años de permanencia; en libre designación, informe favorable; y en la comisión a petición de la Comunidad, hasta dos años."),
    ("poco", "RD364 17", "A nosotros no nos afecta porque todos actuamos a la vez: solo hay que saber que el sorteo, único al año, lo hace la Secretaría de Estado de Función Pública."),
    ("poco", "RD364 19", "Está derogado por el RD 2271/2004, sobre acceso al empleo público de personas con discapacidad."),

    # ---------- RD 364/1995, arts. 70 a 72 (clase 7) ----------
    ("estrella", "RD364 70.6", "«Lo más complejo y de lo que más pregunta»: en comisión de servicios (y adscripción provisional) no se consolida nada. El tiempo cuenta después solo si se obtiene con carácter definitivo ese puesto u otro de nivel igual o superior (o, si es menor que la comisión pero mayor que el grado, para el nivel del definitivo). Si la comisión es de nivel inferior al grado, no cuenta. Solo vale una vez consolidado el grado inicial."),
    ("estrella", "RD364 70.3", "«Clarísima pregunta de examen»: el grado inicial es necesariamente el nivel del primer puesto, que se consolida a los dos años, salvo que se pase voluntariamente a un puesto inferior (entonces es el de este)."),
    ("estrella", "RD364 70.11", "«Clara pregunta de examen»: reconoce el grado el Subsecretario del Departamento, se comunica al Registro Central de Personal en tres días hábiles, y el grado reconocido por otra Administración se anota solo hasta el máximo del intervalo (22 en el C1) al reingresar en el mismo cuerpo."),
    ("clave", "RD364 70.2", "Para el grado hacen falta dos años continuados o tres con interrupción. Si el puesto supera el grado en más de dos niveles, se sube dos niveles cada dos años, sin pasar del nivel del puesto ni del intervalo del cuerpo. Solo consolidan los funcionarios de carrera."),
    ("clave", "RD364 70.4", "Si cambia el nivel del puesto mientras se ocupa, todo el tiempo se cuenta con el nivel más alto en que estuvo clasificado."),
    ("clave", "RD364 70.5", "Un destino de nivel superior cuenta solo; uno de nivel inferior permite contar el tiempo en puestos altos para el grado del nivel inferior, a instancia del funcionario."),
    ("clave", "RD364 70.7, RD364 70.8", "Culpa cero (reasignación en sus dos primeras fases, expectativa de destino, supresión o alteración del puesto): el tiempo cuenta íntegro. Un poquito de culpa (removido de concurso o cesado en libre designación): la adscripción provisional no interrumpe solo si dura menos de seis meses."),
    ("clave", "RD364 70.9, RD364 70.10", "Situaciones protegidas que no interrumpen: servicios especiales (se cuenta como el último puesto en servicio activo) y excedencia por cuidado de familiares (el profesor dice que cuenta todo el tiempo por el art. 89.4 del TREBEP). La excedencia voluntaria por interés particular o agrupación familiar sí interrumpe."),
    ("clave", "RD364 70.12", "Pregunta de examen: el grado garantiza, como mínimo, el complemento de destino de su nivel, aunque se ocupe un puesto inferior (con grado 25 y un puesto provisional de nivel 23 se cobra el del 25)."),
    ("clave", "RD364 71", "Usa los intervalos vigentes de la DT 6.ª del RDL 6/2023 (C1 de 16 a 22, como dice el profesor): A1 de 24 a 30, A2 de 20 a 26, B de 18 a 24, C1 de 16 a 22 y C2 de 14 a 18. Nadie puede ocupar puestos fuera del intervalo de su grupo."),
    ("clave", "RD364 72", "Garantías del puesto: el desempeño provisional lo atribuyen los Subsecretarios, los Presidentes o Directores de OO.AA. y los Delegados del Gobierno; el puesto es del cuerpo, del mismo municipio y no inferior en más de dos niveles al grado. Quien cese por supresión o alteración del puesto sigue cobrando las complementarias del anterior un máximo de tres meses."),

    # ---------- RD 364/1995, arts. 73 a 80 y disposiciones (clase 8, promoción interna) ----------
    ("clave", "RD364 76", "«Muy importante hacerlo en un práctico»: los dos años de antigüedad se tienen que cumplir en el cuerpo desde el que se promociona (no en otro cuerpo ni en otra Administración) el día en que termina el plazo de presentación de solicitudes, no al salir la convocatoria. Ese mismo día hay que tener la titulación del cuerpo al que se aspira (grado para el A2)."),
    ("clave", "RD364 78.1", "«Algo clave, esa sí que es una pregunta de examen»: primer derecho de quien asciende por promoción interna, la preferencia para cubrir las vacantes de la convocatoria sobre los del turno libre. En la práctica no se usa, porque la promoción interna se convoca aparte."),
    ("clave", "RD364 78.2", "Segundo derecho, y el que sí se usa: quedarse en el mismo puesto u otro del mismo Ministerio y municipio. Lo autoriza el Ministerio de Función Pública, a propuesta del Ministerio donde se está destinado y a solicitud de la persona, y se queda fuera de la adjudicación por orden de puntuación. No es un derecho absoluto: la convocatoria puede excluirlo."),
    ("clave", "RD364 78.3", "Tercer derecho: conservar el grado consolidado en el cuerpo de origen, a petición propia y solo si está en el intervalo del nuevo cuerpo (grado 20 en el A2, que va de 20 a 26). Quien llega por turno libre no lo tiene: consolida como inicial el nivel de su primer puesto. Si el grado no cabe, el tiempo de servicio en el cuerpo de origen puede aplicarse, a su solicitud, para consolidar el grado en el nuevo."),
    ("clave", "RD364 DA 2", "El profesor la explica porque conecta con el art. 71.2: un funcionario designado personal eventual pasa a servicios especiales, salvo que opte por seguir en servicio activo, y solo puede optar si el nivel del puesto eventual cabe en el intervalo de su grupo (C1: de 16 a 22, así que con un 26 o un 28 no puede)."),
    ("clave", "RD364 DA 5", "«Esta sí que la han preguntado en un examen»: permiso retribuido de tres días hábiles (sin cambio de residencia) o de un mes (con cambio) a partir de la toma de posesión. Vale por turno libre y por promoción interna: no es un derecho de la promoción interna. No lo tiene quien va a reingresar al servicio activo, como el de excedencia voluntaria por interés particular."),
    ("clave", "RD364 DA 9", "Se preguntaba muchísimo: del C2 al C1 la titulación se sustituye por diez años en el C2, o por cinco años más un curso específico de formación. Los dos años del art. 76 se exigen igualmente."),
    ("poco", "RD364 77", "El profesor avisa de que no es una típica pregunta de examen: la exención de pruebas ya acreditadas en el ingreso al cuerpo de origen es una posibilidad («podrá»), y en la práctica de Administrativo a Gestión no se exime casi nada."),
]


def _specs(texto):
    """'10.4, 10.5' -> [('10', '4'), ('10', '5')]; '75-83' -> un spec por artículo."""
    res = []
    for parte in texto.split(","):
        parte = parte.strip()
        pre = ""
        for corto, largo in (("RD364 DA ", "RD364:DA:"), ("RD365 ", "RD365:"), ("RD364 ", "RD364:"), ("RD33 ", "RD33:"), ("RD2271 ", "RD2271:"), ("L30 ", "L30:"), ("DEC315 ", "DEC315:"), ("DA ", "DA:")):
            if parte.startswith(corto):
                pre, parte = largo, parte[len(corto):].strip()
                break
        m = re.fullmatch(r"(\d+)-(\d+)", parte)
        if m:
            res += [(pre + str(a), "") for a in range(int(m.group(1)), int(m.group(2)) + 1)]
            continue
        m = re.fullmatch(r"(\d+)((?:\.\w+)*)", parte)
        if m:
            res.append((pre + m.group(1), m.group(2).lstrip(".")))
    return res


ORDINALES_DA = {"primera": 1, "segunda": 2, "tercera": 3, "cuarta": 4, "quinta": 5, "sexta": 6, "séptima": 7,
                "octava": 8, "novena": 9, "décima": 10, "undécima": 11, "duodécima": 12, "decimotercera": 13,
                "decimocuarta": 14, "decimoquinta": 15, "decimosexta": 16, "decimoséptima": 17}


def _disposiciones(trozo):
    """Disposiciones adicionales que cita un trozo: 'DA 13.ª y 14.ª' o 'Disposición adicional decimotercera' -> {13, 14}."""
    res = set()
    for m in re.finditer(r"\bDAs?\s+((?:\d+\s*\.?\s*[ªº]\.?(?:\s*(?:y|,)\s*)?)+)", trozo):
        res.update(int(n) for n in re.findall(r"\d+", m.group(1)))
    for m in re.finditer(r"[Dd]isposici[oó]n adicional\s+(\w+)", trozo):
        if m.group(1).lower() in ORDINALES_DA:
            res.add(ORDINALES_DA[m.group(1).lower()])
    for m in re.finditer(r"[Dd]isposici[oó]n adicional\s+(\d+)\s*\.?\s*[ªº]", trozo):  # «Disposición adicional 5.ª»
        res.add(int(m.group(1)))
    return res


def citas(precepto):
    """Artículos que cita un precepto: 'Art. 10.4 del TREBEP' -> {('10', '4')}; 'Art. 12.1 del RD 365/1995' -> {('RD365:12', '1')}.
    El RD 33/1986 lleva 'RD33:', el Decreto 315/1964 'DEC315:', el RD 2271/2004 'RD2271:', la Ley 30/1984 'L30:' y las disposiciones adicionales ('DA 13.ª') 'DA:'."""
    res = set()
    for trozo in re.split(r";|\s+y\s+(?=arts?\b)|,\s*(?=arts?\b)", precepto, flags=re.I):
        # Las disposiciones adicionales del RD 364/1995 no son las del TREBEP: llevan su propio prefijo.
        pre_da = "RD364:DA:" if "364/1995" in trozo else "DA:"
        res.update((pre_da + str(n), "") for n in _disposiciones(trozo))
        m = re.search(r"\barts?\b\.?\s*(.*)", trozo, re.I)
        if not m:
            continue
        # De qué norma es el trozo: las que tienen marcas propias llevan prefijo; otra ley o reglamento no cuenta como TREBEP.
        if "365/1995" in trozo:
            pre = "RD365:"
        elif "364/1995" in trozo:
            pre = "RD364:"
        elif "33/1986" in trozo:
            pre = "RD33:"
        elif "315/1964" in trozo:
            pre = "DEC315:"
        elif "2271/2004" in trozo:
            pre = "RD2271:"
        elif "30/1984" in trozo:
            pre = "L30:"
        elif "TREBEP" not in trozo and re.search(r"\b(?:Ley|LO|RD|Real Decreto|Decreto|Orden|CE|Constituci)", trozo):
            continue
        else:
            pre = ""
        # Las disposiciones (DA 13.ª) no son artículos, y "47 bis.2" es el art. 47 bis, no el 2.
        nums = re.split(r"\s(?:de la|del|de)\s|\bTREBEP\b|\b(?:DA|DT|DF)\b", m.group(1))[0]
        nums = re.sub(r"(\d+)\s+bis\b", r"\1", nums)
        nums = re.sub(r"(\.[a-z])\s+bis\b", r"\1bis", nums)  # "48.a bis" es el duelo, no la letra a
        for n in re.finditer(r"(\d+)((?:\.\w+)*)\)?(?:\s*(?:a|-)\s*(\d+))?", nums):
            a = int(n.group(1))
            if n.group(3) and not n.group(2):
                b = int(n.group(3))
                if b - a <= 20:
                    res.update((pre + str(x), "") for x in range(a, b + 1))
                continue
            res.add((pre + str(a), n.group(2).lstrip(".")))
    return res


def _toca(cita, spec):
    art, ap = cita
    s_art, s_ap = spec
    if art != s_art:
        return False
    return not s_ap or ap == s_ap or ap.startswith(s_ap + ".")


def marca(p):
    """Devuelve {'nivel': ..., 'nota': ...} o None."""
    if not MARCAS:
        return None
    cs = citas(p.get("precepto") or "")
    mejor = None
    for nivel, arts, nota in MARCAS:
        if any(_toca(c, s) for c in cs for s in _specs(arts)):
            if not mejor or NIVELES[nivel] > NIVELES[mejor[0]]:
                mejor = (nivel, nota)
    return {"nivel": mejor[0], "nota": mejor[1]} if mejor else None
