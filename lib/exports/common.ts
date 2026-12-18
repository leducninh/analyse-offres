// lib/exports/common.ts — Socle commun des exports Excel.
// Chaque export est une fonction pure « données → classeur » utilisable côté serveur (routes
// /api de l'appli web) ET dans le navigateur (module Odoo, qui n'a pas de serveur Node).

export interface ExportResult {
  buffer: ArrayBuffer | Uint8Array;
  filename?: string;
}

/** Erreur « métier » d'un export, avec le code HTTP à renvoyer par la route web. */
export class ExportError extends Error {
  status: number;
  constructor(message: string, status = 500) { super(message); this.status = status; }
}

export const XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
