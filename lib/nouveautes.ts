// lib/nouveautes.ts — Nouveautés de l'appli, par version (affichées depuis la page de connexion).
// À chaque nouvelle version : ajouter une entrée EN TÊTE de liste et mettre le même numéro
// dans package.json (champ "version"), qui reste la source unique du numéro affiché.

export const APP_VERSION: string = process.env.NEXT_PUBLIC_APP_VERSION || "";

export interface Nouveaute {
  version: string;
  date: string;          // libellé lisible, ex. « Novembre 2026 »
  points: string[];
}

export const NOUVEAUTES: Nouveaute[] = [
  {
    version: "1.6.3", date: "Décembre 2026",
    points: [
      "Module Odoo : l'appli s'appelle METRIKA (nom dans Odoo, icône, en-tête et titre de l'onglet).",
    ],
  },
  {
    version: "1.6.2", date: "Décembre 2026",
    points: [
      "Module Odoo : le bouton « Déconnexion » est retiré de l'appli (la session est celle d'Odoo).",
      "Module Odoo : l'import Supabase corrige ou laisse vides les dates mal saisies et liste les données à vérifier.",
    ],
  },
  {
    version: "1.6.1", date: "Décembre 2026",
    points: [
      "Module Odoo : les administrateurs Odoo sont automatiquement administrateurs de l'appli.",
      "Module Odoo : bouton « Importer depuis Supabase » dans l'appli pour les administrateurs.",
    ],
  },
  {
    version: "1.6.0", date: "Décembre 2026",
    points: [
      "L'appli existe aussi en module Odoo 19 (« Analyse offres ») : elle s'ouvre depuis Odoo, sans nouvelle connexion.",
      "Dans Odoo, les données de l'appli sont enregistrées dans Odoo lui-même et l'accès se règle par les groupes « Analyse offres ».",
    ],
  },
  {
    version: "1.5.0", date: "Novembre 2026",
    points: [
      "Analyse des campagnes : la date de commande (DC) et le CA facturé apparaissent dans le détail des commandes.",
      "Recherche d'une mise en avant par code de pack ou par code article.",
      "Les mises en avant archivées dans Odoo se retrouvent et s'ouvrent avec tous leurs produits.",
      "Nouveau bloc « Matériel » (PLV, testeurs…) : la marge est affichée avec et sans ce matériel.",
      "Les coûts d'achat sont relus dans Odoo à l'ouverture d'une campagne et à l'export, pour des marges toujours à jour.",
    ],
  },
  {
    version: "1.4.0", date: "Octobre 2026",
    points: [
      "Les commandes de réassort sont prises en compte dans l'analyse des campagnes (avec la part « dont réassort »).",
      "Graphiques de l'analyse plus lisibles et résultats sur toute la largeur de l'écran.",
      "Type de produit visible dans la synthèse et le détail logistique.",
      "La liste des clients exclus de l'analyse est désormais commune à toute l'équipe.",
      "Correction : CA total de l'analyse surestimé quand plusieurs offres partageaient un même produit.",
      "Correction : offres en double lorsqu'elles avaient le même code de pack.",
    ],
  },
  {
    version: "1.3.0", date: "Fin septembre 2026",
    points: [
      "Projets Kits : composants saisis à la main avec leur prix d'achat, et besoin logistique anticipé à M-2.",
      "Achats par mois dans la synthèse et le détail logistique.",
      "Analyse des campagnes : choix de la période d'analyse, clients exclus (par défaut « Réservation »), marge par produit et nombre d'unités vendues.",
      "Export de plusieurs campagnes d'un coup, à partir d'une sélection.",
      "Synthèse logistique détaillée par campagne et par offre.",
      "Nouveau logo Dr. Hauschka et animation de chargement.",
    ],
  },
  {
    version: "1.2.0", date: "Mi-septembre 2026",
    points: [
      "Marge en euros et en pourcentage dans l'analyse des campagnes.",
      "Case « offre produit contre achat » sur un palier (seuil d'achat et estimation N-1).",
      "Export Excel sans limite de paliers : les blocs sont ajoutés automatiquement.",
      "Accès aux données renforcé : plus aucune clé de base de données dans le navigateur.",
    ],
  },
  {
    version: "1.1.0", date: "Début septembre 2026",
    points: [
      "Bouton « Dupliquer » pour repartir d'une campagne sauvegardée.",
      "Aperçu offre : export annuel filtrable par année.",
    ],
  },
];
