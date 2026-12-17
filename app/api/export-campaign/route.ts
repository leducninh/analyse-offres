// app/api/export-campaign/route.ts — Export de l'analyse d'une campagne (logique : lib/exports/campaign.ts).
import { NextRequest } from "next/server";
import { buildCampaign } from "@/lib/exports/campaign";
import { reponseExcel, reponseErreur } from "@/lib/exports/route-helpers";

export async function POST(req: NextRequest) {
  try { return reponseExcel(await buildCampaign(await req.json())); }
  catch (e: any) { return reponseErreur(e, "Erreur export campagne"); }
}
