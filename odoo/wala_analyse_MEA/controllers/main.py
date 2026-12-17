# -*- coding: utf-8 -*-
import json
import logging

from odoo import http
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.http import request
from odoo.tools import file_open

from ..models import tables

_logger = logging.getLogger(__name__)
GROUPE_USER = "wala_analyse_MEA.group_analyse_offres_user"
GROUPE_ADMIN = "wala_analyse_MEA.group_analyse_offres_admin"


def _json(data, status=200):
    return request.make_response(
        json.dumps(data, ensure_ascii=False, default=str),
        headers=[("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store")],
        status=status,
    )


def _erreur(message, status):
    return _json({"error": message, "message": message}, status)


class AnalyseOffresController(http.Controller):

    # ── Page de l'appli ──────────────────────────────────────────────────────
    @http.route(["/analyse-offres", "/analyse-offres/"], type="http", auth="user", methods=["GET"])
    def page(self, **kw):
        if not request.env.user.has_group(GROUPE_USER):
            return request.make_response(
                "<h3 style='font-family:sans-serif'>Accès refusé : demandez à un administrateur "
                "le groupe « Analyse offres / Utilisateur ».</h3><p><a href='/odoo'>Retour à Odoo</a></p>",
                headers=[("Content-Type", "text/html; charset=utf-8")], status=403)
        with file_open("wala_analyse_MEA/static/app/index.html", "rb") as f:
            html = f.read()
        return request.make_response(html, headers=[
            ("Content-Type", "text/html; charset=utf-8"),
            ("Cache-Control", "no-store"),
            ("X-Content-Type-Options", "nosniff"),
        ])

    # ── Gabarit Excel (réservé aux utilisateurs de l'appli) ─────────────────
    @http.route("/analyse_offres/template/proposition", type="http", auth="user", methods=["GET"])
    def gabarit(self, **kw):
        if not request.env.user.has_group(GROUPE_USER):
            return _erreur("Accès refusé", 403)
        with file_open("wala_analyse_MEA/data/templates/proposition-template-v2.xlsx", "rb") as f:
            contenu = f.read()
        return request.make_response(contenu, headers=[
            ("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            ("Cache-Control", "no-store"),
        ])

    # ── Passerelle de données (même contrat que Supabase/PostgREST) ─────────
    @http.route("/analyse_offres/db/<string:table>", type="http", auth="user",
                methods=["GET", "POST", "PATCH", "DELETE"], csrf=False)
    def db(self, table, **kw):
        req = request.httprequest
        if not request.env.user.has_group(GROUPE_USER):
            return _erreur("Accès refusé", 403)
        methode = req.method
        # Protection CSRF : une écriture doit être un appel JSON de l'appli (un formulaire
        # d'un autre site ne peut pas envoyer ce type de contenu sans autorisation CORS).
        if methode != "GET" and "application/json" not in (req.headers.get("Content-Type") or ""):
            return _erreur("Type de contenu non autorisé", 415)
        params = list(req.args.items(multi=True))
        prefer = (req.headers.get("Prefer") or "").replace(" ", "")
        representation = "return=representation" in prefer
        env = request.env
        try:
            if methode == "GET":
                return _json(tables.lire(env, table, params))
            corps = None
            if methode in ("POST", "PATCH"):
                brut = req.get_data(as_text=True) or "null"
                corps = json.loads(brut)
            if methode == "POST":
                on_conflict = dict(params).get("on_conflict")
                fusion = "resolution=merge-duplicates" in prefer
                res = tables.ecrire(env, table, corps, on_conflict=on_conflict, fusion=fusion, representation=representation)
            elif methode == "PATCH":
                res = tables.modifier(env, table, params, corps, representation=representation)
            else:
                res = tables.supprimer(env, table, params)
            return _json(res, 200 if representation else 201) if representation else request.make_response("", status=204)
        # En cas d'erreur, rien n'est enregistré (annulation de toute la requête).
        except tables.ErreurDb as e:
            env.cr.rollback()
            return _erreur(str(e), e.status)
        except AccessError as e:
            env.cr.rollback()
            return _erreur(str(e), 403)
        except (UserError, ValidationError, ValueError) as e:
            env.cr.rollback()
            return _erreur(str(e), 400)
        except Exception as e:  # toujours une réponse JSON lisible par l'appli
            env.cr.rollback()
            _logger.exception("analyse_offres db %s %s", methode, table)
            return _erreur(f"Erreur serveur : {e}", 500)

    # ── Journal des modifications (administrateurs) ─────────────────────────
    @http.route("/analyse_offres/journal", type="http", auth="user", methods=["GET"])
    def journal(self, acces=None, limit=None, login=None, table=None, action=None, q=None, **kw):
        admin = request.env.user.has_group(GROUPE_ADMIN)
        if acces:
            return _json({"acces": admin})
        if not admin:
            return _erreur("Accès réservé", 403)
        dom = []
        if login:
            dom.append(("login", "=", login))
        if table:
            dom.append(("table_cible", "=", table))
        if action:
            dom.append(("action", "=", action))
        q = (q or "").strip()
        if q:
            dom += ["|", ("objet_nom", "ilike", q), ("objet_id", "ilike", q)]
        try:
            n = min(int(limit or 300), 1000)
        except ValueError:
            n = 300
        J = request.env["analyse.journal"]
        lignes = [{
            "id": r.id,
            "cree_le": r.cree_le.strftime("%Y-%m-%dT%H:%M:%S") + "Z" if r.cree_le else None,
            "uid": r.uid_odoo, "utilisateur": r.utilisateur, "login": r.login,
            "table_cible": r.table_cible, "action": r.action, "objet_id": r.objet_id, "objet_nom": r.objet_nom,
            "avant": r.avant if r.avant is not False else None, "apres": r.apres if r.apres is not False else None,
        } for r in J.search(dom, limit=n)]
        vus = {}
        for g in J.search_read([], ["login", "utilisateur"], order="cree_le desc", limit=5000):
            if g["login"] and g["login"] not in vus:
                vus[g["login"]] = g["utilisateur"] or g["login"]
        return _json({"lignes": lignes, "utilisateurs": [{"login": k, "nom": v} for k, v in vus.items()]})
