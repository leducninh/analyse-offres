/** @type {import('next').NextConfig} */
const version = require("./package.json").version;

// Build pour le module Odoo (npm run build:odoo) : export statique servi par Odoo sous
// /wala_analyse_MEA/static/app. Les routes /api sont mises de côté pendant ce build (scripts/build-odoo.sh) :
// en mode Odoo, le navigateur parle directement à Odoo et génère les Excel lui-même.
const ODOO_BASE = "/wala_analyse_MEA/static/app";
if (process.env.NEXT_PUBLIC_MODE === "odoo") {
  module.exports = {
    reactStrictMode: true,
    output: "export",
    basePath: ODOO_BASE,
    trailingSlash: true,
    images: { unoptimized: true },
    env: { NEXT_PUBLIC_APP_VERSION: version, NEXT_PUBLIC_BASE_PATH: ODOO_BASE },
  };
} else {
const nextConfig = {
  reactStrictMode: true,
  // Numéro de version affiché sur la page de connexion (source unique : package.json).
  env: { NEXT_PUBLIC_APP_VERSION: version },

  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        ],
      },
      {
        source: "/api/(.*)",
        headers: [
          { key: "Access-Control-Allow-Origin", value: process.env.NEXT_PUBLIC_APP_URL || "same-origin" },
          { key: "Access-Control-Allow-Methods", value: "GET, POST, OPTIONS" },
          { key: "Access-Control-Allow-Headers", value: "Content-Type" },
        ],
      },
    ];
  },
};

module.exports = nextConfig;
}
