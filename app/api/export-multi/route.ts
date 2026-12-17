// app/api/export-multi/route.ts — Export multi-campagnes (logique : lib/exports/multi.ts).
import { NextRequest } from "next/server";
import "@/lib/server/excel-notes"; // bulles de survol dimensionnées selon leur texte
import path from "path";
import { promises as fs } from "fs";
import { buildMulti } from "@/lib/exports/multi";
import { reponseExcel, reponseErreur } from "@/lib/exports/route-helpers";

export const maxDuration = 120;
const TEMPLATE_PATH = path.join(process.cwd(), "lib", "templates", "proposition-template-v2.xlsx");

export async function POST(req: NextRequest) {
  try { return reponseExcel(await buildMulti(await req.json(), () => fs.readFile(TEMPLATE_PATH))); }
  catch (e: any) { return reponseErreur(e, "Erreur export multi"); }
}
