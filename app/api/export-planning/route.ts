// app/api/export-planning/route.ts — Export Excel du Planning (logique : lib/exports/planning.ts).
import { NextRequest, NextResponse } from "next/server";
import { sbAdminGet } from "@/lib/server/supabase-admin";
import { requireOdooSession } from "@/lib/server/odoo-auth";
import { buildPlanning, PlanningProduit, PlanningQuantite, PlanningHistEntry } from "@/lib/exports/planning";
import { reponseExcel, reponseErreur } from "@/lib/exports/route-helpers";

export const maxDuration = 30;

export async function GET(req: NextRequest) {
  const auth = await requireOdooSession(req);
  if (auth instanceof NextResponse) return auth;
  try {
    const year = Number(new URL(req.url).searchParams.get("year")) || new Date().getFullYear();
    const produits = await sbAdminGet<PlanningProduit[]>("/planning_produits?order=product_range.asc,material_text.asc&actif=eq.true");
    const quantites = await sbAdminGet<PlanningQuantite[]>(`/planning_quantites?mois=gte.${year}-01&mois=lte.${year}-12`);
    return reponseExcel(await buildPlanning(year, produits, quantites, () => sbAdminGet<PlanningHistEntry[]>("/planning_historique?order=modifie_le.desc&limit=1000")));
  } catch (e: any) { return reponseErreur(e, "Erreur export planning"); }
}
