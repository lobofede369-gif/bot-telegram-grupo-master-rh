# Bot de Telegram — Grupo Master RH (solo reclutadores)

Bot de capacitación y apoyo para el equipo de reclutadores freelance de
Grupo Master RH. Los candidatos **nunca** usan este bot: ellos siguen por
WhatsApp. Es el reemplazo del bot de WhatsApp, que se apaga el 3 de diciembre
de 2026.

## Lo que hace (nada más)

1. **Capacita** reclutadores nuevos paso a paso con el protocolo de
   reclutamiento Human Element en 12 pasos: publicar, unirse a grupos,
   informar, validar, capturar la ficha, confirmar asistencia, recordar
   por quién va, seguimiento y pago. El bot ENSEÑA los pasos 1-3, nunca
   los hace: no publica ni se une a grupos.
2. **Muestra las 9 empresas por agencia** (/vacantes): Grupo Master RH
   (NIDEC, DALTILE), Human Element (CEDIS, ASPEN), JS Service (Brembo,
   Indalum), HUNTER7 (Lenovo, ALCO) y Connect.hr (Panduit), con sueldo,
   turno, requisitos, prestaciones, cita y pago al reclutador. Botón
   «¿Qué empresa le ofrezco?» con filtrado exacto y DINÁMICO: solo pregunta lo necesario según
   las respuestas (salta sexo/experiencia/ruta/restricciones cuando ya
   no cambian el resultado, avisa al momento si ya ninguna queda y
   con colonia + 1 opción muestra el resultado sin seguir preguntando;
   botones según el paso y «Ver resultado ya» con pocas opciones). Muestra la tarjeta completa de la
   empresa que sí le queda (sueldo, días/turno, prestaciones,
   requisitos, examen, cita, pago al reclutador, papelería y
   ruta/punto verificado para su zona), «📲 Texto sugerido para tu
   candidato» listo para WhatsApp en bloque copiable (sin pago al
   reclutador; DALTILE sin nombre) con botón «📋 Copiar texto para
   WhatsApp» que lo reenvía solo, botón «📅 Agendar ficha» con
   precarga de edad/colonia/puesto, y «Ver otra opción». La tarjeta
   de empresa en Vacantes trae el mismo texto y botón. Sin dato
   exacto de parada/hora deriva a coordinación, nunca inventa. PCN/PIASA ya no son activas.
3. **Responde dudas** del equipo (vacantes, sueldos, comisiones) con
   Claude Sonnet 5.5 vía FableAI, usando solo la guía oficial y las
   páginas de vacantes. Si un dato no está en la guía, lo dice y no
   inventa. Las preguntas de rutas de las 9 empresas las contesta el
   bot mismo con los datos verificados del croquis (sin pasar por la
   IA): si no tiene el dato confirmado, dice que se confirma con
   Santiago y nunca inventa una parada, una ruta ni una hora.
4. **Registra reclutadores nuevos**: nombre, cuenta o CLABE y ciudad, uno
   por uno. Guarda los datos en `data/recruiters.json` y avisa a Santiago
   por Telegram para la nómina.
5. **Recibe fichas de candidatos del reclutador**: formulario de 10 datos
   uno por uno con ejemplos, botón Volver en cada paso y resumen final
   con Confirmar/Corregir un dato antes de enviarla a Santiago.
   Para CEDIS, el bot sugiere automáticamente el punto de reclutamiento
   más cercano según la colonia del candidato, con su hora de cita (10
   minutos antes de la salida) y su recorrido; si la colonia tiene una
   ruta diaria verificada cerca, lo anota, y si el punto queda lejos
   (~10 km o más) lo marca para que el reclutador lo confirme con el
   candidato. Para PCN, NIDEC y PIASA el punto es el AutoZone del centro
   de Apodaca (cita 9:00 o 10:00 a. m.). Si la colonia no se reconoce,
   el punto se confirma con Santiago y se escribe a mano.
6. **Recuerda a cada reclutador** (memoria, ver sección abajo):
   - Si se queda a medias en una ficha, al volver retoma donde iba sin
     volver a pedir los datos ya dados.
   - Recuerda en qué paso de la capacitación va cada uno y retoma ahí.
   - Guarda todas sus fichas: con **/avance** (o "¿cuánto llevo ganado?")
     ve su capacitación, sus fichas y cuánto lleva estimado por ellas
     (solo cifras del reclutador; es estimado porque solo cuentan los
     candidatos válidos, los que se queden sus 2 días).
7. **Le manda a Santiago un resumen cada noche** (21:00, hora de Ciudad
   de México): fichas del día por reclutador, quién terminó la
   capacitación, quién va a medias, fichas a medias y estimado de la
   semana por reclutador (solo cifras del reclutador). Santiago también
   lo puede pedir cuando quiera con **/resumen** (solo él). Si no hubo
   movimiento, el resumen lo dice en una línea.
8. **Dos avisos** (cada reclutador usa el bot por su cuenta, en privado;
   no hace falta ningún grupo):
   - Cuando un reclutador termina la capacitación, Santiago recibe en
     privado: "🎓 [nombre] terminó la capacitación." Una sola vez por
     reclutador, aunque repase y vuelva a terminar.
   - Si un reclutador deja una ficha a medias 4 horas o más, el bot le
     recuerda en privado que la termine ("Te quedó una ficha a medias
     de [candidato] — ¿la terminamos? Toca 📋 Nueva ficha para seguir
     donde ibas."). Solo entre 08:00 y 21:00, una vez por borrador; si
     el reclutador toca el borrador, el conteo se reinicia. El reloj de
     estos recordatorios es el mismo ping de /health del resumen
     nocturno.
   - Noche anterior y día 2: al reclutador se le recuerda confirmar la
     cita y la asistencia; cuando el candidato cumple día 2, Santiago
     también recibe aviso automático 🎉 (una vez por ficha).
9. **Para reclutadores nuevos** 🌱: ❓ Ayuda trae la guía paso a paso
   desde cero (qué preguntar, qué decirle al candidato, qué NO
   prometer y checklist de papelería/cita). Las tarjetas de empresa y
   el resultado del filtrado repite qué no prometer y el checklist
   (reclutador nuevo, <3 fichas, con pistas cortas; con experiencia,
   versión corta), para que cualquiera pueda reclutar sin saber de
   empresas.
10. **Santiago ve las fichas de hoy por empresa** con el botón
    🏭 Fichas de hoy o /fichashoy, y el estado de Supabase con
    /diagnostico (tipo de clave y lectura/escritura, sin secretos).

En los grupos solo responde a comandos y a menciones directas. No publica
en grupos ni busca candidatos.

## Memoria persistente (Supabase, gratis)

Sin esto, los datos viven en `data/*.json` en el disco de Render: en el
plan gratis el disco es efímero y **se reinicia con cada redespliegue**
(se pierden registros, avance y fichas). Con Supabase, la memoria
sobrevive a los redeploys. Sin las variables, el bot sigue con JSON
local; con ellas, usa Supabase y el JSON queda solo como respaldo si
Supabase falla.

1. Crea un proyecto gratis en https://supabase.com (Free tier).
2. En el panel del proyecto: **SQL Editor → New query** → pega el
   archivo `supabase_schema.sql` completo → **Run**. Crea 5 tablas:
   `registered`, `recruiters`, `fichas`, `ficha_drafts` y `meta` (la
   tabla `meta` guarda valores como la fecha del último resumen
   nocturno, para no mandarlo dos veces, y también el estado de las
   conversaciones PTB: si Render se reinicia, ficha/registro/filtrado
   a medias y los botones inline siguen donde iban).
3. En Render (servicio → **Environment**) agrega:
   - `SUPABASE_URL` = `https://<tu-proyecto>.supabase.co`
   - `SUPABASE_SERVICE_KEY` = la clave `service_role` (Settings → API).
     Es secreta: nunca en el código ni en el cliente, solo en Render.
4. Redespliega (o espera el auto-deploy). El bot detecta las variables
   solo y cambia a Supabase; los datos que ya estaban en JSON local no
   se migran solos: si hay fichas importantes en `data/*.json`, avisa
   antes de activar Supabase para migrarlas a mano.

## Reglas que el bot respeta

- Solo responde a los Telegram IDs que Santiago registra (allowlist).
  Los demás reciben: «este bot es solo para el equipo, pídele a Santiago
  que te registre».
- Enseña **solo** las comisiones del reclutador (PCN $540/$600/$720/$840,
  NIDEC $900, CEDIS $500 fijo pagado los domingos, PIASA $500 fijo).
  Nunca las cifras de lo que recibe Santiago.
- Las rutas y los puntos de reclutamiento **no están en las páginas
  de /vacantes ni en la capacitación ni en las respuestas libres de la
  IA**: las rutas se contestan solo como respuesta directa a una
  pregunta de ruta, con los datos verificados de `routes.py` (CEDIS:
  croquis de 22 rutas; NIDEC: Tréboles y Santa Elena; PCN: solo
  municipios con transporte; PIASA: 4 rutas del croquis de octubre
  2026). Si el dato no está verificado, el bot dice que se confirma
  con Santiago. Excepción: solo en la ficha de CEDIS el bot sugiere el
  punto más cercano según la colonia (con su hora de cita y su
  recorrido) y anota si hay una ruta diaria verificada cerca; si el
  punto queda lejos, lo marca y el reclutador lo confirma con el
  candidato. Los puntos y las paradas viven solo en `points.py` (tabla
  verificada del flyer y del croquis) y en `routes.py`, y nunca se
  listan en otro lado. Solo el punto de reunión para entrevistas de
  PCN, NIDEC y PIASA (AutoZone del centro de Apodaca) aparece en la
  capacitación, en la ficha y en las páginas de esas empresas.
- El requisito de experiencia de NIDEC y su criterio de pago están
  **sin confirmar** en la guía: el bot siempre dice que se confirman con
  el coordinador, nunca inventa. Lo mismo para los documentos de
  entrevista de PIASA.
- Entrevistas PCN, NIDEC y PIASA: lunes a jueves, 9:00 y 10:00 a. m.,
  AutoZone del centro de Apodaca. El candidato nunca va directo a la
  planta. CEDIS: el punto se sugiere en la ficha según la colonia; si
  no se reconoce, se confirma con Santiago.
- PCN: la nómina del trabajador se confirma con el coordinador (Santiago
  dijo "déjalo así": no va banco ni día de pago en la página de PCN).
- El nombre del bot es configurable (`BOT_DISPLAY_NAME`): Santiago elige
  el nombre final después; el bot no usa el nombre del bot anterior.
- La memoria solo guarda lo que el reclutador realmente hizo o dijo:
  avance de capacitación, fichas enviadas y borradores. Nunca inventa
  datos ni promete un pago: el dinero de /avance es un estimado por
  candidato válido (2 días).

## Puesta en marcha (Santiago, desde el teléfono)

### 1. Crea el bot en Telegram (2 minutos)
1. En Telegram busca **@BotFather** y mándale `/newbot`.
2. Nombre: el que elijas (por ejemplo "Asistente Grupo Master RH").
3. Usuario: algo como `grupo_master_rh_bot` (debe terminar en `bot`).
4. BotFather te da un **token**. Guárdalo, no lo pegues en ningún chat:
   se pasa por el formulario seguro de Muse cuando te lo pida.

### 2. Tu ID de Telegram
1. En Telegram busca **@userinfobot** y mándale cualquier mensaje: te
   responde con tu ID numérico.
2. Ese número es `SANTIAGO_TELEGRAM_ID`.

### 3. Clave de FableAI (para las respuestas de la IA)
La clave que usa Muse **no** se puede copiar al bot: está guardada en el
almacén seguro de Muse y solo funciona desde ahí. El bot necesita su
propia clave como variable de entorno:
- Opción A: crea una clave nueva en el panel de FableAI
  (API Keys) y pásala por el formulario seguro de Muse.
- Opción B: si guardaste la clave actual en algún lado, pásala por el
  mismo formulario seguro. Nunca la pegues en el chat.

### 4. Despliegue en Render (gratis)
1. Sube esta carpeta a un repositorio de GitHub (o usa el deploy manual).
2. En Render: **New → Web Service**, conecta el repo.
3. Render detecta `render.yaml`: plan Free, `pip install -r requirements.txt`,
   arranque `python bot.py`.
4. En **Environment** agrega las variables (ver tabla abajo).
5. Render asigna una URL pública (`RENDER_EXTERNAL_URL`): el bot la usa
   para el webhook. No hay que configurar nada más.

### 5. Registra a tus reclutadores
1. Cada reclutador te pasa su ID: le piden al bot `/miid` (o a
   @userinfobot) y te lo mandan por WhatsApp.
2. Tú le escribes al bot: `/registrar <id> <nombre>`.
   Ejemplo: `/registrar 123456789 Maribel Guerrero Reyes`
3. El reclutador abre el bot, escribe **/registrarme** y deja nombre,
   cuenta o CLABE y ciudad. Tú recibes el aviso con los 3 datos.

### 6. El grupo de Telegram
1. Crea el grupo en Telegram con tus reclutadores.
2. Agrega al bot al grupo (debe ser administrador solo si quieres que
   lea mensajes; no es necesario: responde a comandos y menciones).
3. En el grupo el bot solo contesta a `/capacitacion`, `/vacantes`,
   `/ficha`, `/registrarme`, `/ayuda` y cuando lo mencionan con @.

## Variables de entorno

| Variable | Obligatoria | Descripción |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | sí | Token de @BotFather |
| `FABLEAI_API_KEY` | sí | Clave de FableAI (empieza con `sk-ant-fai-`) |
| `SANTIAGO_TELEGRAM_ID` | sí | Tu ID numérico de Telegram |
| `BOT_DISPLAY_NAME` | no | Nombre que muestra el bot (def: "Asistente Grupo Master RH") |
| `RUN_MODE` | no | `webhook` (Render) o `polling` (pruebas locales) |
| `PORT` | no | Puerto del webhook (Render lo pone solo) |
| `FABLEAI_MODEL` | no | Def: `claude-sonnet-5-5` |
| `SUPABASE_URL` | no | URL del proyecto Supabase (memoria persistente) |
| `SUPABASE_SERVICE_KEY` | no | Clave `service_role` de Supabase (secreta) |
| `RESUMEN_HOUR` | no | Hora (Ciudad de México) del resumen nocturno automático para Santiago (def: 21) |
| `RENDER_EXTERNAL_URL` | sí en webhook | La pone Render sola |

## Comandos del bot

| Comando | Quién | Qué hace |
|---|---|---|
| `/start` | todos | Menú principal (o aviso de no registrado) |
| `/capacitacion` | registrado | Inducción en 12 pasos con botones |
| `/vacantes` | registrado | Las 9 empresas por agencia, tarjeta corta con botón Hacer ficha |
| `/ficha` | registrado | Ficha de candidato en 10 preguntas |
| `/avance` | registrado | Tu capacitación, tus fichas y cuánto llevas ganado |
| `/registrarme` | registrado | Registro para nómina (3 datos) |
| `/miid` | cualquiera | Muestra tu ID de Telegram |
| `/registrar <id> [nombre]` | solo Santiago | Da acceso a un reclutador |
| `/resumen` | solo Santiago | Resumen del día (fichas, capacitación, borradores, estimado de la semana); también se manda solo cada noche a las 21:00 CDMX |
| `/fichashoy` | solo Santiago | Fichas enviadas hoy agrupadas por empresa 🏭 |
| `/diagnostico` | solo Santiago | Estado de Supabase sin secretos: tipo de clave, lectura y escritura 🩺 |
| `/ayuda` | registrado | Qué hace el bot + ejemplos de preguntas |
| `/cancelar` | en conversación | Cancela lo que estés haciendo |

En el chat privado siempre hay un **teclado de botones** abajo, simple
y en este orden: 🏭 Vacantes, 📋 Nueva ficha, 🤔 ¿Qué empresa le
ofrezco?, 📊 Mi avance, ❓ Ayuda y 🎓 Capacitación (Santiago ve además
📊 Resumen del día y 🏭 Fichas de hoy): no hace falta acordarse de
ningún comando. También se puede escribir normal: "quiero hacer una
ficha", "quiero capacitarme", "qué vacantes hay", "cuánto llevo
ganado" o "ayuda" arrancan el flujo. Las preguntas de verdad
("¿cuánto pagan en CEDIS?", "¿hay ruta en Apodaca?") las contesta el
bot como siempre, no se secuestran. Tocar un botón a mitad de una
ficha o un registro cambia de flujo; escribir un dato a mitad de
ficha sigue guardándose como dato. Al terminar cada flujo el bot
pregunta "¿Qué más necesitas?" con el teclado. En los grupos no hay
teclado y el bot sigue igual de callado (solo comandos y menciones).

## Archivos

```
bot.py            Entrada: webhook (Render) o polling (local);
                  en webhook sirve POST /<token> y GET /health
config.py         Variables de entorno
handlers.py       Menú, registro, capacitación, fichas, Q&A, admin, grupos
ai.py             Cliente FableAI (claude-sonnet-5-5)
texts.py          Capacitación (12 pasos) + páginas por empresa + base de
                  conocimiento (solo cifras del reclutador, sin rutas/puntos)
points.py         Tabla de puntos CEDIS + notas de ruta diaria verificada,
                  solo para la sugerencia automática de la ficha
routes.py         Rutas verificadas de las 4 empresas (CEDIS, NIDEC, PCN,
                  PIASA) + respuestas de ruta para el Q&A; nunca se
                  listan en páginas ni en la capacitación
validation.py     Validadores y formato de ficha
memory.py         Memoria: borrador de ficha, avance, fichas y dinero
                  estimado del reclutador (solo cifras del reclutador)
store.py          Almacenamiento: JSON local o Supabase (según variables),
                  con respaldo a JSON local si Supabase falla; diagnóstico
                  seguro de la clave (service_role vs anon, sin valores)
persistence.py    Persistencia PTB sobre store/meta: conversaciones y
                  user_data sobreviven reinicios de Render
supabase_schema.sql  Tablas de Supabase para la memoria (5 tablas)
data/             registered.json (allowlist), recruiters.json, fichas.json,
                  drafts.json (borradores de ficha), meta.json (valores
                  meta, p. ej. fecha del último resumen nocturno)
tests/            test_bot.py (validadores y seguridad de contenido),
                  test_flows.py (flujos completos simulados)
render.yaml       Servicio web gratis de Render
requirements.txt  python-telegram-bot[webhooks], httpx
```

## Pruebas locales

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python tests/test_bot.py      # validadores + contenido seguro
python tests/test_flows.py    # registro, capacitación y ficha simulados
TELEGRAM_BOT_TOKEN=x FABLEAI_API_KEY=x SANTIAGO_TELEGRAM_ID=1 \
  RUN_MODE=polling python bot.py   # prueba con Telegram real
```

## Notas y pendientes

- Sin Supabase, los datos en `data/*.json` viven en el disco de Render:
  en el plan gratis el disco es efímero y se reinicia con cada
  redespliegue. Con Supabase (ver "Memoria persistente" arriba) los
  datos sobreviven: es lo recomendado.
- PIASA: su punto y horario de entrevista son los mismos que NIDEC
  (AutoZone, lun-jue 9:00 y 10:00 a. m.), confirmados por Santiago; van
  en la capacitación, en la ficha y en su página de /vacantes.
  Los documentos para la entrevista de PIASA siguen pendientes de
  confirmar.
- `GET /health` responde 200 `ok`: sirve para el ping de UptimeRobot
  que mantiene despierto el servicio gratis de Render (se duerme a los
  15 minutos sin tráfico). Ese mismo ping es el reloj del resumen
  nocturno: entre las 21:00 y las 21:30 (hora de Ciudad de México, se
  cambia con `RESUMEN_HOUR`) el bot le manda el resumen del día a
  Santiago, una sola vez (la fecha queda guardada en `meta` para no
  repetirlo aunque se reinicie el servicio). La ventana es de 30
  minutos porque el ping de UptimeRobot es cada 5 minutos y con una
  ventana de 5 minutos podía no caer nunca dentro de ella.
- El bot no contesta a desconocidos ni a candidatos. Si un reclutador
  cambia de teléfono, su ID de Telegram no cambia: sigue registrado.
- Si FableAI se queda sin crédito, las preguntas libres fallan con aviso;
  la capacitación, el registro y las fichas siguen funcionando.
```

## Verificación final

```bash
python -m py_compile bot.py config.py store.py validation.py texts.py ai.py handlers.py points.py routes.py memory.py
python tests/test_bot.py
python tests/test_flows.py
```
