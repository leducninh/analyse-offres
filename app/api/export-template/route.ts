// app/api/export-template/route.ts — Exporte UNE campagne au format Proposition (logique : lib/exports/proposition.ts).
import { NextRequest } from "next/server";
import "@/lib/server/excel-notes"; // bulles de survol dimensionnées selon leur texte
import path from "path";
import { promises as fs } from "fs";
import { buildProposition } from "@/lib/exports/proposition";
import { reponseExcel, reponseErreur } from "@/lib/exports/route-helpers";

export const maxDuration = 60;
const TEMPLATE_PATH = path.join(process.cwd(), "lib", "templates", "proposition-template-v2.xlsx");

export async function POST(req: NextRequest) {
  try { return reponseExcel(await buildProposition(await req.json(), () => fs.readFile(TEMPLATE_PATH))); }
  catch (e: any) { return reponseErreur(e, "Erreur export template"); }
}
