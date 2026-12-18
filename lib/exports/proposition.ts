// lib/exports — logique de l export export-template (partagée serveur web / navigateur module Odoo)
// Exporte UNE campagne au format Proposition (1 onglet). Le remplissage est délégué au
// helper partagé lib/fill-proposition.ts (réutilisé par l'export multi-campagnes).

import ExcelJS from "exceljs";
import { fillPropositionWorkbook, PROP_SHEET, PropPayload } from "@/lib/fill-proposition";
import { writeSyntheseLogistiqueSheet, SyntheseLogistique, coutsAchatParRef, typesParRef } from "@/lib/logistique";
import { writeSyntheseDetailleeSheet } from "@/lib/synthese-detaillee";


import { ExportError, ExportResult } from "@/lib/exports/common";

/** `loadTemplate` fournit le gabarit proposition-template-v2.xlsx (fichier serveur ou téléchargement navigateur). */
export async function buildProposition(payload: PropPayload & { logistique?: SyntheseLogistique }, loadTemplate: () => Promise<ArrayBuffer | Uint8Array>): Promise<ExportResult> {
    const paliers = (payload.paliers || []).filter(p => p.produits && p.produits.length);
    if (!paliers.length) throw new ExportError("Aucun palier à exporter", 400);

    const wb = new ExcelJS.Workbook();
    await wb.xlsx.load(await loadTemplate() as any);
    const ws = wb.getWorksheet(PROP_SHEET);
    if (!ws) throw new ExportError(`Onglet "${PROP_SHEET}" introuvable dans le gabarit`, 500);

    fillPropositionWorkbook(wb, payload);

    // Onglet "Synthèse détaillée" (CA/marge par offre + par statut).
    if (paliers.length) writeSyntheseDetailleeSheet(wb, paliers, payload.gcEnseignes, payload.materiel);

    // Onglet "Synthèse logistique" (réf × mois). TOUJOURS réécrit : sinon un éventuel
    // contenu résiduel du gabarit ressortirait tel quel dans l'export (données d'une
    // autre campagne). Si la campagne n'a pas de besoins (dates manquantes), l'onglet
    // est régénéré vide avec un message explicite.
    {
      const nameByRef: Record<string, string> = {};
      for (const pal of payload.paliers) for (const p of pal.produits) { const r = (p.ref || "").trim(); if (r && p.name && !nameByRef[r]) nameByRef[r] = p.name; }
      const log = payload.logistique && payload.logistique.lignes?.length
        ? payload.logistique
        : { lignes: [], totalParMois: [], totalGeneral: 0, moisLabels: [] };
      writeSyntheseLogistiqueSheet(wb, log, nameByRef, coutsAchatParRef(payload.mapping, payload.paliers, log?.prixComposants), typesParRef(payload.mapping, payload.paliers));
    }

    // Renommer l'onglet "Proposition template" par le nom de la campagne (nettoyé : Excel
    // interdit []:*?/\ et limite à 31 caractères). On met aussi à jour les formules qui
    // référencent l'ancien nom d'onglet (ex. synthèse logistique).
    const propWs = wb.getWorksheet(PROP_SHEET);
    if (propWs && payload.nom) {
      const safe = (payload.nom || "").replace(/[[\]:*?/\\]/g, " ").trim().slice(0, 31) || PROP_SHEET;
      if (safe !== PROP_SHEET) {
        const oldRef = `'${PROP_SHEET}'!`, oldRefBare = `${PROP_SHEET}!`;
        const newRef = `'${safe}'!`;
        wb.eachSheet(sheet => {
          sheet.eachRow(rowObj => {
            rowObj.eachCell({ includeEmpty: false }, cell => {
              const v: any = cell.value;
              if (v && typeof v === "object" && typeof v.formula === "string" && (v.formula.includes(oldRef) || v.formula.includes(oldRefBare))) {
                cell.value = { ...v, formula: v.formula.split(oldRef).join(newRef).split(oldRefBare).join(newRef) };
              }
            });
          });
        });
        propWs.name = safe;
      }
    }

    const buf = await wb.xlsx.writeBuffer();
    return { buffer: buf as ArrayBuffer, filename: `proposition_${(payload.nom || "campagne").replace(/[^a-zA-Z0-9_-]+/g, "_")}.xlsx` };
}
