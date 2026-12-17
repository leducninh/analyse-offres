# wala_analyse_MEA — module Odoo 19 « Analyse offres »

Reprise dans Odoo de l'appli web `analyse-offres` (Next.js). Mêmes écrans, mêmes calculs,
mêmes exports Excel :

- **Analyse des campagnes** (CA / marge réelle depuis les commandes, dédoublonnée, réassort,
  répartition par délégué, produit, client, statut) ;
- **Créer une campagne** (paliers, articles, reco des quantités selon la conso N-1, kits, OPCA,
  matériel, grands comptes) ;
- **Aperçu offre** (simulateur CA / marge sur les 7 typologies) ;
- **Projets kits**, synthèse logistique, **journal des modifications**, nouveautés par version.

## Comment c'est construit

| Appli web | Module Odoo |
|---|---|
| Connexion Odoo via `/api/odoo/proxy` | Session Odoo de l'utilisateur, appels directs à `/web/dataset/call_kw` (droits Odoo appliqués) |
| 9 tables Supabase via `/api/db` | 9 modèles Odoo (`analyse.*`) via `/analyse_offres/db/<table>` (même contrat que Supabase) |
| Exports Excel générés par le serveur Node | Exports générés dans le navigateur, avec le même code (`lib/exports`) et le même gabarit |
| Admins du journal : variable `JOURNAL_ADMINS` | Groupe **Analyse offres / Administrateur** |

L'interface est l'export statique de l'appli Next.js (`static/app`), servie à l'adresse
`/analyse-offres` aux seuls utilisateurs connectés du groupe **Analyse offres / Utilisateur**.

| Table Supabase | Modèle Odoo |
|---|---|
| analyse_offres | analyse.offre |
| campagnes | analyse.campagne |
| campagnes_creees | analyse.campagne.creee |
| projets_kits | analyse.projet.kit |
| planning_produits | analyse.planning.produit |
| planning_quantites | analyse.planning.quantite |
| planning_historique | analyse.planning.historique |
| parametres_app | analyse.parametre |
| journal_modifications | analyse.journal |

## Droits

- **Analyse offres / Utilisateur** : ouvre l'appli, lit et modifie ses données.
- **Analyse offres / Administrateur** : en plus, journal des modifications, fichier « debug »
  de l'analyse, import des données Supabase.

Les données Odoo (commandes, produits, stock, factures) sont lues **avec les droits de
l'utilisateur** : pour une analyse complète, il lui faut aussi *Ventes : Utilisateur – tous les
documents*, *Inventaire : Utilisateur* et l'accès en lecture aux factures.

Champs Odoo personnalisés utilisés (déjà présents sur la base Dr. Hauschka) :
`x_note_interne`, `x_studio_date_dexpdition_prvue`, `x_type_de_commande_id` (facultatif) sur
`sale.order` ; `x_statut_client_id`, `x_categorie_statistique_id`, `x_adherent_reseau_id` sur
`res.partner` ; `x_ppc` et le champ « Type de produit » sur `product.product`. Le module
`sale_margin` est facultatif (coût figé à la vente).

## Reprendre les données de l'appli web

Menu **Analyse offres → Administration → Importer depuis Supabase** : URL du projet Supabase +
clé secrète. Relançable sans risque (mise à jour des lignes existantes, rien n'est supprimé).

## Mettre à jour l'interface

L'interface se modifie dans le dépôt de l'appli (dossiers `app`, `components`, `lib`), puis :

```bash
npm ci
npm run build:odoo   # reconstruit odoo/wala_analyse_MEA/static/app
```

Committer `static/app`, monter la version dans `__manifest__.py`, puis mettre à jour le module.
