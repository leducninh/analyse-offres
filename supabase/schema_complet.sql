-- supabase/schema_complet.sql — Crée TOUTE la base de l'appli sur un projet Supabase vide.
-- À coller dans Supabase → SQL Editor → New query, puis « Run ». Peut être relancé sans risque
-- (rien n'est supprimé, seuls les éléments manquants sont créés).
--
-- Sécurité : RLS activé sans policy et droits publics retirés. Le navigateur n'a aucun accès
-- direct ; seule la passerelle serveur /api/db (clé secrète SUPABASE_SECRET_KEY) lit et écrit.

-- ── Offres (packs MEA) ───────────────────────────────────────────────────────
create table if not exists public.analyse_offres (
  id text primary key,
  code text not null,
  label text not null default '',
  produits jsonb not null default '[]'::jsonb,
  code_interne text,
  created_at timestamptz not null default now()
);
create index if not exists analyse_offres_created_at on public.analyse_offres (created_at);

-- ── Analyse des campagnes ────────────────────────────────────────────────────
create table if not exists public.campagnes (
  id text primary key,
  nom text not null,
  offres jsonb not null default '[]'::jsonb,
  produits jsonb not null default '[]'::jsonb,
  notes jsonb not null default '[]'::jsonb,
  date_debut date,
  date_fin date,
  created_at timestamptz not null default now(),
  deleted_at timestamptz
);
alter table public.campagnes add column if not exists date_debut date;
alter table public.campagnes add column if not exists date_fin date;
create index if not exists campagnes_created_at on public.campagnes (created_at);

-- ── Créer une campagne (paliers, articles… sérialisés dans data) ────────────
create table if not exists public.campagnes_creees (
  id text primary key,
  nom text not null,
  date_debut date,
  date_fin date,
  periode_debut date,
  periode_fin date,
  data jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  deleted_at timestamptz
);
create index if not exists campagnes_creees_created_at on public.campagnes_creees (created_at);

-- ── Projets kits ─────────────────────────────────────────────────────────────
create table if not exists public.projets_kits (
  id text primary key,
  user_login text,
  nom text not null,
  ref_finale text,
  qty_kits numeric not null default 0,
  composants jsonb not null default '[]'::jsonb,
  photo text,
  date_lancement date,
  date_esat date,
  notes text,
  status text not null default 'planning',
  created_at timestamptz not null default now()
);
create index if not exists projets_kits_created_at on public.projets_kits (created_at desc);

-- ── Planning / logistique ────────────────────────────────────────────────────
create table if not exists public.planning_produits (
  ref text primary key,
  material_text text not null default '',
  material_id text,
  product_range text not null default '',
  package_size text not null default '',
  content text not null default '',
  tray_quantity numeric not null default 0,
  conso_moyenne numeric not null default 0,
  actif boolean not null default true
);

create table if not exists public.planning_quantites (
  id uuid primary key default gen_random_uuid(),
  ref text not null,
  mois text not null,              -- format AAAA-MM
  quantite numeric not null default 0,
  unique (ref, mois)
);

create table if not exists public.planning_historique (
  id uuid primary key default gen_random_uuid(),
  ref text not null,
  produit_label text,
  mois text not null,
  ancienne_qte numeric,
  nouvelle_qte numeric not null,
  variation numeric generated always as (nouvelle_qte - coalesce(ancienne_qte, 0)) stored,
  raison text,
  modifie_par text not null default 'Utilisateur',
  modifie_le timestamptz not null default now()
);
create index if not exists planning_historique_modifie_le on public.planning_historique (modifie_le desc);

-- ── Paramètres partagés (clients exclus…) ────────────────────────────────────
create table if not exists public.parametres_app (
  cle text primary key,
  valeur jsonb not null,
  updated_at timestamptz not null default now()
);
insert into public.parametres_app (cle, valeur) values ('clients_exclus', '["Réservation"]'::jsonb)
  on conflict (cle) do nothing;

-- ── Journal des modifications (admins) ───────────────────────────────────────
create table if not exists public.journal_modifications (
  id bigint generated always as identity primary key,
  cree_le timestamptz not null default now(),
  uid integer, utilisateur text, login text,
  table_cible text not null, action text not null,
  objet_id text, objet_nom text,
  avant jsonb, apres jsonb
);
create index if not exists journal_modifications_cree_le on public.journal_modifications (cree_le desc);
create index if not exists journal_modifications_login on public.journal_modifications (login);

-- ── Sécurité : RLS sans policy, accès réservé à la clé secrète (serveur) ────
do $$
declare t text;
begin
  foreach t in array array[
    'analyse_offres', 'campagnes', 'campagnes_creees', 'projets_kits',
    'planning_produits', 'planning_quantites', 'planning_historique',
    'parametres_app', 'journal_modifications'
  ] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('revoke all on table public.%I from anon, authenticated', t);
    execute format('grant all on table public.%I to service_role', t);
  end loop;
end $$;
grant usage, select on all sequences in schema public to service_role;

-- Recharge le cache de l'API Supabase (sinon « Could not find the table … in the schema cache »).
notify pgrst, 'reload schema';
