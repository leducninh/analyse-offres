#!/usr/bin/env bash
# scripts/build-odoo.sh — Construit l'interface pour le module Odoo et la copie dans
# odoo/wala_analyse_MEA/static/app (fichiers à committer : Odoo.sh ne lance pas npm).
#   npm run build:odoo
# Les routes /api (serveur Node) n'existent pas dans un export statique : on les met de côté
# le temps du build, puis on les remet en place quoi qu'il arrive.
set -euo pipefail
cd "$(dirname "$0")/.."
RACINE="$(pwd)"
CIBLE="$RACINE/odoo/wala_analyse_MEA/static/app"
TMP="$(mktemp -d)"
mv app/api "$TMP/api"
trap 'mv "$TMP/api" "$RACINE/app/api"; rmdir "$TMP"' EXIT
rm -rf out .next
NEXT_TELEMETRY_DISABLED=1 NEXT_PUBLIC_MODE=odoo npx next build
rm -rf "$CIBLE"
mkdir -p "$CIBLE"
cp -R out/. "$CIBLE/"
# Gabarit Excel : servi par le contrôleur du module aux seuls utilisateurs connectés.
mkdir -p "$RACINE/odoo/wala_analyse_MEA/data/templates"
cp lib/templates/proposition-template-v2.xlsx "$RACINE/odoo/wala_analyse_MEA/data/templates/"
rm -rf out
echo "Interface copiée dans $CIBLE"
