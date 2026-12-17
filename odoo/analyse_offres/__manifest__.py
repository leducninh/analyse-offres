# -*- coding: utf-8 -*-
{
    "name": "Analyse offres (Dr. Hauschka)",
    "summary": "Analyse des campagnes MEA, création de campagnes, aperçu offre, projets kits et planning",
    "description": """
Reprise dans Odoo de l'appli web « analyse-offres » :

* Analyse des campagnes MEA (CA / marge réelle depuis les commandes, dédoublonnée) ;
* Créer une campagne (paliers, articles, reco des quantités selon la conso N-1, kits, OPCA, PLV) ;
* Aperçu offre (simulateur CA / marge sur les 7 typologies client) ;
* Projets kits, planning logistique, journal des modifications, exports Excel.

Les données de l'appli (anciennes tables Supabase) sont stockées dans les modèles de ce module.
Les données Odoo (commandes, produits, stock…) sont lues directement, avec les droits de l'utilisateur.
""",
    "version": "19.0.1.6.0",
    "category": "Sales",
    "author": "Dr. Hauschka France",
    "license": "LGPL-3",
    "depends": ["sale_management", "stock", "account"],
    "data": [
        "security/analyse_offres_security.xml",
        "security/ir.model.access.csv",
        "data/parametres_data.xml",
        "wizard/import_supabase_views.xml",
        "views/analyse_offres_views.xml",
        "views/menus.xml",
    ],
    "installable": True,
    "application": True,
}
