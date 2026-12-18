# -*- coding: utf-8 -*-
"""Import ponctuel des données de l'ancienne appli (base Supabase) dans les modèles du module.

Relançable sans risque : chaque ligne est retrouvée par sa clé (id, ref, cle…) puis mise à jour,
sinon créée. Rien n'est supprimé, ni dans Supabase ni dans Odoo.
"""
import requests

from odoo import fields, models
from odoo.exceptions import UserError

from ..models import tables

PAGE = 1000
# Ordre d'import (les tables sont indépendantes ; le journal en dernier).
ORDRE = ["parametres_app", "analyse_offres", "campagnes", "campagnes_creees", "projets_kits",
         "planning_produits", "planning_quantites", "planning_historique"]


class AnalyseImportSupabase(models.TransientModel):
    _name = "analyse.import.supabase"
    _description = "Import des données Supabase de l'appli Analyse offres"

    supabase_url = fields.Char("URL du projet Supabase", required=True,
                               help="Ex. https://abcdefgh.supabase.co (Supabase → Project Settings → API).")
    cle_secrete = fields.Char("Clé secrète (service_role / secret)", required=True,
                              help="Utilisée une seule fois pour lire les données, elle n'est pas conservée.")
    inclure_journal = fields.Boolean("Importer aussi le journal des modifications", default=True)
    resultat = fields.Text("Résultat", readonly=True)

    def _lire_table(self, base, entetes, table):
        lignes, debut = [], 0
        while True:
            r = requests.get(f"{base}/rest/v1/{table}", params={"select": "*"},
                             headers=dict(entetes, Range=f"{debut}-{debut + PAGE - 1}"), timeout=60)
            if r.status_code == 404:
                return None  # table absente de cette base
            if r.status_code >= 400:
                raise UserError(f"Lecture de « {table} » impossible ({r.status_code}) : {r.text[:300]}")
            lot = r.json()
            lignes += lot
            if len(lot) < PAGE:
                return lignes
            debut += PAGE

    @staticmethod
    def _libelle(table, row):
        nom = next((row.get(k) for k in ("nom", "label", "material_text", "ref", "cle", "code") if row.get(k)), None)
        noms = {"campagnes": "Analyse des campagnes", "campagnes_creees": "Créer une campagne",
                "analyse_offres": "Offres", "projets_kits": "Projets kits",
                "planning_produits": "Planning (produit)", "planning_quantites": "Planning (quantité)",
                "planning_historique": "Planning (historique)", "parametres_app": "Paramètres"}
        return f"{noms.get(table, table)} « {nom or row.get('id') or '?'} »"

    def action_importer(self):
        self.ensure_one()
        base = (self.supabase_url or "").strip().rstrip("/")
        if not base.startswith("https://"):
            raise UserError("L'URL Supabase doit commencer par https://")
        cle = (self.cle_secrete or "").strip()
        entetes = {"apikey": cle, "Authorization": f"Bearer {cle}", "Accept": "application/json"}
        compte_rendu, anomalies = [], []
        for table in ORDRE:
            conf = tables.TABLES[table]
            lignes = self._lire_table(base, entetes, table)
            if lignes is None:
                compte_rendu.append(f"{table} : table absente, ignorée")
                continue
            ro = conf.get("readonly", set())
            propres = [{k: v for k, v in l.items() if k in conf["cols"] and k not in ro} for l in lignes]
            # Clé d'unicité : la clé de l'appli, sauf les quantités du planning (ref + mois).
            on_conflict = "ref,mois" if table == "planning_quantites" else None
            dates = [c for c, t in conf["cols"].items() if t in ("date", "datetime")]
            ok = 0
            for row in propres:
                for col in dates:
                    if row.get(col) in (None, ""):
                        continue
                    corrige, souci = tables.reparer_date(conf["cols"][col], row[col])
                    if souci:
                        anomalies.append(f"• {self._libelle(table, row)} — {col} = « {row[col]} » : {souci}")
                        row[col] = corrige
                try:
                    with self.env.cr.savepoint():
                        tables.ecrire(self.env, table, [row], on_conflict=on_conflict, fusion=True, journal=False)
                    ok += 1
                except Exception as e:  # une ligne en erreur ne bloque pas le reste de l'import
                    anomalies.append(f"• {self._libelle(table, row)} — non importée : {str(e)[:200]}")
            ligne_cr = f"{table} : {ok} ligne(s)"
            if ok < len(propres):
                ligne_cr += f" sur {len(propres)} ({len(propres) - ok} non importée(s), voir plus bas)"
            compte_rendu.append(ligne_cr)
        if self.inclure_journal:
            lignes = self._lire_table(base, entetes, "journal_modifications") or []
            J = self.env["analyse.journal"].sudo()
            deja = set(J.search([]).mapped(lambda r: (r.cree_le, r.table_cible, r.objet_id, r.action)))
            a_creer = []
            for l in lignes:
                cree_le, souci = tables.reparer_date("datetime", l.get("cree_le"))
                if souci:
                    etat = souci if cree_le else "illisible, ligne du journal ignorée"
                    anomalies.append(f"• Journal « {l.get('objet_nom') or l.get('objet_id') or '?'} » — cree_le = « {l.get('cree_le')} » : {etat}")
                if not cree_le:
                    continue
                quand = tables.vers_odoo("datetime", cree_le)
                if (quand, l.get("table_cible"), l.get("objet_id"), l.get("action")) in deja:
                    continue
                a_creer.append({
                    "cree_le": quand, "uid_odoo": l.get("uid") or 0, "utilisateur": l.get("utilisateur"),
                    "login": l.get("login"), "table_cible": l.get("table_cible") or "?", "action": l.get("action") or "?",
                    "objet_id": l.get("objet_id"), "objet_nom": l.get("objet_nom"),
                    "avant": l.get("avant"), "apres": l.get("apres"),
                })
            J.create(a_creer)
            compte_rendu.append(f"journal_modifications : {len(a_creer)} nouvelle(s) ligne(s)")
        if anomalies:
            compte_rendu += ["", f"À vérifier / corriger dans l'appli ({len(anomalies)}) :"] + anomalies
        else:
            compte_rendu += ["", "Aucune anomalie : toutes les données ont été reprises telles quelles."]
        self.write({"resultat": "\n".join(compte_rendu), "cle_secrete": "-"})
        return {
            "type": "ir.actions.act_window", "res_model": self._name, "res_id": self.id,
            "view_mode": "form", "target": "new",
        }
