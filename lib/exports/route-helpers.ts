// lib/exports/route-helpers.ts — Réponse HTTP d'un export (routes /api de l'appli web uniquement).
import { NextResponse } from "next/server";
import { ExportError, ExportResult, XLSX_MIME } from "@/lib/exports/common";

export function reponseExcel(r: ExportResult): NextResponse {
  const headers: Record<string, string> = { "Content-Type": XLSX_MIME };
  if (r.filename) headers["Content-Disposition"] = `attachment; filename="${r.filename}"`;
  return new NextResponse(r.buffer as any, { status: 200, headers });
}

export function reponseErreur(e: any, defaut: string): NextResponse {
  if (e instanceof ExportError) return NextResponse.json({ error: e.message }, { status: e.status });
  console.error(defaut, e);
  return NextResponse.json({ error: e?.message || defaut }, { status: 500 });
}
