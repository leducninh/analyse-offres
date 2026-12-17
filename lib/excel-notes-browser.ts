// lib/excel-notes-browser.ts — Équivalent navigateur de lib/server/excel-notes.ts.
// ExcelJS (version navigateur) donne à chaque note une bulle fixe de 2 colonnes × 4 lignes :
// une note de plusieurs lignes est coupée à l'écran. On redimensionne chaque bulle d'après
// son texte en retouchant le fichier .xlsx produit (dessins VML des commentaires).
import { unzipSync, zipSync, strFromU8, strToU8 } from "fflate";

const LARGEUR_COLS = 5;
const CAR_PAR_LIGNE = 55;
const HAUTEUR_MAX = 40;

/** "B12" → { col: 1, row: 11 } (base 0, comme dans le VML). */
function adresse(ref: string) {
  const m = ref.match(/^([A-Z]+)(\d+)$/);
  if (!m) return null;
  let col = 0;
  for (const ch of m[1]) col = col * 26 + (ch.charCodeAt(0) - 64);
  return { col: col - 1, row: +m[2] - 1 };
}
const decode = (t: string) => t.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, "&");

export function ajusterBullesNotes(buffer: ArrayBuffer | Uint8Array): Uint8Array {
  const src = buffer instanceof Uint8Array ? buffer : new Uint8Array(buffer);
  let fichiers: Record<string, Uint8Array>;
  try { fichiers = unzipSync(src); } catch { return src; }
  const commentaires = Object.keys(fichiers).filter(n => /^xl\/comments\d+\.xml$/.test(n));
  if (!commentaires.length) return src;
  let modifie = false;
  for (const nomCom of commentaires) {
    const num = nomCom.match(/comments(\d+)\.xml$/)![1];
    const nomVml = `xl/drawings/vmlDrawing${num}.vml`;
    if (!fichiers[nomVml]) continue;
    // Texte de chaque note, par cellule.
    const textes = new Map<string, string>();
    const xml = strFromU8(fichiers[nomCom]);
    for (const m of xml.matchAll(/<comment ref="([A-Z]+\d+)"[^>]*>([\s\S]*?)<\/comment>/g)) {
      const texte = [...m[2].matchAll(/<t[^>]*>([\s\S]*?)<\/t>/g)].map(t => decode(t[1])).join("");
      const a = adresse(m[1]);
      if (a) textes.set(`${a.row}|${a.col}`, texte);
    }
    let vml = strFromU8(fichiers[nomVml]);
    vml = vml.replace(/<x:ClientData[\s\S]*?<\/x:ClientData>/g, bloc => {
      const row = bloc.match(/<x:Row>(\d+)<\/x:Row>/), col = bloc.match(/<x:Column>(\d+)<\/x:Column>/);
      if (!row || !col) return bloc;
      const texte = textes.get(`${row[1]}|${col[1]}`);
      if (texte == null) return bloc;
      const lignes = texte.split("\n").reduce((n, l) => n + Math.max(1, Math.ceil(l.length / CAR_PAR_LIGNE)), 0);
      const hauteur = Math.min(HAUTEUR_MAX, Math.max(4, lignes + 1));
      const l = +col[1], t = Math.max(+row[1] - 2, 0);
      const ancre = [l, 6, t, 14, l + LARGEUR_COLS, 2, t + hauteur, 16].join(", ");
      modifie = true;
      return bloc.replace(/<x:Anchor>[\s\S]*?<\/x:Anchor>/, `<x:Anchor>${ancre}</x:Anchor>`);
    });
    fichiers[nomVml] = strToU8(vml);
  }
  return modifie ? zipSync(fichiers) : src;
}
