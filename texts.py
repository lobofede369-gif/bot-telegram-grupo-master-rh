"""Textos del bot: capacitación, páginas por empresa y base de conocimiento.

REGLA DURA: aquí solo van las cifras del RECLUTADOR (guía oficial + lo que
Santiago confirmó para el reclutador). Nunca las cifras de lo que recibe
Santiago de Grupo Master RH: no aparecen en este archivo ni en ningún texto
que vea un reclutador.

REGLA DURA 2: rutas y puntos de reclutamiento NO se listan en este
archivo. Las rutas de las 4 empresas las contesta el bot con los datos
verificados de routes.py; los puntos de CEDIS se sugieren solo en la
ficha. El punto de reunión para las entrevistas de PCN, NIDEC y PIASA
(AutoZone del centro de Apodaca) sí se menciona en la capacitación y
en la ficha, porque es el punto fijo de entrevista, no un punto de
reclutamiento.
"""
from config import BOT_DISPLAY_NAME

# ---------------------------------------------------------------------------
# Capacitación: protocolo de reclutamiento Human Element, 12 pasos en orden.
# El bot ENSEÑA los pasos 1-3, nunca los hace (no publica ni se une a grupos).
# ---------------------------------------------------------------------------
TRAINING_STEPS: list[dict] = [
    {
        "title": "1 de 12 · Haz tus publicaciones",
        "text": (
            "Usa como gancho las ventajas de la vacante: ingreso inmediato, "
            "prestaciones superiores, transporte gratis y sin examen médico. "
            "Cada empresa tiene sus ventajas: usa las de la vacante que estés "
            "publicando.\n\n"
            "⚠️ Esto lo haces TÚ en Facebook y WhatsApp. Yo no publico ni me "
            "uno a grupos: te enseño cómo, tú lo haces.\n\n"
            "Tu pago llega al final del proceso (paso 12): cobras por cada "
            "candidato válido que se quede a trabajar."
        ),
    },
    {
        "title": "2 de 12 · Únete a 10 grupos",
        "text": (
            "Entra a grupos de bolsas de trabajo y de ventas en WhatsApp y "
            "Facebook, siempre en las zonas que te asignen.\n\n"
            "Esto también lo haces tú: yo no me uno a grupos por ti."
        ),
    },
    {
        "title": "3 de 12 · Publica de forma inteligente",
        "text": (
            "Haz publicaciones y comenta en posts de personas que buscan "
            "trabajo. Aprovecha los horarios con mayor flujo en redes "
            "sociales.\n\n"
            "Yo no publico ni comento por ti: las publicaciones y los "
            "comentarios los haces tú."
        ),
    },
    {
        "title": "4 de 12 · Brinda toda la información",
        "text": (
            "Cuando te escriba un interesado, explícale claramente la vacante: "
            "prestaciones, horarios, transporte y beneficios. Déjalo sin "
            "dudas.\n\n"
            "Preséntate siempre así:\n"
            "«Hola, [nombre]. Soy [tu nombre], reclutador/a de Grupo Master RH.»\n\n"
            "Las condiciones de cada empresa (prestaciones, horarios y nómina) "
            "las tienes en /vacantes. No prometas sueldos ni beneficios que no "
            "estén publicados."
        ),
    },
    {
        "title": "5 de 12 · Valida si es candidato",
        "text": (
            "Antes de citarlo, verifica:\n"
            "• Documentación completa y actualizada.\n"
            "• INE física.\n"
            "• Que la ruta y el punto de reclutamiento le queden accesibles: "
            "pregúntale dónde vive y si puede llegar al punto. Las rutas "
            "de las 4 empresas te las contesto aquí mismo cuando me "
            "preguntes por una colonia o municipio; los puntos de CEDIS "
            "te los sugiero en la ficha. No inventes un punto ni una "
            "hora.\n\n"
            "Para CEDIS, en la ficha yo te sugiero el punto más cercano según "
            "su colonia, con su hora de cita. Si no reconozco la colonia, el "
            "punto se confirma con Santiago.\n\n"
            "Cada empresa pide sus documentos: los tienes en su página en "
            "/vacantes.\n\n"
            "NIDEC: el requisito de experiencia está SIN CONFIRMAR en la guía. "
            "No afirmes que se necesita o que no se necesita: se confirma con "
            "el coordinador. Además, NIDEC pide exámenes médicos con cita en "
            "ayunas."
        ),
    },
    {
        "title": "6 de 12 · Captura sus datos",
        "text": (
            "Llena su ficha con nombre, escolaridad, edad, domicilio, punto "
            "de reclutamiento y los demás datos que se pidan.\n\n"
            "Aquí mismo: con /ficha te pido los 10 datos uno por uno y se la "
            "mando a Santiago.\n\n"
            "No compartas INE, CURP, NSS, RFC ni comprobantes en grupos o "
            "chats no autorizados, ni los guardes en tu teléfono sin "
            "autorización."
        ),
    },
    {
        "title": "7 de 12 · Manda la ficha y espera confirmación",
        "text": (
            "Comparte la ficha y espera indicaciones o confirmación antes de "
            "citar al candidato.\n\n"
            "En nuestro equipo la ficha se la mandas a Santiago por este bot "
            "(/ficha).\n\n"
            "PCN, NIDEC y PIASA: las entrevistas son de lunes a jueves, 9:00 "
            "y 10:00 a. m. El punto de reunión es el AutoZone del centro de "
            "Apodaca: el candidato NO va directo a la planta, un "
            "representante de Grupo Master RH lo recoge ahí y lo regresa. "
            "Debe avisar por mensaje al llegar y mencionar Grupo Master RH.\n\n"
            "CEDIS: en la ficha te sugiero el punto de reclutamiento más "
            "cercano según la colonia del candidato, con su hora de cita "
            "(10 minutos antes de la salida). Si no reconozco la colonia, "
            "el punto se confirma con Santiago. Confirma siempre el día "
            "exacto con coordinación."
        ),
    },
    {
        "title": "8 de 12 · Confirma su asistencia",
        "text": (
            "20 minutos antes de que pase el camión (o de la cita, según la "
            "empresa), confirma su asistencia. Una vez confirmado, pasan por "
            "él y lo llevan a la empresa.\n\n"
            "Ejemplo: «Hola, [nombre]. En 20 minutos pasa el camión por ti, "
            "¿confirmas tu asistencia?»"
        ),
    },
    {
        "title": "9 de 12 · Recuérdale por quién va",
        "text": (
            "CEDIS: recuérdale siempre que va por parte de Human Element, y "
            "que eso mismo debe mencionar al llegar a CEDIS Salinas.\n\n"
            "PCN, NIDEC y PIASA: que mencione que viene por parte de Grupo "
            "Master RH."
        ),
    },
    {
        "title": "10 de 12 · Seguimiento tras la inducción",
        "text": (
            "Al terminar su inducción, escríbele para preguntarle cómo le fue "
            "y qué le pareció la vacante."
        ),
    },
    {
        "title": "11 de 12 · Seguimiento el segundo día",
        "text": (
            "Confirma que asistió de nuevo el segundo día y pídele evidencia "
            "de que ya está trabajando, como una foto o un mensaje.\n\n"
            "El segundo día es lo que valida tu comisión: sin segundo día, "
            "no cuenta."
        ),
    },
    {
        "title": "12 de 12 · Espera tu pago",
        "text": (
            "Con el proceso completo, ya solo queda esperar tu pago.\n\n"
            "• CEDIS: el pago llega el domingo. $500 fijo por candidato que "
            "se quede sus 2 días.\n"
            "• PCN: te pagan los viernes por transferencia. Por candidato "
            "válido: 1-3: $540 c/u · 4: $600 c/u · 5-6: $720 c/u · 7: $840 "
            "c/u (la tarifa del nivel aplica a TODOS los de esa empresa y "
            "semana).\n"
            "• NIDEC: te pagan los viernes por transferencia. $900 por "
            "candidato válido. El incremento por volumen en NIDEC no está "
            "confirmado: pregúntale a Santiago. El criterio exacto de pago "
            "lo confirma el coordinador: no prometas fecha de pago.\n"
            "• PIASA: $500 fijo por candidato válido. El día de pago se "
            "confirma con el coordinador.\n\n"
            "Bonos mensuales (PCN y NIDEC se pueden combinar): $1,200 por "
            "cada 10 válidos (10: $1,200 · 15: $1,800 · 20: $2,400 · 30: "
            "$3,600), pago el primer viernes del mes siguiente. Bono de nuevo "
            "reclutador: $180 si llegas a 7 válidos en tu primer mes.\n\n"
            "La semana abre el sábado y cierra el viernes. Solo cuentan los "
            "candidatos válidos: que se presenten a su 2.º día de trabajo. No "
            "hay sueldo fijo mensual: ganas por candidato válido.\n\n"
            "¡Listo! Ya terminaste la capacitación. Si te queda alguna duda, "
            "pregúntame aquí mismo."
        ),
    },
]

# ---------------------------------------------------------------------------
# Páginas por empresa: prestaciones, horarios y cómo se paga la nómina.
# Nada más: sin rutas ni puntos de reclutamiento.
# ---------------------------------------------------------------------------
COMPANY_PAGES: dict[str, dict] = {
    "PCN": {
        "title": "PCN — Parque FINSA, Apodaca",
        "text": (
            "AYUDANTE GENERAL\n"
            "• Hombres, con o sin experiencia. Primaria terminada, 18 años en "
            "adelante.\n"
            "• Lunes a domingo, turnos rotativos y descanso rotativo.\n"
            "• Día 7:00 a. m. – 3:00 p. m. · Tarde 3:00 – 10:30 p. m. · "
            "Noche 10:30 p. m. – 7:00 a. m.\n"
            "• $2,697.45 a la semana ($385.35 al día).\n"
            "• Operación en máquinas de impresión industrial. No es trabajo "
            "pesado.\n\n"
            "MONTACARGUISTA HS\n"
            "• Hombres y mujeres. Primaria terminada, 19 años en adelante.\n"
            "• Experiencia como montacarguista HS + licencia o diploma.\n"
            "• Día 6:00 a. m. – 2:30 p. m. · Tarde 2:30 – 10:30 p. m. · "
            "Noche 10:30 p. m. – 6:00 a. m.\n"
            "• $2,763.00 a la semana ($394.80 al día).\n\n"
            "PRESTACIONES\n"
            "• Aguinaldo 30 días, vales de despensa $1,000 al mes, puntualidad "
            "y asistencia $400 al mes, fondo de ahorro 5%.\n"
            "• Prima vacacional superior a la ley, prima dominical y nocturna, "
            "transporte gratuito, uniformes y equipo de seguridad gratis.\n"
            "• IMSS e INFONAVIT, vacaciones 12 días el primer año, ayuda "
            "escolar, utilidades en mayo, ayuda por nacimiento, matrimonio y "
            "defunción, prima de antigüedad.\n\n"
            "NÓMINA\n"
            "• La nómina del trabajador se confirma con el coordinador.\n\n"
            "Ojo: electromecánico y auxiliar de limpieza externa se mencionan "
            "en la propuesta, pero no hay ficha detallada. Confirma con el "
            "coordinador antes de reclutar para esos puestos."
        ),
    },
    "NIDEC": {
        "title": "NIDEC — Parque Monterrey, Apodaca",
        "text": (
            "AYUDANTE GENERAL · Operación de máquinas de prensas\n"
            "• Jornadas de 12 horas, esquema 4x3, descansos rotativos.\n"
            "• Día 7:00 a. m. – 7:00 p. m. · Noche 7:00 p. m. – 7:00 a. m.\n"
            "• $2,673 a la semana antes de impuestos ($375 al día + $48 a la "
            "semana de apoyo de transporte).\n"
            "• Al aprender el manejo de la máquina (aprox. 1 a 1.5 meses, con "
            "prueba de evaluación): $393 al día ($2,751 a la semana).\n\n"
            "REQUISITOS\n"
            "• Secundaria terminada, 18 años en adelante, disponibilidad para "
            "turnos rotativos.\n"
            "• Exámenes médicos y cita en ayunas.\n\n"
            "⚠️ EXPERIENCIA — DATO SIN CONFIRMAR\n"
            "La guía dice cosas distintas en diferentes partes: en un lado que "
            "la experiencia no es necesaria y en otro que se pide experiencia "
            "previa en fábrica o metalmecánica. No lo des por hecho: confirma "
            "con el coordinador el criterio vigente antes de presentar "
            "candidatos.\n\n"
            "PRESTACIONES\n"
            "• IMSS e INFONAVIT, sistema de categorías, aguinaldo 19 días, "
            "vales de despensa $450 al mes, fondo de ahorro 7% (se duplica en "
            "enero y julio), prima vacacional 30%, utilidades en mayo, premio "
            "de puntualidad y asistencia $245, vacaciones 12 días el primer "
            "año, transporte gratuito.\n\n"
            "NÓMINA\n"
            "• Nómina HSBC, semana desfasada.\n\n"
            "• Bono de contratación de $7,000: es para el TRABAJADOR, no para "
            "ti. Se paga en 6 exhibiciones ($500, $500, $1,000, $1,000, "
            "$2,000, $2,000).\n\n"
            "VALIDACIÓN Y PAGO: la regla general es que el candidato se "
            "presente a su 2.º día de trabajo. En NIDEC también se menciona "
            "pago el día de la entrevista si resulta apto. El coordinador debe "
            "confirmar por escrito el criterio antes de comunicar una fecha de "
            "pago. No prometas fecha de pago."
        ),
    },
    "CEDIS": {
        "title": "CEDIS Salinas — Human Element",
        "text": (
            "PICKER EN ENTRENAMIENTO\n"
            "• $472.95 al día ($3,310 a la semana).\n\n"
            "PICKER EN BANDA\n"
            "• $439.85 al día.\n\n"
            "MANIOBRAS DE ARMADO\n"
            "• $472.95 al día.\n\n"
            "• Contratación inmediata, sin examen médico, sin semana de fondo. "
            "No necesitas ir en ayuno.\n\n"
            "HORARIOS\n"
            "• Turnos de 8 horas, rotativos: 6:00 a. m. – 2:30 p. m. · 2:30 – "
            "10:30 p. m. · 10:30 p. m. – 6:00 a. m. Rotan cada 2 semanas.\n"
            "• Semana de lunes a sábado (descanso domingo) o de lunes a "
            "domingo (descanso entre semana): confirma con el candidato cuál "
            "le interesa.\n\n"
            "NÓMINA\n"
            "• Pago semanal por tarjeta Santander.\n\n"
            "PRESTACIONES\n"
            "• Prestaciones de ley desde el inicio.\n"
            "• Con planta: aguinaldo 30 días, prima vacacional, prima "
            "dominical 30%, utilidades, caja de ahorro, seguro de vida, ayudas "
            "económicas por matrimonio, defunción y nacimiento, servicio "
            "médico interno 24 hrs, bonos de despensa 4%.\n\n"
            "DOCUMENTOS (en copias)\n"
            "• Acta de nacimiento, NSS, Constancia de Situación Fiscal (SAT "
            "2026), CURP, INE vigente (original y copias), comprobante de "
            "estudios (último estudio), comprobante de domicilio, carta de "
            "retención Infonavit (si tiene descuento), cuenta bancaria "
            "(impresa), RFC actualizado (menos de 3 meses).\n"
            "• Lleva todo impreso + INE vigente a la entrevista. Ingreso "
            "inmediato.\n"
            "• No hay escolaridad mínima: basta el comprobante del último "
            "estudio."
        ),
    },
    "PIASA": {
        "title": "PIASA Kronos — Parque Kronos, Apodaca",
        "text": (
            "AYUDANTE GENERAL\n"
            "• Hombres y mujeres, 20 a 50 años, sin experiencia (ahí se "
            "capacita).\n"
            "• $366 al día, $3,006 a la semana con bonos.\n"
            "• Labores: carga de costales de polvo de 25 kg, limpieza de área "
            "y armado de tarimas.\n\n"
            "HORARIOS\n"
            "• Turnos de 8 horas, lunes a sábado, rotativos por semana: día "
            "6:00 a. m. – 2:00 p. m. · tarde 2:00 – 10:00 p. m. · noche 10:00 "
            "p. m. – 6:00 a. m.\n\n"
            "BONOS\n"
            "• $300 semanal, $144 de transporte, $3,000 de bienvenida "
            "diferido en 4 meses, vales de despensa 8% mensual.\n\n"
            "PRESTACIONES\n"
            "• Fondo y caja de ahorro, seguro de gastos médicos mayores, "
            "dental y visión para ti y tu familia, días festivos adicionales, "
            "descanso en tu cumpleaños, comedor subsidiado, bono de "
            "puntualidad y asistencia (semanal, bimestral y semestral), bonos "
            "de permanencia, reparto de utilidades, 20 días superiores a la "
            "ley y 20 días de paternidad.\n\n"
            "NÓMINA\n"
            "• Nómina Banamex, semana desfasada.\n\n"
            "EXÁMENES E INDUCCIÓN\n"
            "• Exámenes médicos: antidoping, presión, alcoholímetro y vista.\n"
            "• Inducción de un día (lunes, martes y miércoles). Uniformes y "
            "EPP por la empresa.\n\n"
            "ENTREVISTA\n"
            "• Punto de reunión: AutoZone del centro de Apodaca, lunes a "
            "jueves 9:00 y 10:00 a. m. (igual que NIDEC). El candidato no "
            "va directo a la planta.\n"
            "• Los documentos para la entrevista se confirman con el "
            "coordinador."
        ),
    },
}

# ---------------------------------------------------------------------------
# Base de conocimiento para las respuestas libres (mismo contenido, resumido).
# Se inyecta en el prompt del modelo. Sin cifras de Santiago.
# Las rutas las responde el bot con routes.py; aquí solo va la regla de
# derivar a Santiago cuando no hay dato confirmado.
# ---------------------------------------------------------------------------
GUIDE_KNOWLEDGE = """
Grupo Master RH — vacantes: PCN, NIDEC, CEDIS Salinas (Human Element) y
PIASA Kronos.

COMISIONES DEL RECLUTADOR (solo candidatos válidos: que se presenten a su
2.º día de trabajo):
- PCN: 1-3 candidatos $540 c/u; 4: $600 c/u; 5-6: $720 c/u; 7: $840 c/u.
  La tarifa del nivel aplica a TODOS los de esa empresa y semana. Semana
  sábado a viernes, pago los viernes por transferencia.
- NIDEC: $900 por candidato válido. El incremento por volumen en NIDEC no
  está confirmado. El criterio exacto de pago lo confirma el coordinador:
  no prometas fecha de pago.
- CEDIS: $500 fijo por candidato que se quede sus 2 días. Pago el domingo.
- PIASA: $500 fijo por candidato válido. El día de pago se confirma con el
  coordinador.
- Bono mensual: $1,200 por cada 10 válidos (10: $1,200, 15: $1,800, 20:
  $2,400, 30: $3,600); PCN y NIDEC se pueden combinar; pago el primer
  viernes del mes siguiente. Bono de nuevo reclutador: $180 si llega a 7
  válidos en su primer mes. No hay sueldo fijo mensual.

PCN (Parque FINSA, Apodaca, a un lado del Parque STIVA):
- Ayudante General: hombres, con o sin experiencia, primaria terminada, 18+.
  Lun-dom, turnos rotativos, descanso rotativo. Día 7:00-15:00, tarde
  15:00-22:30, noche 22:30-7:00. $2,697.45/semana ($385.35/día). Máquinas de
  impresión industrial, no es trabajo pesado.
- Montacarguista HS: hombres y mujeres, primaria, 19+, experiencia +
  licencia o diploma. Día 6:00-14:30, tarde 14:30-22:30, noche 22:30-6:00.
  $2,763/semana ($394.80/día).
- Prestaciones: aguinaldo 30 días, vales de despensa $1,000/mes,
  puntualidad y asistencia $400/mes, fondo de ahorro 5%, prima vacacional
  superior a la ley, prima dominical y nocturna, transporte gratuito,
  uniformes y EPP gratis, IMSS e INFONAVIT, vacaciones 12 días el primer
  año, ayuda escolar, utilidades en mayo, ayuda por nacimiento/matrimonio/
  defunción, prima de antigüedad.
- Nómina del trabajador: se confirma con el coordinador.
- Electromecánico y auxiliar de limpieza externa: sin ficha detallada,
  confirmar con el coordinador antes de reclutar.

NIDEC (Parque Monterrey, Apodaca; Calle E Sexta, Av. Parque Industrial
Monterrey 506 Pte.):
- Ayudante General, operación de máquinas de prensas. 12 horas, esquema 4x3,
  descansos rotativos. Día 7:00-19:00, noche 19:00-7:00.
- $2,673/semana antes de impuestos ($375/día + $48/semana apoyo de
  transporte). Al aprender la máquina (1 a 1.5 meses, con prueba de
  evaluación): $393/día ($2,751/semana).
- Requisitos: secundaria terminada, 18+, disponibilidad para turnos
  rotativos, exámenes médicos, cita en ayunas.
- EXPERIENCIA: DATO SIN CONFIRMAR. La guía dice en un lado que no es
  necesaria y en otro que se pide experiencia previa en fábrica/
  metalmecánica. Nunca afirmes una cosa ni la otra: di que se confirma
  con el coordinador.
- Prestaciones: IMSS e INFONAVIT, nómina HSBC, semana desfasada,
  categorías, aguinaldo 19 días, vales $450/mes, fondo de ahorro 7% (se
  duplica en enero y julio), prima vacacional 30%, utilidades en mayo,
  premio puntualidad y asistencia $245, vacaciones 12 días primer año,
  transporte gratuito.
- Bono de contratación de $7,000: es para el TRABAJADOR, no para el
  reclutador (6 pagos: $500, $500, $1,000, $1,000, $2,000, $2,000).
- Validación: regla general, presentarse al 2.º día. En NIDEC también se
  menciona pago el día de la entrevista si resulta apto; el coordinador
  debe confirmar por escrito el criterio antes de comunicar una fecha de
  pago.

CEDIS Salinas (Human Element):
- Picker en entrenamiento $472.95/día ($3,310/semana), Picker en banda
  $439.85/día, Maniobras de armado $472.95/día. Contratación inmediata, sin
  examen médico, sin semana de fondo, no ayuno.
- Turnos 8 h rotativos 6:00-14:30 / 14:30-22:30 / 22:30-6:00, rotan cada 2
  semanas; semana lunes a sábado o lunes a domingo.
- Pago semanal por tarjeta Santander.
- Prestaciones de ley desde el inicio; con planta: aguinaldo 30 días, prima
  vacacional, prima dominical 30%, utilidades, caja de ahorro, seguro de
  vida, ayudas por matrimonio/defunción/nacimiento, servicio médico interno
  24 h, bonos de despensa 4%.
- Documentos (copias): acta de nacimiento, NSS, Constancia de Situación
  Fiscal SAT 2026, CURP, INE vigente original y copias, comprobante de
  estudios, comprobante de domicilio, carta de retención Infonavit si
  aplica, cuenta bancaria impresa, RFC actualizado (menos de 3 meses). No
  hay escolaridad mínima.

PIASA Kronos (Parque Kronos, Apodaca):
- Ayudante General, hombres y mujeres, 20-50 años, sin experiencia.
  $366/día, $3,006/semana con bonos.
- Turnos 8 h lun-sáb rotativos por semana: día 6:00-14:00, tarde
  14:00-22:00, noche 22:00-6:00.
- Bonos: $300 semanal, $144 transporte, $3,000 bienvenida diferido en 4
  meses, vales de despensa 8% mensual.
- Prestaciones: fondo y caja de ahorro, seguro de gastos médicos mayores,
  dental y visión para ti y tu familia, días festivos adicionales, descanso
  en tu cumpleaños, comedor subsidiado, bono de puntualidad y asistencia
  (semanal, bimestral y semestral), bonos de permanencia, utilidades, 20
  días superiores a la ley, 20 días de paternidad.
- Nómina Banamex, semana desfasada.
- Exámenes: antidoping, presión, alcoholímetro y vista. Inducción de un día
  (lun, mar, mié). Labores: carga de costales de 25 kg, limpieza de área,
  armado de tarimas.
- Punto y horario de entrevista: AutoZone del centro de Apodaca,
  lunes a jueves 9:00 y 10:00 a. m. (igual que NIDEC). El candidato
  no va directo a la planta. Los documentos de la entrevista se
  confirman con el coordinador. No los afirmes.

PROTOCOLO DE RECLUTAMIENTO (12 pasos, Human Element — CEDIS): 1 haz tus
publicaciones, 2 únete a 10 grupos, 3 publica de forma inteligente, 4 brinda
toda la información, 5 valida si es candidato (documentación completa y
actualizada, INE física, ruta y punto accesibles), 6 captura sus datos
(ficha), 7 manda la ficha y espera confirmación, 8 confirma su asistencia 20
minutos antes, 9 recuérdale que va por Human Element (CEDIS) o Grupo Master
RH (demás empresas), 10 seguimiento tras la inducción, 11 seguimiento el
segundo día con evidencia, 12 espera tu pago. El bot ENSEÑA los pasos 1-3,
nunca los hace: no publica ni se une a grupos.

ENTREVISTAS (PCN, NIDEC y PIASA):
- Punto de reunión: AutoZone del centro de Apodaca. El candidato NO va
  directo a la planta; un representante de Grupo Master RH lo recoge y lo
  regresa. Debe avisar por mensaje al llegar y mencionar Grupo Master RH.
- Horarios: lunes a jueves, 9:00 y 10:00 a. m. Confirmar siempre el día
  exacto con coordinación.

RUTAS DE TRANSPORTE: las rutas de las 4 empresas las contesto yo mismo
con los datos verificados del croquis. Si un reclutador pregunta por
una ruta, dile que me pregunte por la colonia o el municipio y la
empresa, y yo le digo si hay ruta, la parada y la hora. Si no tengo el
dato confirmado, digo que se confirma con Santiago. Nunca inventes un
punto, una ruta ni una hora.

DOCUMENTOS (PCN/NIDEC, en copias): INE o pasaporte vigente, acta de
nacimiento, CURP, NSS, Constancia de Situación Fiscal (RFC), comprobante de
domicilio (no mayor a 2-3 meses), comprobante de estudios, solicitud de
empleo. Montacarguista HS: licencia o diploma. Que lleve comida.

PREGUNTAS FRECUENTES:
- ¿Cuándo se paga? PCN y NIDEC: los viernes por transferencia, semana
  sábado a viernes. CEDIS: el domingo. PIASA: se confirma con el
  coordinador.
- ¿Cuándo cuenta un candidato? Registrado, asiste a entrevista y cumple el
  criterio de validación (regla general: 2.º día de trabajo).
- ¿Puedo reclutar para varias empresas? Sí, conforme a las vacantes
  abiertas.
- ¿Si cambia el horario o se cierra una vacante? Detén las citas y confirma
  con el coordinador.
"""


def main_menu_text(nombre: str) -> str:
    return (
        f"Hola {nombre}, soy {BOT_DISPLAY_NAME} 👋\n"
        "Estoy aquí para ayudarte a reclutar para Grupo Master RH.\n\n"
        "¿Qué necesitas?"
    )


NOT_REGISTERED_TEXT = (
    "Hola, este bot es solo para el equipo de reclutadores de Grupo Master RH.\n\n"
    "Si eres reclutador del equipo, pídele a Santiago que te registre y vuelve "
    "a escribirme. Para que te registre, pásale tu ID de Telegram con el "
    "comando /miid."
)
