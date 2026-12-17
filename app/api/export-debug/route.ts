// app/api/export-debug/route.ts — Fichier « debug » de l'analyse d'une campagne (logique : lib/exports/debug.ts).
// Réservé à l'admin du journal (même contrôle serveur).
import { NextRequest, NextResponse } from "next/server";
import { requireOdooUser, estAdminJournal } from "@/lib/server/odoo-auth";
import { buildDebug } from "@/lib/exports/debug";
import { reponseExcel, reponseErreur } from "@/lib/exports/route-helpers";

export async function POST(req: NextRequest) {
  const user = await requireOdooUser(req);
  if (user instanceof NextResponse) return user;
  if (!estAdminJournal(user)) return NextResponse.json({ error: "Accès réservé" }, { status: 403 });
  try { return reponseExcel(await buildDebug(await req.json(), user.nom)); }
  catch (e: any) { return reponseErreur(e, "Erreur export debug"); }
}
