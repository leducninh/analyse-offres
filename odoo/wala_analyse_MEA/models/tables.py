# -*- coding: utf-8 -*-
"""Correspondance « tables Supabase » ↔ modèles Odoo, et mini-moteur compatible PostgREST.

L'interface de l'appli appelle /analyse_offres/db/<table> exactement comme elle appelait
Supabase (mêmes filtres eq./is.null/gte., même upsert « merge-duplicates »). Ce fichier traduit
ces requêtes en opérations ORM (droits Odoo appliqués) et tient le journal des modifications,
avec les mêmes règles que lib/server/journal.ts de l'appli web.
"""
import json
import re
from datetime import date, datetime

from odoo import fields
from odoo.exceptions import UserError

# Types : char, json (nullable), jsonl (liste, [] par défaut), jsond (objet, {} par défaut),
# date, datetime, float, bool, int.
# « pk » = clé de l'appli (colonne Supabase) ; « id » texte → champ Odoo app_id.
TABLES = {
    "analyse_offres": {
        "model": "analyse.offre", "pk": "id",
        "cols": {"id": "char", "code": "char", "label": "char", "produits": "jsonl",
                 "code_interne": "char", "created_at": "datetime"},
    },
    "campagnes": {
        "model": "analyse.campagne", "pk": "id",
        "cols": {"id": "char", "nom": "char", "offres": "jsonl", "produits": "jsonl", "notes": "jsonl",
                 "date_debut": "date", "date_fin": "date", "created_at": "datetime", "deleted_at": "datetime"},
    },
    "campagnes_creees": {
        "model": "analyse.campagne.creee", "pk": "id",
        "cols": {"id": "char", "nom": "char", "date_debut": "date", "date_fin": "date",
                 "periode_debut": "date", "periode_fin": "date", "data": "jsond",
                 "created_at": "datetime", "deleted_at": "datetime"},
    },
    "projets_kits": {
        "model": "analyse.projet.kit", "pk": "id",
        "cols": {"id": "char", "user_login": "char", "nom": "char", "ref_finale": "char", "qty_kits": "float",
                 "composants": "jsonl", "photo": "char", "date_lancement": "date", "date_esat": "date",
                 "notes": "char", "status": "char", "created_at": "datetime"},
    },
    "planning_produits": {
        "model": "analyse.planning.produit", "pk": "ref",
        "cols": {"ref": "char", "material_text": "char", "material_id": "char", "product_range": "char",
                 "package_size": "char", "content": "char", "tray_quantity": "float",
                 "conso_moyenne": "float", "actif": "bool"},
    },
    "planning_quantites": {
        "model": "analyse.planning.quantite", "pk": "id",
        "cols": {"id": "char", "ref": "char", "mois": "char", "quantite": "float"},
    },
    "planning_historique": {
        "model": "analyse.planning.historique", "pk": "id",
        "cols": {"id": "char", "ref": "char", "produit_label": "char", "mois": "char", "ancienne_qte": "float",
                 "nouvelle_qte": "float", "variation": "float", "raison": "char", "modifie_par": "char",
                 "modifie_le": "datetime"},
        "readonly": {"variation"},
    },
    "parametres_app": {
        "model": "analyse.parametre", "pk": "cle",
        "cols": {"cle": "char", "valeur": "json", "updated_at": "datetime"},
    },
}

# Journal : tables tracées (l'historique du planning est déjà un journal métier).
NON_JOURNALISEES = {"planning_historique"}
MAX_LIGNES = 200
NON_FILTRES = {"select", "order", "limit", "offset", "on_conflict", "columns"}


class ErreurDb(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def champ(col):
    """Colonne de l'appli → nom du champ Odoo."""
    return "app_id" if col == "id" else col


# ── Conversion valeurs ──────────────────────────────────────────────────────────
def vers_odoo(typ, val):
    """Valeur JSON reçue de l'appli → valeur pour l'ORM."""
    if typ in ("jsonl", "jsond"):
        if val is None:
            return [] if typ == "jsonl" else {}
        typ = "json"
    if typ == "char":
        return False if val is None else str(val)
    if typ == "json":
        return False if val is None else (json.loads(val) if isinstance(val, str) and val[:1] in "[{" else val)
    if val is None or val == "":
        return False
    if typ == "date":
        return fields.Date.to_date(str(val)[:10])
    if typ == "datetime":
        s = str(val).replace("T", " ").replace("Z", "")
        s = re.sub(r"[+-]\d{2}:?\d{2}$", "", s)  # fuseau ignoré : Odoo stocke en UTC
        s = s.split(".")[0]
        return fields.Datetime.to_datetime(s)
    if typ == "float":
        return float(val)
    if typ == "int":
        return int(val)
    if typ == "bool":
        return val is True or str(val).lower() in ("true", "1", "t")
    return str(val)


def reparer_date(typ, val):
    """Import : (valeur utilisable, None) si la date est lisible ; sinon tente une correction évidente.

    Renvoie (valeur_corrigée_ou_None, message) où message décrit l'anomalie (None si aucune).
    Correction évidente : année à 5 chiffres dont une seule lecture donne 2000-2099 (« 22027 » → 2027),
    mois/jour sur un chiffre complétés. Sinon la date est laissée vide.
    """
    try:
        vers_odoo(typ, val)
        return val, None
    except (ValueError, TypeError):
        pass
    brut = str(val).strip()
    m = re.match(r"^(\d{4,6})-(\d{1,2})-(\d{1,2})(.*)$", brut)
    if m:
        an, mois, jour, reste = m.groups()
        candidats = {an}
        if len(an) > 4:
            candidats = {an[:i] + an[i + 1:] for i in range(len(an))} if len(an) == 5 else set()
        annees = sorted({c for c in candidats if len(c) == 4 and 2000 <= int(c) <= 2099})
        if len(annees) == 1:
            essai = f"{annees[0]}-{int(mois):02d}-{int(jour):02d}" + (reste if typ == "datetime" else "")
            try:
                vers_odoo(typ, essai)
                return essai, f"corrigée en {essai[:10]}"
            except (ValueError, TypeError):
                pass
    return None, "illisible, laissée vide"


def vers_appli(typ, val):
    """Valeur de l'ORM → valeur JSON renvoyée à l'appli (format Supabase)."""
    if typ == "jsonl":
        return val if val not in (False, None) else []
    if typ == "jsond":
        return val if val not in (False, None) else {}
    if typ == "json":
        return val if val is not False else None
    if typ == "bool":
        return bool(val)
    if val is False or val is None:
        return None
    if typ == "date" and isinstance(val, date):
        return val.isoformat()
    if typ == "datetime" and isinstance(val, datetime):
        return val.strftime("%Y-%m-%dT%H:%M:%S") + "+00:00"
    return val


def ligne(conf, rec, colonnes=None):
    cols = conf["cols"]
    out = {}
    for col in (colonnes or cols):
        if col in cols:
            out[col] = vers_appli(cols[col], rec[champ(col)])
    return out


# ── Filtres PostgREST ──────────────────────────────────────────────────────────
_OPS = {"eq": "=", "neq": "!=", "gt": ">", "gte": ">=", "lt": "<", "lte": "<=", "like": "=like", "ilike": "=ilike"}


def _valeur_filtre(typ, brut):
    if typ in ("date", "datetime", "float", "int", "bool"):
        return vers_odoo(typ, brut)
    return brut


def domaine(conf, params):
    """[(col, valeur PostgREST), …] → domaine Odoo."""
    cols = conf["cols"]
    dom = []
    for col, expr in params:
        if col in NON_FILTRES:
            continue
        if col not in cols:
            raise ErreurDb(f"Colonne inconnue : {col}")
        f, typ = champ(col), cols[col]
        neg = expr.startswith("not.")
        if neg:
            expr = expr[4:]
        op, _, brut = expr.partition(".")
        if op == "is":
            if brut not in ("null", "true", "false"):
                raise ErreurDb(f"Filtre non pris en charge : {col}={expr}")
            cond = (f, "=", False) if brut in ("null", "false") else (f, "=", True)
            if brut == "null":
                cond = (f, "!=" if neg else "=", False)
            elif neg:
                cond = (f, "!=", cond[2])
            dom.append(cond)
            continue
        if op == "in":
            vals = [v.strip().strip('"') for v in brut.strip("()").split(",") if v.strip()]
            dom.append((f, "not in" if neg else "in", [_valeur_filtre(typ, v) for v in vals]))
            continue
        if op not in _OPS:
            raise ErreurDb(f"Filtre non pris en charge : {col}={expr}")
        val = _valeur_filtre(typ, brut)
        if op in ("like", "ilike"):
            val = str(brut).replace("*", "%")
        o = _OPS[op]
        if neg:
            o = {"=": "!=", "!=": "=", ">": "<=", ">=": "<", "<": ">=", "<=": ">", "=like": "not like", "=ilike": "not ilike"}[o]
        dom.append((f, o, val))
    return dom


def ordre(conf, brut):
    if not brut:
        return None
    morceaux = []
    for part in brut.split(","):
        col, _, sens = part.strip().partition(".")
        if col not in conf["cols"]:
            raise ErreurDb(f"Tri inconnu : {col}")
        sens = "desc" if sens.startswith("desc") else "asc"
        morceaux.append(f"{champ(col)} {sens}")
    return ", ".join(morceaux + ["id asc"])


def valeurs(conf, row):
    cols = conf["cols"]
    ro = conf.get("readonly", set())
    vals = {}
    for col, v in (row or {}).items():
        if col not in cols:
            raise ErreurDb(f"Colonne inconnue : {col}")
        if col in ro:
            continue
        vals[champ(col)] = vers_odoo(cols[col], v)
    return vals


# ── Journal ─────────────────────────────────────────────────────────────────────
def _allege(row):
    if not isinstance(row, dict):
        return row
    if row.get("photo"):
        row = dict(row, photo="(image non journalisée)")
    return row


def _nom(row):
    row = row or {}
    for k in ("nom", "label", "material_text", "ref", "cle", "code"):
        if row.get(k):
            return row[k]
    return None


def journaliser(env, table, action_lignes):
    """action_lignes : [(action, objet_id, objet_nom, avant, apres)]."""
    if table in NON_JOURNALISEES or not action_lignes:
        return
    user = env.user
    try:
        with env.cr.savepoint():
            env["analyse.journal"].sudo().create([{
                "uid_odoo": user.id, "utilisateur": user.name, "login": user.login, "table_cible": table,
                "action": a, "objet_id": oid, "objet_nom": nom, "avant": _allege(av), "apres": _allege(ap),
            } for a, oid, nom, av, ap in action_lignes[:MAX_LIGNES]])
    except Exception:  # best effort : le journal ne bloque jamais l'écriture métier
        pass


# ── Opérations ─────────────────────────────────────────────────────────────────
def conf_de(table):
    conf = TABLES.get(table)
    if not conf:
        raise ErreurDb("Table non autorisée", 403)
    return conf


def lire(env, table, params):
    conf = conf_de(table)
    p = dict(params)
    select = (p.get("select") or "*").strip()
    if "(" in select:
        raise ErreurDb("Sélection non autorisée")
    colonnes = None if select in ("", "*") else [c.strip() for c in select.split(",") if c.strip()]
    limit = int(p["limit"]) if p.get("limit") else None
    offset = int(p.get("offset") or 0)
    recs = env[conf["model"]].search(domaine(conf, params), order=ordre(conf, p.get("order")), limit=limit, offset=offset)
    return [ligne(conf, r, colonnes) for r in recs]


def _cle_conflit(conf, on_conflict):
    cols = [c.strip() for c in (on_conflict or conf["pk"]).split(",") if c.strip()]
    for c in cols:
        if c not in conf["cols"]:
            raise ErreurDb(f"on_conflict inconnu : {c}")
    return cols


def ecrire(env, table, corps, on_conflict=None, fusion=False, representation=False, journal=True):
    """POST : insertion, ou upsert si fusion (Prefer: resolution=merge-duplicates)."""
    conf = conf_de(table)
    Model = env[conf["model"]]
    lignes = corps if isinstance(corps, list) else [corps]
    cles = _cle_conflit(conf, on_conflict)
    pk = conf["pk"]
    sortie, trace = [], []
    for row in lignes:
        if not isinstance(row, dict):
            raise ErreurDb("Corps invalide")
        existant = Model.browse()
        if fusion and all(row.get(c) not in (None, "") for c in cles):
            existant = Model.search([(champ(c), "=", vers_odoo(conf["cols"][c], row[c])) for c in cles], limit=1)
        if existant:
            avant = ligne(conf, existant)
            vals = valeurs(conf, {k: v for k, v in row.items() if k != pk or k in cles})
            existant.write(vals)
            rec = existant
            trace.append(("modification", str(avant.get(pk) or ""), _nom(row) or _nom(avant), avant, dict(avant, **row)))
        else:
            rec = Model.create(valeurs(conf, row))
            apres = ligne(conf, rec)
            trace.append(("création", str(apres.get(pk) or ""), _nom(apres), None, dict(row) if row else apres))
        if representation:
            sortie.append(ligne(conf, rec))
    if journal:
        journaliser(env, table, trace)
    return sortie


def _exiger_filtre(params):
    if not any(k not in NON_FILTRES for k, _ in params):
        raise ErreurDb("Filtre obligatoire")


def modifier(env, table, params, patch, representation=False):
    """PATCH : modifie les lignes filtrées."""
    conf = conf_de(table)
    _exiger_filtre(params)
    if not isinstance(patch, dict):
        raise ErreurDb("Corps invalide")
    recs = env[conf["model"]].search(domaine(conf, params))
    avant = [ligne(conf, r) for r in recs[:MAX_LIGNES]]
    recs.write(valeurs(conf, patch))
    if "deleted_at" in patch:
        action = "corbeille" if patch.get("deleted_at") else "restauration"
    else:
        action = "modification"
    pk = conf["pk"]
    journaliser(env, table, [(action, str(a.get(pk) or ""), _nom(a), a, dict(a, **patch)) for a in avant])
    return [ligne(conf, r) for r in recs] if representation else []


def supprimer(env, table, params):
    """DELETE : supprime les lignes filtrées (définitif)."""
    conf = conf_de(table)
    _exiger_filtre(params)
    recs = env[conf["model"]].search(domaine(conf, params))
    avant = [ligne(conf, r) for r in recs[:MAX_LIGNES]]
    recs.unlink()
    pk = conf["pk"]
    journaliser(env, table, [("suppression", str(a.get(pk) or ""), _nom(a), a, None) for a in avant])
    return []
