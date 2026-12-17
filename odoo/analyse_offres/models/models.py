# -*- coding: utf-8 -*-
"""Modèles de l'appli « Analyse offres ».

Chaque modèle reprend une table de l'ancienne base Supabase, avec les mêmes noms de colonnes
(seule la colonne « id » texte de l'appli devient « app_id », « id » étant réservé par Odoo).
L'interface (static/app) y accède par le contrôleur /analyse_offres/db, qui parle le même
« langage » que Supabase : l'appli n'a donc pas eu à changer.
"""
import json
import uuid

from odoo import api, fields, models


def _uuid():
    return str(uuid.uuid4())


def _short_id():
    # Même format que genId() côté appli (8 caractères base 36).
    return uuid.uuid4().hex[:8]


class AnalyseOffre(models.Model):
    _name = "analyse.offre"
    _description = "Offre (pack MEA)"
    _order = "created_at, id"
    _rec_name = "code"

    app_id = fields.Char("Identifiant appli", required=True, index=True, default=lambda self: _short_id(), copy=False)
    code = fields.Char("Code du pack", required=True)
    label = fields.Char("Libellé", default="")
    produits = fields.Json("Produits (codes article)", default=list)
    code_interne = fields.Char("Note interne")
    created_at = fields.Datetime("Créé le", default=fields.Datetime.now, index=True)

    _app_id_uniq = models.Constraint("unique(app_id)", "Identifiant d'offre déjà utilisé.")


class AnalyseCampagne(models.Model):
    _name = "analyse.campagne"
    _description = "Campagne analysée"
    _order = "created_at, id"
    _rec_name = "nom"

    app_id = fields.Char("Identifiant appli", required=True, index=True, default=lambda self: _short_id(), copy=False)
    nom = fields.Char("Nom", required=True)
    offres = fields.Json("Codes d'offres", default=list)
    produits = fields.Json("Articles seuls", default=list)
    notes = fields.Json("Notes internes", default=list)
    date_debut = fields.Date("Début de période")
    date_fin = fields.Date("Fin de période")
    created_at = fields.Datetime("Créé le", default=fields.Datetime.now, index=True)
    deleted_at = fields.Datetime("Mis à la corbeille le")

    _app_id_uniq = models.Constraint("unique(app_id)", "Identifiant de campagne déjà utilisé.")


class AnalyseCampagneCreee(models.Model):
    _name = "analyse.campagne.creee"
    _description = "Campagne créée (paliers, articles…)"
    _order = "created_at, id"
    _rec_name = "nom"

    app_id = fields.Char("Identifiant appli", required=True, index=True, default=lambda self: _short_id(), copy=False)
    nom = fields.Char("Nom", required=True)
    date_debut = fields.Date("Début de campagne")
    date_fin = fields.Date("Fin de campagne")
    periode_debut = fields.Date("Début période N-1")
    periode_fin = fields.Date("Fin période N-1")
    data = fields.Json("Contenu (paliers, articles, GC, matériel…)", default=dict)
    created_at = fields.Datetime("Créé le", default=fields.Datetime.now, index=True)
    deleted_at = fields.Datetime("Mis à la corbeille le")

    _app_id_uniq = models.Constraint("unique(app_id)", "Identifiant de campagne déjà utilisé.")


class AnalyseProjetKit(models.Model):
    _name = "analyse.projet.kit"
    _description = "Projet kit"
    _order = "created_at desc, id desc"
    _rec_name = "nom"

    app_id = fields.Char("Identifiant appli", required=True, index=True, default=lambda self: _short_id(), copy=False)
    user_login = fields.Char("Créé par (login)")
    nom = fields.Char("Nom", required=True)
    ref_finale = fields.Char("Référence finale")
    qty_kits = fields.Float("Nombre de kits", default=0)
    composants = fields.Json("Composants", default=list)
    photo = fields.Text("Photo (data URL)")
    date_lancement = fields.Date("Date de lancement")
    date_esat = fields.Date("Date d'envoi ESAT")
    notes = fields.Text("Notes")
    status = fields.Char("Statut", required=True, default="planning")
    created_at = fields.Datetime("Créé le", default=fields.Datetime.now, index=True)

    _app_id_uniq = models.Constraint("unique(app_id)", "Identifiant de projet déjà utilisé.")


class AnalysePlanningProduit(models.Model):
    _name = "analyse.planning.produit"
    _description = "Planning : produit"
    _order = "product_range, material_text, id"
    _rec_name = "material_text"

    ref = fields.Char("Référence", required=True, index=True)
    material_text = fields.Char("Libellé", required=True, default="")
    material_id = fields.Char("N° article")
    product_range = fields.Char("Gamme", required=True, default="")
    package_size = fields.Char("Conditionnement", required=True, default="")
    content = fields.Char("Contenance", required=True, default="")
    tray_quantity = fields.Float("Qté par plateau", default=0)
    conso_moyenne = fields.Float("Conso moyenne", default=0)
    actif = fields.Boolean("Actif", default=True)

    _ref_uniq = models.Constraint("unique(ref)", "Cette référence existe déjà dans le planning.")


class AnalysePlanningQuantite(models.Model):
    _name = "analyse.planning.quantite"
    _description = "Planning : quantité mensuelle"
    _order = "mois, ref, id"
    _rec_name = "ref"

    app_id = fields.Char("Identifiant appli", required=True, index=True, default=lambda self: _uuid(), copy=False)
    ref = fields.Char("Référence", required=True, index=True)
    mois = fields.Char("Mois (AAAA-MM)", required=True, index=True)
    quantite = fields.Float("Quantité", default=0)

    _ref_mois_uniq = models.Constraint("unique(ref, mois)", "Une seule quantité par référence et par mois.")
    _app_id_uniq = models.Constraint("unique(app_id)", "Identifiant déjà utilisé.")


class AnalysePlanningHistorique(models.Model):
    _name = "analyse.planning.historique"
    _description = "Planning : historique des modifications"
    _order = "modifie_le desc, id desc"
    _rec_name = "produit_label"

    app_id = fields.Char("Identifiant appli", required=True, index=True, default=lambda self: _uuid(), copy=False)
    ref = fields.Char("Référence", required=True)
    produit_label = fields.Char("Produit")
    mois = fields.Char("Mois", required=True)
    ancienne_qte = fields.Float("Ancienne quantité")
    nouvelle_qte = fields.Float("Nouvelle quantité", required=True, default=0)
    variation = fields.Float("Variation", compute="_compute_variation", store=True)
    raison = fields.Char("Raison")
    modifie_par = fields.Char("Modifié par", required=True, default=lambda self: self.env.user.name or "Utilisateur")
    modifie_le = fields.Datetime("Modifié le", required=True, default=fields.Datetime.now, index=True)

    @api.depends("ancienne_qte", "nouvelle_qte")
    def _compute_variation(self):
        for rec in self:
            rec.variation = (rec.nouvelle_qte or 0) - (rec.ancienne_qte or 0)


class AnalyseParametre(models.Model):
    _name = "analyse.parametre"
    _description = "Paramètre partagé de l'appli"
    _order = "cle"
    _rec_name = "cle"

    cle = fields.Char("Clé", required=True, index=True)
    valeur = fields.Json("Valeur", required=True)
    updated_at = fields.Datetime("Mis à jour le", default=fields.Datetime.now)

    _cle_uniq = models.Constraint("unique(cle)", "Ce paramètre existe déjà.")


class AnalyseJournal(models.Model):
    _name = "analyse.journal"
    _description = "Journal des modifications de l'appli"
    _order = "cree_le desc, id desc"
    _rec_name = "objet_nom"

    cree_le = fields.Datetime("Date", required=True, default=fields.Datetime.now, index=True)
    uid_odoo = fields.Integer("UID Odoo")
    utilisateur = fields.Char("Utilisateur")
    login = fields.Char("Login", index=True)
    table_cible = fields.Char("Table", required=True)
    action = fields.Char("Action", required=True)
    objet_id = fields.Char("Identifiant de l'objet")
    objet_nom = fields.Char("Objet")
    avant = fields.Json("Avant")
    apres = fields.Json("Après")
    avant_texte = fields.Text("Avant (détail)", compute="_compute_textes")
    apres_texte = fields.Text("Après (détail)", compute="_compute_textes")

    def _compute_textes(self):
        def fmt(v):
            return json.dumps(v, ensure_ascii=False, indent=2) if v not in (False, None) else ""
        for rec in self:
            rec.avant_texte = fmt(rec.avant)
            rec.apres_texte = fmt(rec.apres)
