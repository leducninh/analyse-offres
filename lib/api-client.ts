// lib/api-client.ts — Appels aux routes /api de l'appli, quel que soit le mode.
//  - Appli web : simple fetch vers les routes Next.js.
//  - Module Odoo : pas de serveur Node. Les exports Excel sont générés dans le navigateur avec
//    exactement le même code (lib/exports), le journal est lu sur le contrôleur du module.
// La réponse a la même forme qu'un fetch (ok, status, json(), blob()) : les écrans ne changent pas.
import { MODE_ODOO, TEMPLATE_URL } from "@/lib/runtime";
import { XLSX_MIME, ExportResult, ExportError } from "@/lib/exports/common";

const json = (data: unknown, status = 200) => new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });

async function chargerGabarit(): Promise<ArrayBuffer> {
  const r = await fetch(TEMPLATE_URL, { credentials: "same-origin" });
  if (!r.ok) throw new Error(`Gabarit Excel introuvable (${r.status})`);
  return r.arrayBuffer();
}

async function droitsAdmin(): Promise<boolean> {
  const r = await fetch("/analyse_offres/journal?acces=1", { credentials: "same-origin" });
  return r.ok && (await r.json()).acces === true;
}

async function nomUtilisateur(): Promise<string> {
  try { return JSON.parse(localStorage.getItem("ao_session") || "null")?.name || ""; } catch { return ""; }
}

async function exporterLocalement(route: string, query: URLSearchParams, body: any): Promise<ExportResult> {
  switch (route) {
    case "export-template": return (await import("@/lib/exports/proposition")).buildProposition(body, chargerGabarit);
    case "export-multi": return (await import("@/lib/exports/multi")).buildMulti(body, chargerGabarit);
    case "export-preco": return (await import("@/lib/exports/preco")).buildPreco(body);
    case "export-campaign": return (await import("@/lib/exports/campaign")).buildCampaign(body);
    case "export-excel": return (await import("@/lib/exports/analyse-offres")).buildAnalyseOffres(body);
    case "export-debug": {
      if (!(await droitsAdmin())) throw new ExportError("Accès réservé", 403);
      return (await import("@/lib/exports/debug")).buildDebug(body, await nomUtilisateur());
    }
    case "export-planning": {
      const year = Number(query.get("year")) || new Date().getFullYear();
      const sp = await import("@/lib/supabase-planning");
      const [produits, quantites] = await Promise.all([sp.getProduits(), sp.getQuantites(year)]);
      return (await import("@/lib/exports/planning")).buildPlanning(year, produits as any, quantites as any, () => sp.getHistorique(1000) as any);
    }
  }
  throw new ExportError(`Route inconnue : ${route}`, 404);
}

/** Remplace `fetch("/api/...")` dans les écrans. */
export async function appFetch(url: string, init: RequestInit = {}): Promise<Response> {
  if (!MODE_ODOO) return fetch(url, init);
  const u = new URL(url, window.location.origin);
  const route = u.pathname.replace(/^\/api\//, "").replace(/\/$/, "");
  if (route === "journal") return fetch(`/analyse_offres/journal${u.search}`, { credentials: "same-origin" });
  if (route.startsWith("export-")) {
    try {
      const body = typeof init.body === "string" ? JSON.parse(init.body) : undefined;
      const r = await exporterLocalement(route, u.searchParams, body);
      let octets = r.buffer instanceof Uint8Array ? r.buffer : new Uint8Array(r.buffer);
      if (route === "export-template" || route === "export-multi") {
        octets = (await import("@/lib/excel-notes-browser")).ajusterBullesNotes(octets);
      }
      const headers: Record<string, string> = { "Content-Type": XLSX_MIME };
      if (r.filename) headers["Content-Disposition"] = `attachment; filename="${r.filename}"`;
      return new Response(new Blob([octets as BlobPart], { type: XLSX_MIME }), { status: 200, headers });
    } catch (e: any) {
      console.error(`[${route}]`, e);
      return json({ error: e?.message || "Erreur export" }, e instanceof ExportError ? e.status : 500);
    }
  }
  return json({ error: `Route non disponible dans Odoo : ${route}` }, 404);
}
