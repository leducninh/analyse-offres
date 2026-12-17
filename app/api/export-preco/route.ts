// app/api/export-preco/route.ts — Export de la préco N+1 (logique : lib/exports/preco.ts).
import { NextRequest } from "next/server";
import { buildPreco } from "@/lib/exports/preco";
import { reponseExcel, reponseErreur } from "@/lib/exports/route-helpers";

export async function POST(req: NextRequest) {
  try { return reponseExcel(await buildPreco(await req.json())); }
  catch (e: any) { return reponseErreur(e, "Erreur export"); }
}
