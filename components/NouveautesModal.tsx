"use client";
// Fenêtre « Nouveautés » : ce qui a changé dans l'appli, version par version.
// Consultable par tous, y compris sans être connecté (lien sur la page de connexion).
import { useEffect } from "react";
import { NOUVEAUTES, APP_VERSION } from "@/lib/nouveautes";
import { D } from "@/lib/theme";

export default function NouveautesModal({ onClose }: { onClose: () => void }) {
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [onClose]);

  return (
    <div onClick={onClose} role="dialog" aria-modal="true" aria-label="Nouveautés"
      style={{ position: "fixed", inset: 0, background: "rgba(10,11,15,0.6)", zIndex: 10000, display: "flex", alignItems: "center", justifyContent: "center", padding: 20 }}>
      <div onClick={e => e.stopPropagation()}
        style={{ width: "100%", maxWidth: 560, maxHeight: "85vh", background: D.white, borderRadius: 16, boxShadow: D.shadowMd, display: "flex", flexDirection: "column", overflow: "hidden" }}>
        <div style={{ padding: "18px 22px", borderBottom: `1px solid ${D.border}`, display: "flex", alignItems: "center", gap: 12 }}>
          <div style={{ flex: 1 }}>
            <div style={{ fontSize: 17, fontWeight: 800, color: D.text }}>Nouveautés</div>
            {APP_VERSION && <div style={{ fontSize: 12, color: D.textMuted, marginTop: 2 }}>Version actuelle : {APP_VERSION}</div>}
          </div>
          <button onClick={onClose} aria-label="Fermer"
            style={{ width: 32, height: 32, borderRadius: 8, border: `1px solid ${D.border}`, background: "transparent", cursor: "pointer", color: D.textMuted, fontSize: 18, lineHeight: 1 }}>×</button>
        </div>
        <div style={{ padding: "6px 22px 20px", overflowY: "auto" }}>
          {NOUVEAUTES.map((n, i) => (
            <section key={n.version} style={{ paddingTop: 16, borderTop: i ? `1px solid ${D.border}` : "none", marginTop: i ? 14 : 0 }}>
              <div style={{ display: "flex", alignItems: "baseline", gap: 10, marginBottom: 8 }}>
                <span style={{ fontSize: 13, fontWeight: 700, color: D.accent, background: D.blueSoft, padding: "2px 8px", borderRadius: 6 }}>Version {n.version}</span>
                <span style={{ fontSize: 12, color: D.textMuted }}>{n.date}</span>
              </div>
              <ul style={{ margin: 0, paddingLeft: 18, display: "flex", flexDirection: "column", gap: 5 }}>
                {n.points.map((p, j) => <li key={j} style={{ fontSize: 13, color: D.text, lineHeight: 1.5 }}>{p}</li>)}
              </ul>
            </section>
          ))}
        </div>
      </div>
    </div>
  );
}
