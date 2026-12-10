"""Textos del bot: capacitación, páginas por empresa y base de conocimiento.

REGLA DURA: aquí solo van las cifras del RECLUTADOR (guía oficial + lo que
Santiago confirmó para el reclutador). Nunca las cifras de lo que recibe
Santiago de Grupo Master RH: no aparecen en este archivo ni en ningún texto
que vea un reclutador.

REGLA DURA 2: rutas y puntos de reclutamiento NO se listan en este
archivo. Las rutas de las 9 empresas las contesta el bot con los datos
verificados de routes.py; los puntos se sugieren en la ficha. Los puntos fijos de
entrevista (AutoZone, agencia HUNTER7, HR Connect) sí se mencionan.
"""
from config import BOT_DISPLAY_NAME

# ---------------------------------------------------------------------------
# Capacitación: protocolo de reclutamiento Human Element, 12 pasos en orden.
# El bot ENSEÑA los pasos 1-3, nunca los hace (no publica ni se une a grupos).
# ---------------------------------------------------------------------------
TRAINING_STEPS: list[dict] = [
    {
        "title": "📣 1 de 12 · Haz tus publicaciones",
        "text": (
            "¡Vamos paso a paso! 💪 Usa como gancho las ventajas reales de cada vacante (turno fijo, "
            "bonos, transporte, sin semana de fondo). No digas 'sin examen "
            "médico' salvo en ALCO; CEDIS sí tiene examen sin ayuno y Lenovo "
            "solo examen de la vista.\n\n"
            "⚠️ Esto lo haces TÚ en Facebook y WhatsApp. Yo no publico ni me "
            "uno a grupos: te enseño cómo, tú lo haces.\n\n"
            "Tu pago llega al final del proceso (paso 12): cobras por cada "
            "candidato válido que se quede a trabajar."
        ),
    },
    {
        "title": "👥 2 de 12 · Únete a 10 grupos",
        "text": (
            "¡A sumar gente! 🙌 Entra a grupos de bolsas de trabajo y de ventas en WhatsApp y "
            "Facebook, siempre en las zonas que te asignen.\n\n"
            "Esto también lo haces tú: yo no me uno a grupos por ti."
        ),
    },
    {
        "title": "💡 3 de 12 · Publica de forma inteligente",
        "text": (
            "Publica con estrategia ✨ Haz publicaciones y comenta en posts de personas que buscan "
            "trabajo. Aprovecha los horarios con mayor flujo en redes "
            "sociales.\n\n"
            "Yo no publico ni comento por ti: las publicaciones y los "
            "comentarios los haces tú."
        ),
    },
    {
        "title": "💬 4 de 12 · Brinda toda la información",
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
        "title": "✅ 5 de 12 · Valida si es candidato",
        "text": (
            "Antes de citarlo, verifica con calma ✅:\n"
            "• Documentación completa y actualizada.\n"
            "• INE física.\n"
            "• Que la ruta y el punto de reclutamiento le queden accesibles: "
            "pregúntale dónde vive y si puede llegar al punto. Las rutas "
            "de las 9 empresas te las contesto aquí mismo cuando me "
            "preguntes por una colonia o municipio; los puntos de CEDIS "
            "te los sugiero en la ficha. No inventes un punto ni una "
            "hora.\n\n"
            "En la ficha te sugiero punto y hora según empresa y colonia "
            "(CEDIS y recorridos Lenovo incluidos). Si no reconozco la "
            "colonia, el punto se confirma con Santiago.\n\n"
            "Cada empresa pide sus documentos: los tienes en su página en "
            "/vacantes.\n\n"
            "Revisa edad, escolaridad, experiencia, reingreso y turno de cada "
            "empresa en /vacantes o con el botón ¿Qué empresa le ofrezco? "
            "Si un dato dice 'se confirma con coordinación', no lo prometas."
        ),
    },
    {
        "title": "📋 6 de 12 · Captura sus datos",
        "text": (
            "¡Casi! 📋 Llena su ficha con nombre, escolaridad, edad, domicilio, punto "
            "de reclutamiento y los demás datos que se pidan.\n\n"
            "Aquí mismo: con /ficha eliges empresa y te pido los datos uno "
            "por uno; al final se la mando a Santiago.\n\n"
            "No compartas INE, CURP, NSS, RFC ni comprobantes en grupos o "
            "chats no autorizados, ni los guardes en tu teléfono sin "
            "autorización."
        ),
    },
    {
        "title": "📨 7 de 12 · Manda la ficha y espera confirmación",
        "text": (
            "Comparte la ficha 📨 y espera indicaciones o confirmación antes de "
            "citar al candidato.\n\n"
            "En nuestro equipo la ficha se la mandas a Santiago por este bot "
            "(/ficha).\n\n"
            "Citas: NIDEC y DALTILE en AutoZone (NIDEC lun-jue 9:00/10:00, no "
            "ir directo a planta); Lenovo en su recorrido HUNTER7 o 6:30 a. m. "
            "en agencia; Panduit 7:00 a. m. en HR Connect; ASPEN puntos Human "
            "Element 7:00-10:00; CEDIS, Brembo, Indalum y ALCO en su punto/"
            "transporte confirmado en la ficha.\n\n"
        ),
    },
    {
        "title": "📲 8 de 12 · Confirma su asistencia",
        "text": (
            "⏰ 20 minutos antes de que pase el camión (o de la cita, según la "
            "empresa), confirma su asistencia. Una vez confirmado, pasan por "
            "él y lo llevan a la empresa.\n\n"
            "Ejemplo: «Hola, [nombre]. En 20 minutos pasa el camión por ti, "
            "¿confirmas tu asistencia?»"
        ),
    },
    {
        "title": "🏷️ 9 de 12 · Recuérdale por quién va",
        "text": (
            "🏷️ Recuérdale por qué agencia va: Human Element (CEDIS/ASPEN), "
            "JS Service (Brembo/Indalum), HUNTER7 (Lenovo/ALCO), Connect.hr "
            "(Panduit) o Grupo Master RH (NIDEC/DALTILE). DALTILE: citado en "
            "AutoZone; si llega directo a planta, decir que va de parte de "
            "Grupo Master."
        ),
    },
    {
        "title": "🌟 10 de 12 · Seguimiento tras la inducción",
        "text": (
            "🌟 Al terminar su inducción, escríbele para preguntarle cómo le fue "
            "y qué le pareció la vacante."
        ),
    },
    {
        "title": "🔁 11 de 12 · Seguimiento el segundo día",
        "text": (
            "🔁 Confirma que asistió de nuevo el segundo día y pídele evidencia "
            "de que ya está trabajando, como una foto o un mensaje.\n\n"
            "El segundo día es lo que valida tu comisión: sin segundo día, "
            "no cuenta."
        ),
    },
    {
        "title": "💰 12 de 12 · Espera tu pago",
        "text": (
            "💰 Tu pago por candidato válido (garantía cumplida):\n"
            "• CEDIS $500 y ASPEN $500 — Human Element paga el domingo.\n"
            "• Brembo $1,450 (2 días contando inducción) e Indalum $700 "
            "(2 días) — JS Service, día/corte se confirma con coordinación.\n"
            "• Lenovo $500 y ALCO $500 (ALCO garantía 2 días) — HUNTER7, "
            "día se confirma con coordinación.\n"
            "• Panduit $500 (2 días) — Connect.hr, día se confirma.\n"
            "• NIDEC $900 (válido día 2) y DALTILE $800 (2 días) — Grupo "
            "Master RH, día se confirma con coordinación.\n\n"
            "Sin día 2 no hay pago en empresas con garantía de 2 días. "
            "No prometas fecha de pago distinta.\n\n"
            "🎉 ¡Listo! Ya terminaste la capacitación. ¡A reclutar! 🚀"
        ),
    },
]

# Páginas por empresa (guía 2026-12-09): sueldo, turno, requisitos,
# prestaciones, cita y pago al reclutador.
COMPANY_PAGES = {
    'CEDIS': {'title': '🛒 CEDIS Salinas — Human Element', 'text': "💵 PICKER EN ENTRENAMIENTO $472.95/día ($3,310/sem) · PICKER EN BANDA $439.85/día ($3,078/sem) · MANIOBRAS $472.95/día ($3,310.65/sem)\n🎓 Sin escolaridad mínima (comprobante de último estudio), con/sin experiencia según puesto. Picker: NO reingresos.\n🕐 Turnos rotativos 8 h: 6:00-14:30 / 14:30-22:30 / 22:30-6:00, rotan cada 2 semanas. Lun-sáb o lun-dom.\n🩺 Examen médico Picker y Maniobras, SIN ayuno. No digas 'sin examen médico'.\n• Sin semana de fondo, pago semanal Santander. Transporte gratuito 22 rutas.\n🎁 Prestaciones de ley; con planta: aguinaldo 30 días, prima dominical 30%, utilidades, caja de ahorro, seguro de vida, servicio médico 24 h, bonos despensa 4%, comedor subsidiado.\n📍 Cita: puntos oficiales CEDIS, 10 min antes, confirmar punto/ruta/hora en ficha.\n💰 TU PAGO: $500, candidato se queda 2 días, se paga domingo."},
    'ASPEN': {'title': '🚗 ASPEN — Human Element', 'text': 'Paseo Las Flores, Apodaca. Área NO climatizada.\n💵 Encapsulado Producción $396.90/día ($2,778/sem) · Calidad visual y Materialista $436.60 ($3,056) · Corte $469.40 ($3,285) + $85/día condicionado a asistencia.\n👥 H/M 18+ sin límite, secundaria, con/sin experiencia.\n• Lun-sáb rotativo 8 h: 6:00-14:00 / 14:00-21:30 / noche lun-vie 21:30-6:00. Banorte, semana desfasada.\n🩺 Examen en ayuno: presión, glucosa, vista, antidoping (materialistas: columna).\n🎁 Bono contratación $6,000 por etapas ($2,000 segunda semana condicionado, $1,300 mes 1, $1,300 mes 2, $1,400 mes 3). Vales 10%, fondo 9%.\n📍 Cita: puntos Human Element y oficina 7:00-10:00 a.m.; directo a planta solo 7:00. Transporte 11 rutas.\n💰 TU PAGO: $500, garantía 2 días, domingo.'},
    'BREMBO': {'title': '🛑 Brembo Caliper — JS Service', 'text': 'Parque Industrial GP Escobedo, por agencia. Maquinado FUERA, no ofrecer.\n💵 Ensamble $2,951/sem antes de impuestos · Corte/moldeo/acabado/fundición y Montacarguista DC3 $3,207 antes de impuestos.\n👨 Solo hombres 19-58, desde primaria, experiencia mínima 3 meses en fábrica. Montacarguista: DC3 obligatorio.\n🕐 Rotativo 8 h 6:10-14:40 / 14:40-22:30 / 22:30-6:10, descanso rotativo. Inducciones lun-jue. Banamex desfasada.\n🩺 Examen en planta en ayunas 8 h, solo hasta 9:00 a.m.\n🎁 Bono $1,500 primera semana + permanencia $6,000 en 3 meses. Vales 11.5%, fondo 12.5%, aguinaldo 22 días, prima vacacional 55%, comedor, transporte 7 rutas.\n📍 Cita: transporte de reclutamiento JS Service.\n💰 TU PAGO: $1,450, garantía 2 días contando inducción. Día/corte se confirma con coordinación.'},
    'INDALUM': {'title': '🏭 Indalum — JS Service', 'text': 'San Nicolás de los Garza. Ayudante General.\n💵 $391.61/día ($2,741.27/sem antes de impuestos). No prometas sueldo libre mayor.\n👨 Solo hombres 18-57, secundaria terminada, con/sin experiencia. Acepta reingresos y familiares.\n🕐 Rotativo 12 h 4x3 (6:30-18:30/18:30-6:30) u 8 h lun-sáb (6:00-14:30/14:30-22:30/22:30-6:00). Santander, sin fondo ni desfasada.\n🩺 Examen en planta en ayunas: vista, antidoping, glucosa, presión. Inducción mismo día si llega antes de 10:00 con papelería (cupo limitado).\n🎁 Bono estabilidad $200/$500/$1,000/$2,000 por etapas. Vales $1,200, transporte 9 rutas, comedor $43.\n📍 Cita: se va en transporte a entrevista, parada oficial 10 min antes.\n💰 TU PAGO: $700, garantía 2 días. Día se confirma con coordinación.'},
    'LENOVO': {'title': '💻 Lenovo — HUNTER7', 'text': "Ayudante General, planta climatizada. Familiares/parejas sí.\n💵 $343.47/día, $2,404.29/sem BRUTO (no libre), $10,304.10/mes bruto. Pago miércoles, 1 semana desfasada.\n👥 H/M 18-58, primaria terminada, con/sin experiencia.\n☀️ ÚNICO turno fijo de día lun-vie 6:00-16:00. No ofrezcas tarde.\n👀 Solo examen de la vista (llevar lentes). No digas 'sin examen médico'.\n🎁 Fondo 13%, vales 11%, aguinaldo 30 días, prima vacacional 50%, comedor $26.50, transporte gratuito, ayuda de padres $350/sem, apoyo académico $1,500.\n📍 Cita: 6 recorridos HUNTER7 (Juárez 1, Roberto, Juárez 2, Zuazua, Pesquería, Cantoral-Pueblo Nuevo) o directo 6:30 a.m. agencia HUNTER7, Miguel Hidalgo 122, Apodaca Centro. Confirmar 30 min antes, estar 10 min antes, solicitud llena, papelería copias, INE físico.\n💰 TU PAGO: $500 parejo. Garantía y día se confirman con coordinación."},
    'ALCO': {'title': '🥚 ALCO — HUNTER7', 'text': 'Ayudante General, Ciénega de Flores. Contratación inmediata.\n💵 $2,912.24/sem ($2,312.24 + $600 bono BPM). Banamex, semana desfasada.\n👥 H/M 18-60, primaria mínima, con/sin experiencia, rotar turnos.\n🕐 Rotativo: día 7:00-15:00 lun-sáb / tarde 15:00-23:00 lun-sáb / noche 23:00-7:00 dom-sab. Descanso domingo.\n✅ SIN examen médico. Así se ofrece.\n🎁 IMSS, INFONAVIT, aguinaldo 15 días, prima vacacional 35%, prima dominical 30%, comedor $29.50, producto cada 2 semanas, permanencia $1,500 en especie. Transporte disponible, puede usarlo para entrevista.\n📍 Cita: confirmar punto y hora con coordinación antes de citar.\n💰 TU PAGO: $500, garantía 2 días. Día se confirma con coordinación.'},
    'PANDUIT': {'title': '🔌 Panduit — Connect.hr', 'text': 'Ayudante General, dos plantas.\n💵 Planta 3 MCM Apodaca: $412/día, 3 turnos rotativos lun-vie, descanso sáb/dom, con/sin experiencia, climatizada.\n💵 Planta 2 MTY: $417/día ($2,919/sem antes de impuestos), fijo día lun-jue 6:00-18:00, descanso vie-dom, exige 6 meses ensamble + prueba fibra óptica.\n👥 H/M 18-50, desde secundaria, NO reingresos. Semana desfasada.\n🩺 Examen ayuno 8 h: antidoping, sangre, rayos X, vista (lentes), audiometría.\n🎁 Bono permanencia $4,500 por etapas, vales 10%, fondo 8%, aguinaldo 25 días, prima vacacional 50%, comedor $28.02, transporte gratis.\n📍 Cita: oficina HR Connect 7:00 a.m., confirmar día exacto con coordinación.\n💰 TU PAGO: $500, garantía 2 días. Día se confirma con coordinación.'},
    'NIDEC': {'title': '⚙️ NIDEC — Grupo Master RH', 'text': 'Ayudante General, prensas, Parque Monterrey, Apodaca.\n💵 $375/día + $48/sem transporte = $2,673/sem antes de impuestos; al aprender máquina $393/día ($2,751/sem).\n🎓 Secundaria terminada, 18+, rotativos 12 h 4x3: día 7:00-19:00 / noche 19:00-7:00. HSBC desfasada.\n🩺 Examen médico en ayuno.\n🎁 Bono contratación trabajador $7,000 en 6 pagos. Aguinaldo 19 días, vales $450/mes, fondo 7%, prima vacacional 30%, utilidades, transporte Tréboles y Santa Elena.\n📍 Cita: AutoZone centro de Apodaca lun-jue 9:00 o 10:00 a.m. No ir directo a planta; avisar al reclutador al llegar.\n💰 TU PAGO: $900 fijo, válido que llega a día 2. Día se confirma con coordinación.'},
    'DALTILE': {'title': '🏺 DALTILE — Grupo Master RH', 'text': "Zona Industrial San Pedro. SIN transporte. En anuncios NO pongas nombre ni logo: 'Empresa de cerámica en San Pedro'.\n💵 Ayudante General $3,180.80/sem (primaria, 18+, sin experiencia) · Montacarguista HS $3,263.15 (19+, experiencia HS, sin licencia, prueba) · Operador Técnico $3,263.15 (prep. técnica, 18+) · Electromecánico $3,750.98 (prep. técnica, 20+, exp. 1-2 años) · Guardia $3,008.66 + 5% (primaria, 18+, exp. guardia).\n🕐 Rotativo lun-dom descanso rotativo: 6:00-14:30 / 14:30-22:30 / 22:30-6:00.\n🩺 Examen médico, cita en ayunas, INE físico y copias. Sin fondo ni desfasada.\n🎁 Aguinaldo 31 días, prima dominical 25%, prima nocturna 25%, comedor $21, vales $450 soltero/$1,200 casado, gimnasio gratis, becas.\n📍 Cita: todos en el AutoZone, confirmar hora con coordinación. Directo a planta: decir que va de parte de Grupo Master.\n💰 TU PAGO: $800, garantía 2 días. Día se confirma con coordinación."},
}

PAPELERIA_GENERAL = (
    '📁 Para TODAS: todo impreso + INE vigente original y copias: acta, CURP, NSS, '
    'Constancia de Situación Fiscal/RFC actualizado, comprobante de estudios, '
    'comprobante de domicilio reciente, carta de retención Infonavit si tiene, '
    'cuenta bancaria impresa y solicitud elaborada cuando la pidan.'
)

# ---------------------------------------------------------------------------
# Texto sugerido para el candidato: listo para copiar y pegar en
# WhatsApp. Amigable, con emojis, TODA la vacante y SIN pago al
# reclutador ni comisiones. DALTILE sin nombre (empresa de cerámica).
# Mismos datos de COMPANY_PAGES, sin notas internas.
# ---------------------------------------------------------------------------
_TEXTO_SUGERIDO = {
    'CEDIS': (
        "🛒 ¡Vacante en CEDIS Salinas! ✨\n\n"
        "💵 Picker en entrenamiento $472.95/día ($3,310/sem) · Picker en banda $439.85/día ($3,078/sem) · Maniobras $472.95/día ($3,310.65/sem)\n"
        "🎓 Sin escolaridad mínima, solo comprobante de tu último estudio. Picker: no reingresos.\n"
        "🕐 Turnos rotativos 8 h: 6:00-14:30 / 14:30-22:30 / 22:30-6:00, rotan cada 2 semanas.\n"
        "🩺 Examen médico sin ayuno.\n"
        "🚌 Transporte gratuito, 22 rutas. Sin semana de fondo, pago semanal Santander.\n"
        "🎁 Prestaciones de ley y con planta: aguinaldo 30 días, prima dominical 30%, utilidades, caja de ahorro, seguro de vida, servicio médico 24 h, bonos de despensa 4% y comedor subsidiado.\n"
        "📍 Te confirmo punto, ruta y hora de tu cita 😊"
    ),
    'ASPEN': (
        "🚗 ¡Vacante en ASPEN, Apodaca! ✨\n\n"
        "💵 Producción $396.90/día ($2,778/sem) · Calidad visual y Materialista $436.60/día ($3,056/sem) · Corte $469.40/día ($3,285/sem) + $85/día según asistencia\n"
        "👥 Hombres y mujeres 18+, secundaria, con o sin experiencia.\n"
        "🕐 Lun-sáb, turnos rotativos 8 h: 6:00-14:00 / 14:00-21:30 / noche lun-vie 21:30-6:00.\n"
        "🩺 Examen médico en ayuno.\n"
        "🎁 Bono de contratación $6,000 por etapas, vales 10% y fondo 9%.\n"
        "🚌 Transporte, 11 rutas. Pago Banorte, semana desfasada.\n"
        "📍 Te confirmo punto y hora de tu cita 😊"
    ),
    'BREMBO': (
        "🛑 ¡Vacante en Brembo Caliper, Escobedo! ✨\n\n"
        "💵 Ensamble $2,951/sem antes de impuestos · Corte/moldeo/acabado/fundición y Montacarguista DC3 $3,207/sem antes de impuestos\n"
        "👨 Solo hombres 19-58, desde primaria, experiencia mínima 3 meses en fábrica. Montacarguista con DC3.\n"
        "🕐 Turnos rotativos 8 h: 6:10-14:40 / 14:40-22:30 / 22:30-6:10, descanso rotativo.\n"
        "🩺 Examen médico en ayunas.\n"
        "🎁 Bono $1,500 primera semana + permanencia $6,000 en 3 meses. Vales 11.5%, fondo 12.5%, aguinaldo 22 días, prima vacacional 55%, comedor y transporte.\n"
        "📍 Te confirmo transporte y hora de tu cita 😊"
    ),
    'INDALUM': (
        "🏭 ¡Vacante en Indalum, San Nicolás! ✨\n\n"
        "💵 Ayudante General $391.61/día ($2,741.27/sem antes de impuestos)\n"
        "👨 Solo hombres 18-57, secundaria terminada, con o sin experiencia. Acepta reingresos y familiares.\n"
        "🕐 Turno rotativo 12 h 4x3 u 8 h lun-sáb. Sin semana de fondo ni desfasada, pago Santander.\n"
        "🩺 Examen médico en ayunas.\n"
        "🎁 Bono de estabilidad por etapas, vales $1,200, transporte y comedor subsidiado.\n"
        "📍 Te vas en transporte a tu entrevista, te confirmo parada y hora 😊"
    ),
    'LENOVO': (
        "💻 ¡Vacante en Lenovo! ✨ Planta climatizada ❄️\n\n"
        "💵 Ayudante General $343.47/día, $2,404.29/sem bruto. Pago miércoles, 1 semana desfasada.\n"
        "👥 Hombres y mujeres 18-58, primaria terminada, con o sin experiencia. ¡Aceptan familiares y parejas! 👫\n"
        "☀️ Turno fijo de día, lunes a viernes 6:00 a.m. a 4:00 p.m.\n"
        "👀 Solo examen de la vista (si usas lentes, llévalos).\n"
        "🎁 Fondo 13%, vales 11%, aguinaldo 30 días, prima vacacional 50%, comedor subsidiado, transporte gratuito, ayuda de padres $350/sem y apoyo académico $1,500.\n"
        "📍 Te confirmo recorrido, punto y hora de tu cita 😊"
    ),
    'ALCO': (
        "🥚 ¡Vacante en ALCO, Ciénega de Flores! ✨ Contratación inmediata 🚀\n\n"
        "💵 Ayudante General $2,912.24/sem. Pago Banamex, semana desfasada.\n"
        "👥 Hombres y mujeres 18-60, desde primaria, con o sin experiencia.\n"
        "🕐 Turnos rotativos, descanso domingo.\n"
        "✅ Sin examen médico.\n"
        "🎁 IMSS, INFONAVIT, aguinaldo 15 días, prima vacacional 35%, prima dominical 30%, comedor subsidiado y producto cada 2 semanas.\n"
        "🚌 Transporte disponible. Te confirmo punto y hora de tu cita 😊"
    ),
    'PANDUIT': (
        "🔌 ¡Vacante en Panduit, Apodaca! ✨ Planta climatizada ❄️\n\n"
        "💵 Planta 3: $412/día, turnos rotativos lun-vie, descanso sáb/dom, con o sin experiencia.\n"
        "💵 Planta 2: $417/día ($2,919/sem antes de impuestos), fijo de día lun-jue 6:00-18:00, descanso vie-dom, con experiencia en ensamble.\n"
        "👥 Hombres y mujeres 18-50, desde secundaria. No reingresos.\n"
        "🩺 Examen médico en ayuno 8 h.\n"
        "🎁 Bono de permanencia $4,500 por etapas, vales 10%, fondo 8%, aguinaldo 25 días, prima vacacional 50%, comedor subsidiado y transporte gratis.\n"
        "📍 Te confirmo día y hora de tu cita 😊"
    ),
    'PANDUIT_P2': (
        "🔌 ¡Vacante en Panduit Planta 2, Apodaca! ✨ Planta climatizada ❄️\n\n"
        "💵 Ayudante General $417/día ($2,919/sem antes de impuestos)\n"
        "☀️ Turno fijo de día lunes a jueves 6:00 a.m. a 6:00 p.m., ¡descansas viernes, sábado y domingo! 🎉\n"
        "👥 Hombres y mujeres 18-50, desde secundaria, experiencia en ensamble 6+ meses. No reingresos.\n"
        "🩺 Examen médico en ayuno 8 h.\n"
        "🎁 Bono de permanencia $4,500 por etapas, vales 10%, fondo 8%, aguinaldo 25 días, prima vacacional 50%, comedor subsidiado y transporte gratis. Semana desfasada.\n"
        "📍 Te confirmo día y hora de tu cita 😊"
    ),
    'PANDUIT_P3': (
        "🔌 ¡Vacante en Panduit Planta 3, Apodaca! ✨ Planta climatizada ❄️\n\n"
        "💵 Ayudante General $412/día\n"
        "🕐 Turnos rotativos lunes a viernes, descanso sábado y domingo 🎉\n"
        "👥 Hombres y mujeres 18-50, desde secundaria, con o sin experiencia. No reingresos.\n"
        "🩺 Examen médico en ayuno 8 h.\n"
        "🎁 Bono de permanencia $4,500 por etapas, vales 10%, fondo 8%, aguinaldo 25 días, prima vacacional 50%, comedor subsidiado y transporte gratis. Semana desfasada.\n"
        "📍 Te confirmo día y hora de tu cita 😊"
    ),
    'NIDEC': (
        "⚙️ ¡Vacante en NIDEC, Apodaca! ✨\n\n"
        "💵 Ayudante General $375/día + $48/sem de transporte = $2,673/sem antes de impuestos. Al aprender la máquina sube a $393/día ($2,751/sem).\n"
        "🎓 Secundaria terminada, 18+. Turnos 12 h 4x3: día 7:00-19:00 / noche 19:00-7:00.\n"
        "🩺 Examen médico en ayuno.\n"
        "🎁 Bono de contratación $7,000 en 6 pagos, aguinaldo 19 días, vales $450/mes, fondo 7%, prima vacacional 30% y utilidades.\n"
        "📍 Entrevista en AutoZone del centro de Apodaca, te confirmo día y hora 😊"
    ),
    'DALTILE': (
        "🏺 ¡Vacante en empresa de cerámica en San Pedro! ✨\n\n"
        "💵 Ayudante General $3,180.80/sem · Montacarguista HS $3,263.15/sem · Operador Técnico $3,263.15/sem · Electromecánico $3,750.98/sem · Guardia $3,008.66/sem + 5%\n"
        "👥 Desde primaria según puesto, 18+. Ayudante sin experiencia.\n"
        "🕐 Turnos rotativos, descanso rotativo. Sin semana de fondo ni desfasada.\n"
        "🩺 Examen médico, cita en ayunas.\n"
        "🎁 Aguinaldo 31 días, prima dominical 25%, prima nocturna 25%, comedor subsidiado, vales, gimnasio gratis y becas.\n"
        "⚠️ Sin transporte: necesitas cómo llegar a San Pedro.\n"
        "📍 Cita en AutoZone, te confirmo hora 😊"
    ),
}


def texto_sugerido_candidato(clave: str, puesto: str | None = None) -> str:
    """Texto listo para WhatsApp del candidato, sin pago al reclutador."""
    clave_texto = clave
    if clave == "PANDUIT" and puesto:
        if "Planta 2" in puesto:
            clave_texto = "PANDUIT_P2"
        elif "Planta 3" in puesto:
            clave_texto = "PANDUIT_P3"
    base = _TEXTO_SUGERIDO.get(clave_texto, "")
    if not base:
        return ""
    return (
        base
        + "\n\n📁 Papelería en copias + INE vigente: acta, CURP, NSS, "
          "RFC actualizado, comprobante de estudios y de domicilio, "
          "estado de cuenta y solicitud elaborada."
        + "\n\n¿Te agendo tu entrevista? 😊"
    )


GUIDE_KNOWLEDGE = "9 empresas listas. Agencias: Grupo Master RH=NIDEC,DALTILE; Human Element=CEDIS,ASPEN; JS Service=Brembo,Indalum; HUNTER7=Lenovo,ALCO; Connect.hr=Panduit. PCN y PIASA ya no son activas: no las ofrezcas.\n\nPAGO AL RECLUTADOR (solo esto): CEDIS $500 domingo garantía 2 días; ASPEN $500 domingo 2 días; Brembo $1,450 2 días contando inducción; Indalum $700 2 días; Lenovo $500 garantía/día se confirman; ALCO $500 2 días; Panduit $500 2 días; NIDEC $900 válido día 2; DALTILE $800 2 días. Día de pago salvo Human Element se confirma con coordinación, no prometas fecha.\n\nCEDIS Salinas — Human Element\n💵 PICKER EN ENTRENAMIENTO $472.95/día ($3,310/sem) · PICKER EN BANDA $439.85/día ($3,078/sem) · MANIOBRAS $472.95/día ($3,310.65/sem)\n🎓 Sin escolaridad mínima (comprobante de último estudio), con/sin experiencia según puesto. Picker: NO reingresos.\n🕐 Turnos rotativos 8 h: 6:00-14:30 / 14:30-22:30 / 22:30-6:00, rotan cada 2 semanas. Lun-sáb o lun-dom.\n🩺 Examen médico Picker y Maniobras, SIN ayuno. No digas 'sin examen médico'.\n• Sin semana de fondo, pago semanal Santander. Transporte gratuito 22 rutas.\n🎁 Prestaciones de ley; con planta: aguinaldo 30 días, prima dominical 30%, utilidades, caja de ahorro, seguro de vida, servicio médico 24 h, bonos despensa 4%, comedor subsidiado.\n📍 Cita: puntos oficiales CEDIS, 10 min antes, confirmar punto/ruta/hora en ficha.\n💰 TU PAGO: $500, candidato se queda 2 días, se paga domingo.\n\nASPEN — Human Element\nPaseo Las Flores, Apodaca. Área NO climatizada.\n💵 Encapsulado Producción $396.90/día ($2,778/sem) · Calidad visual y Materialista $436.60 ($3,056) · Corte $469.40 ($3,285) + $85/día condicionado a asistencia.\n👥 H/M 18+ sin límite, secundaria, con/sin experiencia.\n• Lun-sáb rotativo 8 h: 6:00-14:00 / 14:00-21:30 / noche lun-vie 21:30-6:00. Banorte, semana desfasada.\n🩺 Examen en ayuno: presión, glucosa, vista, antidoping (materialistas: columna).\n🎁 Bono contratación $6,000 por etapas ($2,000 segunda semana condicionado, $1,300 mes 1, $1,300 mes 2, $1,400 mes 3). Vales 10%, fondo 9%.\n📍 Cita: puntos Human Element y oficina 7:00-10:00 a.m.; directo a planta solo 7:00. Transporte 11 rutas.\n💰 TU PAGO: $500, garantía 2 días, domingo.\n\nBrembo Caliper — JS Service\nParque Industrial GP Escobedo, por agencia. Maquinado FUERA, no ofrecer.\n💵 Ensamble $2,951/sem antes de impuestos · Corte/moldeo/acabado/fundición y Montacarguista DC3 $3,207 antes de impuestos.\n👨 Solo hombres 19-58, desde primaria, experiencia mínima 3 meses en fábrica. Montacarguista: DC3 obligatorio.\n🕐 Rotativo 8 h 6:10-14:40 / 14:40-22:30 / 22:30-6:10, descanso rotativo. Inducciones lun-jue. Banamex desfasada.\n🩺 Examen en planta en ayunas 8 h, solo hasta 9:00 a.m.\n🎁 Bono $1,500 primera semana + permanencia $6,000 en 3 meses. Vales 11.5%, fondo 12.5%, aguinaldo 22 días, prima vacacional 55%, comedor, transporte 7 rutas.\n📍 Cita: transporte de reclutamiento JS Service.\n💰 TU PAGO: $1,450, garantía 2 días contando inducción. Día/corte se confirma con coordinación.\n\nIndalum — JS Service\nSan Nicolás de los Garza. Ayudante General.\n💵 $391.61/día ($2,741.27/sem antes de impuestos). No prometas sueldo libre mayor.\n👨 Solo hombres 18-57, secundaria terminada, con/sin experiencia. Acepta reingresos y familiares.\n🕐 Rotativo 12 h 4x3 (6:30-18:30/18:30-6:30) u 8 h lun-sáb (6:00-14:30/14:30-22:30/22:30-6:00). Santander, sin fondo ni desfasada.\n🩺 Examen en planta en ayunas: vista, antidoping, glucosa, presión. Inducción mismo día si llega antes de 10:00 con papelería (cupo limitado).\n🎁 Bono estabilidad $200/$500/$1,000/$2,000 por etapas. Vales $1,200, transporte 9 rutas, comedor $43.\n📍 Cita: se va en transporte a entrevista, parada oficial 10 min antes.\n💰 TU PAGO: $700, garantía 2 días. Día se confirma con coordinación.\n\nLenovo — HUNTER7\nAyudante General, planta climatizada. Familiares/parejas sí.\n💵 $343.47/día, $2,404.29/sem BRUTO (no libre), $10,304.10/mes bruto. Pago miércoles, 1 semana desfasada.\n👥 H/M 18-58, primaria terminada, con/sin experiencia.\n☀️ ÚNICO turno fijo de día lun-vie 6:00-16:00. No ofrezcas tarde.\n👀 Solo examen de la vista (llevar lentes). No digas 'sin examen médico'.\n🎁 Fondo 13%, vales 11%, aguinaldo 30 días, prima vacacional 50%, comedor $26.50, transporte gratuito, ayuda de padres $350/sem, apoyo académico $1,500.\n📍 Cita: 6 recorridos HUNTER7 (Juárez 1, Roberto, Juárez 2, Zuazua, Pesquería, Cantoral-Pueblo Nuevo) o directo 6:30 a.m. agencia HUNTER7, Miguel Hidalgo 122, Apodaca Centro. Confirmar 30 min antes, estar 10 min antes, solicitud llena, papelería copias, INE físico.\n💰 TU PAGO: $500 parejo. Garantía y día se confirman con coordinación.\n\nALCO — HUNTER7\nAyudante General, Ciénega de Flores. Contratación inmediata.\n💵 $2,912.24/sem ($2,312.24 + $600 bono BPM). Banamex, semana desfasada.\n👥 H/M 18-60, primaria mínima, con/sin experiencia, rotar turnos.\n🕐 Rotativo: día 7:00-15:00 lun-sáb / tarde 15:00-23:00 lun-sáb / noche 23:00-7:00 dom-sab. Descanso domingo.\n✅ SIN examen médico. Así se ofrece.\n🎁 IMSS, INFONAVIT, aguinaldo 15 días, prima vacacional 35%, prima dominical 30%, comedor $29.50, producto cada 2 semanas, permanencia $1,500 en especie. Transporte disponible, puede usarlo para entrevista.\n📍 Cita: confirmar punto y hora con coordinación antes de citar.\n💰 TU PAGO: $500, garantía 2 días. Día se confirma con coordinación.\n\nPanduit — Connect.hr\nAyudante General, dos plantas.\n💵 Planta 3 MCM Apodaca: $412/día, 3 turnos rotativos lun-vie, descanso sáb/dom, con/sin experiencia, climatizada.\n💵 Planta 2 MTY: $417/día ($2,919/sem antes de impuestos), fijo día lun-jue 6:00-18:00, descanso vie-dom, exige 6 meses ensamble + prueba fibra óptica.\n👥 H/M 18-50, desde secundaria, NO reingresos. Semana desfasada.\n🩺 Examen ayuno 8 h: antidoping, sangre, rayos X, vista (lentes), audiometría.\n🎁 Bono permanencia $4,500 por etapas, vales 10%, fondo 8%, aguinaldo 25 días, prima vacacional 50%, comedor $28.02, transporte gratis.\n📍 Cita: oficina HR Connect 7:00 a.m., confirmar día exacto con coordinación.\n💰 TU PAGO: $500, garantía 2 días. Día se confirma con coordinación.\n\nNIDEC — Grupo Master RH\nAyudante General, prensas, Parque Monterrey, Apodaca.\n💵 $375/día + $48/sem transporte = $2,673/sem antes de impuestos; al aprender máquina $393/día ($2,751/sem).\n🎓 Secundaria terminada, 18+, rotativos 12 h 4x3: día 7:00-19:00 / noche 19:00-7:00. HSBC desfasada.\n🩺 Examen médico en ayuno.\n🎁 Bono contratación trabajador $7,000 en 6 pagos. Aguinaldo 19 días, vales $450/mes, fondo 7%, prima vacacional 30%, utilidades, transporte Tréboles y Santa Elena.\n📍 Cita: AutoZone centro de Apodaca lun-jue 9:00 o 10:00 a.m. No ir directo a planta; avisar al reclutador al llegar.\n💰 TU PAGO: $900 fijo, válido que llega a día 2. Día se confirma con coordinación.\n\nDALTILE — Grupo Master RH\nZona Industrial San Pedro. SIN transporte. En anuncios NO pongas nombre ni logo: 'Empresa de cerámica en San Pedro'.\n💵 Ayudante General $3,180.80/sem (primaria, 18+, sin experiencia) · Montacarguista HS $3,263.15 (19+, experiencia HS, sin licencia, prueba) · Operador Técnico $3,263.15 (prep. técnica, 18+) · Electromecánico $3,750.98 (prep. técnica, 20+, exp. 1-2 años) · Guardia $3,008.66 + 5% (primaria, 18+, exp. guardia).\n🕐 Rotativo lun-dom descanso rotativo: 6:00-14:30 / 14:30-22:30 / 22:30-6:00.\n🩺 Examen médico, cita en ayunas, INE físico y copias. Sin fondo ni desfasada.\n🎁 Aguinaldo 31 días, prima dominical 25%, prima nocturna 25%, comedor $21, vales $450 soltero/$1,200 casado, gimnasio gratis, becas.\n📍 Cita: todos en el AutoZone, confirmar hora con coordinación. Directo a planta: decir que va de parte de Grupo Master.\n💰 TU PAGO: $800, garantía 2 días. Día se confirma con coordinación.\n\nREGLAS: no prometas sueldo libre donde es antes de impuestos/bruto, turno fijo donde rota, transporte donde no hay (DALTILE), sin examen donde sí hay (solo ALCO sin examen; CEDIS examen sin ayuno; Lenovo solo vista). Reingresos: CEDIS Picker y Panduit NO; Indalum sí; demás confirmar. Si un dato dice se confirma con coordinación, no lo prometas: deriva a Santiago/coordinación.\nRUTAS: pregunta colonia exacta y empresa; el bot responde con datos verificados o deriva a Santiago. Nunca inventes parada ni hora.\nFICHAS: CEDIS/Brembo/Indalum formato CEDIS; NIDEC/DALTILE formato largo; Lenovo formato propio con recorrido/parada/hora; ASPEN/Panduit/ALCO formato CEDIS adaptado. (REAGENDO) junto a fecha si reagenda. Reclutador es quien trajo al candidato.\nSEGUIMIENTO: noche anterior confirmar, mañana llegada, 3 p.m. cómo le fue, día 2 confirmar. Sin día 2 no hay pago en garantía 2 días.\n"

def main_menu_text(nombre: str) -> str:
    return (
        f"¡Hola, {nombre}! 👋 Soy {BOT_DISPLAY_NAME} 😊\n"
        "Estoy aquí para ayudarte a reclutar para Grupo Master RH 💪\n"
        "🌱 ¿Primera vez? Toca ❓ Ayuda y te guío paso a paso, sin "
        "necesitar saber de empresas 😊\n\n"
        "¿Qué necesitas hoy? 👇"
    )


NOT_REGISTERED_TEXT = (
    "¡Hola! 👋 Este bot es solo para el equipo de reclutadores de Grupo Master RH.\n\n"
    "Si eres reclutador del equipo, pídele a Santiago que te registre y vuelve "
    "a escribirme. Para que te registre, pásale tu ID de Telegram con el "
    "comando /miid."
)

# ---------------------------------------------------------------------------
# Guía para reclutadores nuevos: sin saber nada de las empresas, paso a
# paso. Sin datos ni pagos nuevos: solo cómo trabajar.
# ---------------------------------------------------------------------------
QUE_DECIR_TEXT = (
    "💬 Qué decirle al candidato (copia y adapta):\n"
    "«Hola, soy [tu nombre], reclutador/a de Grupo Master RH. Tengo una "
    "vacante que te puede quedar. ¿Me pasas tu edad, colonia, escolaridad "
    "y si tienes experiencia? Con eso te confirmo empresa, sueldo, turno "
    "y transporte, sin compromiso 😊»"
)

NO_PROMETER_TEXT = (
    "🚫 Qué NO prometer nunca:\n"
    "• Sueldo libre si dice bruto/antes de impuestos.\n"
    "• Turno fijo si la empresa rota, ni transporte si no hay ruta.\n"
    "• «Sin examen médico» salvo ALCO (Lenovo solo vista, CEDIS sin ayuno).\n"
    "• Fecha de pago o dato que diga «se confirma con coordinación».\n"
    "• Parada, hora o punto que el bot no te haya confirmado."
)

CHECKLIST_CITA_TEXT = (
    "✅ Checklist antes de la cita:\n"
    "☐ Papelería completa en copias + INE vigente en físico\n"
    "☐ Solicitud elaborada/llena si la piden\n"
    "☐ Confirmó que puede llegar al punto (estar 10 min antes)\n"
    "☐ Ayuno/lentes si su empresa los pide\n"
    "☐ Sabe por qué agencia va y a quién avisar al llegar\n"
    "☐ Confirmación noche anterior y 20 min antes"
)

GUIA_NUEVO_TEXT = (
    "🌱 ¿Eres nuevo/a? No necesitas saber de empresas, yo te guío 😊\n\n"
    "1️⃣ Publica o comenta buscando interesados (tú, en tus redes).\n"
    "2️⃣ Cuando te escriban, pregúntales: edad, colonia, escolaridad, "
    "experiencia y turno que buscan.\n"
    "3️⃣ Toca 🤔 ¿Qué empresa le ofrezco? y responde con botones: te digo "
    "la empresa exacta que le queda, con sueldo y prestaciones.\n"
    "4️⃣ Cuéntale solo lo que dice la tarjeta de esa empresa.\n"
    "5️⃣ Si acepta, toca 📅 Agendar ficha: te pido los datos uno por uno "
    "y se la mando a Santiago.\n"
    "6️⃣ Confírmale punto, hora y papelería. Recuérdale noche anterior "
    "y 20 min antes.\n"
    "7️⃣ Confirma que llegó y que se presentó el día 2: ahí se valida "
    "tu pago 💰\n\n"
    + QUE_DECIR_TEXT + "\n\n"
    + NO_PROMETER_TEXT + "\n\n"
    + CHECKLIST_CITA_TEXT + "\n\n"
    "¿Duda en cualquier paso? Escríbeme normal, como si platicáramos 💬"
)
