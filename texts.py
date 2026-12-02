"""Textos del bot: capacitación y base de conocimiento.

REGLA DURA: aquí solo van las cifras del RECLUTADOR (guía oficial + lo que
Santiago confirmó para el reclutador). Nunca las cifras de lo que recibe
Santiago de Grupo Master RH: no aparecen en este archivo ni en ningún texto
que vea un reclutador.
"""
from config import BOT_DISPLAY_NAME

# ---------------------------------------------------------------------------
# Capacitación: 5 módulos, en orden. (a) pago primero, como en el bot anterior.
# ---------------------------------------------------------------------------
TRAINING_STEPS: list[dict] = [
    {
        "title": "1 de 5 · Tu pago y comisiones",
        "text": (
            "Primero lo importante: cuánto ganas tú.\n\n"
            "• La semana abre el sábado y cierra el viernes. Te pagan los viernes "
            "por transferencia.\n"
            "• Solo cuentan los candidatos válidos: que se presenten a su 2.º día "
            "de trabajo. En NIDEC el criterio exacto de pago lo confirma el "
            "coordinador, no lo prometas antes.\n\n"
            "PCN (por candidato, la tarifa del nivel aplica a TODOS los de esa "
            "empresa y semana):\n"
            "• 1 a 3 candidatos: $540 c/u\n"
            "• 4 candidatos: $600 c/u\n"
            "• 5 a 6 candidatos: $720 c/u\n"
            "• 7 candidatos: $840 c/u\n\n"
            "NIDEC:\n"
            "• $900 por candidato válido.\n"
            "• El incremento por volumen en NIDEC no está confirmado, pregúntale "
            "a Santiago.\n\n"
            "Bonos mensuales (PCN y NIDEC se pueden combinar):\n"
            "• 10 válidos: $1,200 · 15: $1,800 · 20: $2,400 · 30: $3,600\n"
            "• Se pagan el primer viernes del mes siguiente.\n"
            "• Bono de nuevo reclutador: $180 si llegas a 7 válidos en tu primer mes.\n\n"
            "No hay sueldo fijo mensual: ganas por candidato válido."
        ),
    },
    {
        "title": "2 de 5 · PCN — Parque FINSA, Apodaca",
        "text": (
            "PCN está en el Parque FINSA, Apodaca (a un lado del Parque STIVA).\n\n"
            "AYUDANTE GENERAL\n"
            "• Hombres, con o sin experiencia. Primaria terminada, 18 años en adelante.\n"
            "• Lunes a domingo, turnos rotativos y descanso rotativo.\n"
            "• Día 7:00 a. m. – 3:00 p. m. · Tarde 3:00 – 10:30 p. m. · "
            "Noche 10:30 p. m. – 7:00 a. m.\n"
            "• $2,697.45 a la semana ($385.35 al día).\n"
            "• Operación en máquinas de impresión industrial. No es trabajo pesado.\n\n"
            "MONTACARGUISTA HS\n"
            "• Hombres y mujeres. Primaria terminada, 19 años en adelante.\n"
            "• Experiencia como montacarguista HS + licencia o diploma.\n"
            "• Día 6:00 a. m. – 2:30 p. m. · Tarde 2:30 – 10:30 p. m. · "
            "Noche 10:30 p. m. – 6:00 a. m.\n"
            "• $2,763.00 a la semana ($394.80 al día).\n\n"
            "PRESTACIONES\n"
            "• Aguinaldo 30 días, vales de despensa $1,000 al mes, puntualidad y "
            "asistencia $400 al mes, fondo de ahorro 5%.\n"
            "• Prima vacacional superior a la ley, prima dominical y nocturna, "
            "transporte gratuito, uniformes y equipo de seguridad gratis.\n"
            "• IMSS e INFONAVIT, vacaciones 12 días el primer año, ayuda escolar, "
            "utilidades en mayo, ayuda por nacimiento, matrimonio y defunción.\n\n"
            "TRANSPORTE gratuito desde: Apodaca, San Nicolás, Guadalupe, "
            "Escobedo, Juárez y Pesquería (según rutas publicadas; confirma la "
            "ruta del candidato con coordinación).\n\n"
            "Ojo: electromecánico y auxiliar de limpieza externa se mencionan en "
            "la propuesta, pero no hay ficha detallada. Confirma con el "
            "coordinador antes de reclutar para esos puestos."
        ),
    },
    {
        "title": "3 de 5 · NIDEC — Parque Monterrey, Apodaca",
        "text": (
            "NIDEC está en Parque Monterrey, Apodaca: Calle E Sexta, Av. Parque "
            "Industrial Monterrey 506 Pte.\n\n"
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
            "La guía dice cosas distintas en diferentes partes: en un lado que la "
            "experiencia no es necesaria y en otro que se pide experiencia previa "
            "en fábrica o metalmecánica. No lo des por hecho: confirma con el "
            "coordinador el criterio vigente antes de presentar candidatos.\n\n"
            "PRESTACIONES\n"
            "• IMSS e INFONAVIT, nómina HSBC, sistema de categorías, semana "
            "desfasada, transporte gratuito en 2 rutas (Tréboles y Santa Elena).\n"
            "• Aguinaldo 19 días, vales de despensa $450 al mes, fondo de ahorro "
            "7% (se duplica en enero y julio), prima vacacional 30%, utilidades "
            "en mayo, premio de puntualidad y asistencia $245, vacaciones 12 días "
            "el primer año.\n\n"
            "• Bono de contratación de $7,000: es para el TRABAJADOR, no para ti. "
            "Se paga en 6 exhibiciones ($500, $500, $1,000, $1,000, $2,000, $2,000).\n\n"
            "RUTAS NIDEC: Tréboles, Paseo Las Flores, Cantoral, San Isidro, "
            "Pueblo Nuevo, Lomas de San Martín, Santa Elena, Agua Fría, Artemio "
            "Treviño, Rincón de las Fuentes, Triana, Residencial Apodaca.\n\n"
            "VALIDACIÓN Y PAGO: la regla general es que el candidato se presente "
            "a su 2.º día de trabajo. En NIDEC también se menciona pago el día "
            "de la entrevista si resulta apto. El coordinador debe confirmar por "
            "escrito el criterio antes de comunicar una fecha de pago. No "
            "prometas fecha de pago."
        ),
    },
    {
        "title": "4 de 5 · Cómo presentarte",
        "text": (
            "Tu función es identificar personas interesadas, verificar que cumplan "
            "el perfil, explicarles las condiciones, coordinar su entrevista y "
            "darles seguimiento. La decisión final de contratación es de la empresa.\n\n"
            "Preséntate siempre así:\n"
            "«Hola, [nombre]. Soy [tu nombre], reclutador/a de Grupo Master RH.»\n\n"
            "REGLAS DE ORO\n"
            "• No prometas una contratación.\n"
            "• No prometas sueldo distinto ni beneficios no publicados.\n"
            "• No cites directamente en las plantas: usa el punto de reunión oficial.\n"
            "• Asegúrate de que el candidato mencione Grupo Master RH al llegar.\n"
            "• Si una vacante, horario o requisito cambia, detén las citas y "
            "confirma la actualización con el coordinador.\n\n"
            "MENSAJE INICIAL · PCN\n"
            "«Hola, [nombre]. Soy [tu nombre], reclutador/a de Grupo Master RH. "
            "Tenemos una vacante de ayudante general / montacarguista HS en PCN, "
            "Parque FINSA, Apodaca. Sueldo semanal inicial: [monto]. Horarios: "
            "[turno]. Prestaciones y transporte según rutas disponibles. La "
            "entrevista es de lunes a jueves, de 9:00 a 10:00 a. m. (confirma el "
            "día exacto con coordinación). El punto de reunión es el AutoZone del "
            "centro de Apodaca. ¿Te interesa participar?»\n\n"
            "MENSAJE INICIAL · NIDEC\n"
            "«Hola, [nombre]. Soy [tu nombre], reclutador/a de Grupo Master RH. "
            "Tenemos una vacante de ayudante general para operación de máquinas "
            "de prensas en NIDEC, Parque Monterrey, Apodaca. Sueldo semanal "
            "inicial: $2,673 antes de impuestos, incluyendo apoyo de transporte. "
            "Turnos de 12 horas, esquema 4x3 rotativo. Entrevistas de lunes a "
            "jueves, de 9:00 a 10:00 a. m. Punto de reunión: AutoZone del centro "
            "de Apodaca. ¿Te interesa participar?»\n\n"
            "CONFIRMACIÓN DE CITA\n"
            "«Hola, [nombre]. Tu entrevista para [empresa] está programada para "
            "el [fecha], a las [hora confirmada]. Debes presentarte en el "
            "AutoZone del centro de Apodaca, no directamente en la planta. Cuando "
            "llegues, envíame un mensaje. Un representante de Grupo Master RH te "
            "recogerá y te llevará a la entrevista. Al llegar, menciona que "
            "vienes citado/a por Grupo Master RH. Por favor confirma que "
            "recibiste esta información.»"
        ),
    },
    {
        "title": "5 de 5 · Prospectar y dar seguimiento",
        "text": (
            "EL PROCESO, EN ORDEN\n"
            "1. CAPTA: identifica personas interesadas en PCN o NIDEC. Explica "
            "que son vacantes industriales y pregunta si realmente buscan empleo.\n"
            "2. FILTRA: verifica edad, escolaridad, experiencia cuando aplique, "
            "disponibilidad para turnos y aceptación del sueldo.\n"
            "3. INFORMA: explica empresa, puesto, sueldo, horario, prestaciones, "
            "ubicación laboral y punto de encuentro para la entrevista.\n"
            "4. REGISTRA: envía al coordinador nombre completo, teléfono, empresa, "
            "puesto, fecha y hora de entrevista.\n"
            "5. CONFIRMA: comparte al candidato la cita y la ubicación del "
            "AutoZone del centro de Apodaca. Pide confirmación.\n"
            "6. DA SEGUIMIENTO: confirma asistencia, resultado de entrevista, "
            "ingreso y cumplimiento del criterio de validación.\n\n"
            "PUNTO DE ENCUENTRO\n"
            "• AutoZone del centro de Apodaca, para PCN y NIDEC.\n"
            "• El candidato NO debe ir directo a la planta. Un representante de "
            "Grupo Master RH lo recoge ahí y lo regresa al terminar.\n"
            "• Debe avisar por mensaje cuando llegue y mencionar Grupo Master RH.\n"
            "• Entrevistas: lunes a jueves, 9:00 y 10:00 a. m. Confirma siempre "
            "el día con coordinación.\n\n"
            "DOCUMENTOS (en copias)\n"
            "• INE o pasaporte vigente, acta de nacimiento, CURP, NSS.\n"
            "• Constancia de Situación Fiscal (RFC), comprobante de domicilio "
            "(no mayor a 2–3 meses), comprobante de estudios, solicitud de empleo.\n"
            "• Montacarguista HS: licencia o diploma.\n"
            "• Que lleve comida. No compartas INE, CURP, NSS, RFC ni comprobantes "
            "en grupos o chats no autorizados, ni los guardes en tu teléfono sin "
            "autorización.\n\n"
            "SEGUIMIENTO QUE TE PAGA\n"
            "• Recordatorio antes de la entrevista.\n"
            "• Revisión a las 3 p. m. del día 1: ¿cómo le fue?\n"
            "• Confirmación del día 2: si se queda, tu comisión cuenta.\n\n"
            "¡Listo! Ya terminaste la capacitación. Si te queda alguna duda, "
            "pregúntame aquí mismo."
        ),
    },
]

# ---------------------------------------------------------------------------
# Base de conocimiento para las respuestas libres (mismo contenido, resumido).
# Se inyecta en el prompt del modelo. Sin cifras de Santiago.
# ---------------------------------------------------------------------------
GUIDE_KNOWLEDGE = """
Guía de Incorporación Reclutadores Freelance Grupo Master RH (PCN + NIDEC),
vigente desde el 18 de noviembre de 2026.

COMISIONES DEL RECLUTADOR (semana sábado a viernes, pago los viernes por
transferencia; solo candidatos válidos, es decir, que se presenten a su 2.º
día de trabajo; la tarifa del nivel aplica a TODOS los de esa empresa y semana):
- PCN: 1-3 candidatos $540 c/u; 4: $600 c/u; 5-6: $720 c/u; 7: $840 c/u.
- NIDEC: $900 por candidato válido. El incremento por volumen en NIDEC no está
  confirmado: di que se confirma con el coordinador.
- Bono mensual: $1,200 por cada 10 válidos (10: $1,200, 15: $1,800, 20: $2,400,
  30: $3,600); PCN y NIDEC se pueden combinar; pago el primer viernes del mes
  siguiente. Bono de nuevo reclutador: $180 si llega a 7 válidos en su primer mes.
- No hay sueldo fijo mensual.

PCN (Parque FINSA, Apodaca, a un lado del Parque STIVA):
- Ayudante General: hombres, con o sin experiencia, primaria terminada, 18+.
  Lun-dom, turnos rotativos, descanso rotativo. Día 7:00-15:00, tarde 15:00-22:30,
  noche 22:30-7:00. $2,697.45/semana ($385.35/día). Máquinas de impresión
  industrial, no es trabajo pesado.
- Montacarguista HS: hombres y mujeres, primaria, 19+, experiencia + licencia o
  diploma. Día 6:00-14:30, tarde 14:30-22:30, noche 22:30-6:00. $2,763/semana
  ($394.80/día).
- Prestaciones: aguinaldo 30 días, vales de despensa $1,000/mes, puntualidad y
  asistencia $400/mes, fondo de ahorro 5%, prima vacacional superior a la ley,
  prima dominical y nocturna, transporte gratuito, uniformes y EPP gratis, IMSS
  e INFONAVIT, vacaciones 12 días el primer año, ayuda escolar, utilidades en
  mayo, ayuda por nacimiento/matrimonio/defunción, prima de antigüedad.
- Transporte gratuito desde Apodaca, San Nicolás, Guadalupe, Escobedo, Juárez
  y Pesquería (según rutas publicadas).
- Electromecánico y auxiliar de limpieza externa: sin ficha detallada, confirmar
  con el coordinador antes de reclutar.

NIDEC (Parque Monterrey, Apodaca; Calle E Sexta, Av. Parque Industrial
Monterrey 506 Pte.):
- Ayudante General, operación de máquinas de prensas. 12 horas, esquema 4x3,
  descansos rotativos. Día 7:00-19:00, noche 19:00-7:00.
- $2,673/semana antes de impuestos ($375/día + $48/semana apoyo de transporte).
  Al aprender la máquina (1 a 1.5 meses, con prueba de evaluación): $393/día
  ($2,751/semana).
- Requisitos: secundaria terminada, 18+, disponibilidad para turnos rotativos,
  exámenes médicos, cita en ayunas.
- EXPERIENCIA: DATO SIN CONFIRMAR. La guía dice en un lado que no es necesaria
  y en otro que se pide experiencia previa en fábrica/metalúrgica. Nunca afirmes
  una cosa ni la otra: di que se confirma con el coordinador.
- Prestaciones: IMSS e INFONAVIT, nómina HSBC, categorías, semana desfasada,
  transporte gratuito en 2 rutas (Tréboles y Santa Elena), aguinaldo 19 días,
  vales $450/mes, fondo de ahorro 7% (se duplica en enero y julio), prima
  vacacional 30%, utilidades en mayo, premio puntualidad y asistencia $245,
  vacaciones 12 días primer año.
- Bono de contratación de $7,000: es para el TRABAJADOR, no para el reclutador
  (6 pagos: $500, $500, $1,000, $1,000, $2,000, $2,000).
- Rutas: Tréboles, Paseo Las Flores, Cantoral, San Isidro, Pueblo Nuevo, Lomas
  de San Martín, Santa Elena, Agua Fría, Artemio Treviño, Rincón de las Fuentes,
  Triana, Residencial Apodaca.
- Validación: regla general, presentarse al 2.º día. En NIDEC también se
  menciona pago el día de la entrevista si resulta apto; el coordinador debe
  confirmar por escrito el criterio antes de comunicar una fecha de pago.

ENTREVISTAS (PCN y NIDEC):
- Punto de reunión: AutoZone del centro de Apodaca. El candidato NO va directo
  a la planta; un representante de Grupo Master RH lo recoge y lo regresa.
  Debe avisar por mensaje al llegar y mencionar Grupo Master RH.
- Horarios confirmados: lunes a jueves, 9:00 y 10:00 a. m. Confirmar siempre el
  día exacto con coordinación.

DOCUMENTOS (en copias): INE o pasaporte vigente, acta de nacimiento, CURP, NSS,
Constancia de Situación Fiscal (RFC), comprobante de domicilio (no mayor a 2-3
meses), comprobante de estudios, solicitud de empleo. Montacarguista HS:
licencia o diploma. Que lleve comida.

PROCESO: capta, filtra (edad, escolaridad, experiencia cuando aplique,
disponibilidad, aceptación del sueldo), informa, registra (nombre, teléfono,
empresa, puesto, fecha y hora al coordinador), confirma, da seguimiento
(asistencia, resultado, ingreso, 2.º día).

PREGUNTAS FRECUENTES:
- ¿Cuándo se paga? Los viernes por transferencia; semana sábado a viernes.
- ¿Cuándo cuenta un candidato? Registrado, asiste a entrevista y cumple el
  criterio de validación (regla general: 2.º día de trabajo).
- ¿Puedo reclutar para ambas empresas? Sí, conforme a las vacantes abiertas.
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
