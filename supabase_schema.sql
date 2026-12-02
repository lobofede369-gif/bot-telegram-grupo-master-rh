-- Esquema de Supabase para la memoria del bot de Grupo Master RH.
--
-- CÓMO USARLO (una sola vez):
--   1. Crea un proyecto gratis en https://supabase.com (Free tier).
--   2. En el panel del proyecto: SQL Editor -> New query -> pega este
--      archivo completo -> Run. (Crea las 5 tablas.)
--   3. En Render (servicio bot-telegram-grupo-master-rh -> Environment):
--        SUPABASE_URL = https://<tu-proyecto>.supabase.co
--        SUPABASE_SERVICE_KEY = la "service_role" key (Settings -> API
--        -> service_role, secreta: nunca en el código ni en el cliente).
--      Sin esas dos variables el bot sigue con JSON local (sin memoria
--      persistente entre redeploys); con ellas, usa Supabase y el JSON
--      queda solo como respaldo si Supabase falla.
--
-- NOTA DE SEGURIDAD: se usa la service_role key SOLO en el servidor
-- (Render). Row Level Security queda activado y sin políticas públicas:
-- nadie puede leer estas tablas desde fuera; solo el backend con la
-- service_role key.

create table if not exists registered (
    user_id text primary key,
    nombre text not null default '',
    username text not null default '',
    registrado_en date
);
comment on table registered is
    'Allowlist: IDs de Telegram que pueden usar el bot.';

create table if not exists recruiters (
    user_id text primary key,
    nombre text not null default '',
    cuenta text not null default '',
    ciudad text not null default '',
    username text not null default '',
    registrado_en date,
    training_step integer not null default 0,
    capacitacion text,
    capacitacion_en date
);
comment on table recruiters is
    'Registro de nómina + avance de capacitación (training_step 0-11, 12 = completa).';

create table if not exists fichas (
    id bigint generated always as identity primary key,
    telegram_id text not null,
    fecha text,
    nombre text,
    edad text,
    telefono text,
    colonia text,
    punto text,
    hora text,
    empresa text,
    puesto text,
    reclutador text,
    lider text,
    enviado_en timestamptz
);
comment on table fichas is
    'Fichas enviadas a Santiago (historial por reclutador).';

create table if not exists ficha_drafts (
    telegram_id text primary key,
    draft jsonb not null default '{}'::jsonb,
    updated_at timestamptz not null default now()
);
comment on table ficha_drafts is
    'Borrador de la ficha en curso por reclutador (se borra al enviarse).';

create table if not exists meta (
    clave text primary key,
    valor text not null default ''
);
comment on table meta is
    'Valores meta del bot (p. ej. resumen_enviado = fecha del último resumen nocturno).';

-- Índices para el historial y el dinero estimado por reclutador.
create index if not exists fichas_telegram_id_idx
    on fichas (telegram_id);
create index if not exists fichas_enviado_en_idx
    on fichas (enviado_en);

-- RLS activado sin políticas públicas: solo la service_role key
-- (backend en Render) puede leer/escribir.
alter table registered enable row level security;
alter table recruiters enable row level security;
alter table fichas enable row level security;
alter table ficha_drafts enable row level security;
alter table meta enable row level security;
