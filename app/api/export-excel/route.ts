// app/api/export-excel/route.ts — Export de l'analyse d'offres (logique : lib/exports/analyse-offres.ts).
import { NextRequest } from "next/server";
import { buildAnalyseOffres } from "@/lib/exports/analyse-offres";
import { reponseExcel, reponseErreur } from "@/lib/exports/route-helpers";

export async function POST(req: NextRequest) {
  try { return reponseExcel(await buildAnalyseOffres(await req.json())); }
  catch (e: any) { return reponseErreur(e, "Erreur génération Excel"); }
}
