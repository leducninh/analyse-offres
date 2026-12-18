// lib/runtime.ts — Mode d'exécution de l'appli.
//  - « web »  : appli Next.js autonome (Vercel), données Supabase via /api/db, Odoo via le proxy.
//  - « odoo » : appli embarquée dans le module Odoo « wala_analyse_MEA » (build statique) :
//               session Odoo du navigateur, appels Odoo directs (même origine), données dans
//               les modèles du module via /analyse_offres/db, exports Excel générés dans le navigateur.
// Le mode est figé au build (NEXT_PUBLIC_MODE=odoo, voir « npm run build:odoo »).

export const MODE_ODOO = process.env.NEXT_PUBLIC_MODE === "odoo";

/** Préfixe des fichiers statiques (logo, images) : vide en web, chemin du module en mode Odoo. */
export const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH || "";
export const asset = (p: string) => `${BASE_PATH}${p}`;

/** Passerelle de données (même contrat que PostgREST/Supabase dans les deux modes). */
export const DB_BASE = MODE_ODOO ? "/analyse_offres/db" : "/api/db";

/** Gabarit Excel « Proposition » (mode Odoo : servi aux seuls utilisateurs connectés). */
export const TEMPLATE_URL = "/analyse_offres/template/proposition";
