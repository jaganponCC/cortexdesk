import vue from "@vitejs/plugin-vue";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";
import { defineConfig } from "vite";
import vuetify from "vite-plugin-vuetify";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const outDir = path.resolve(__dirname, "../helpdesk/public/ticket_hub");
const wwwDir = path.resolve(__dirname, "../helpdesk/www/ticket_hub");

export default defineConfig({
  base: "/assets/helpdesk/ticket_hub/",
  plugins: [
    vue(),
    vuetify({ autoImport: true }),
    {
      name: "ticket-hub-www-manifest",
      closeBundle() {
        const manifestPath = path.join(outDir, ".vite", "manifest.json");
        if (!fs.existsSync(manifestPath)) return;

        const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf-8"));
        const entry = manifest["index.html"];
        if (!entry) return;

        const hubManifest = {
          js: entry.file,
          css: (entry.css || [])[0] || null,
        };

        fs.mkdirSync(wwwDir, { recursive: true });
        fs.writeFileSync(
          path.join(outDir, "hub-manifest.json"),
          JSON.stringify(hubManifest, null, 2)
        );

        const wwwTemplate = `<!DOCTYPE html>
<html lang="{{ boot.lang or 'en' }}" dir="{{ boot.dir or 'ltr' }}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <link rel="icon" href="/assets/helpdesk/desk/favicon.png" />
  <title>CortexDesk</title>
  {% if hub_manifest.css %}
  <link rel="stylesheet" href="/assets/helpdesk/ticket_hub/{{ hub_manifest.css }}" />
  {% endif %}
</head>
<body>
  <div id="ticket-app-root"></div>
  <script>window.boot = {{ boot | tojson }};</script>
  <script type="module" src="/assets/helpdesk/ticket_hub/{{ hub_manifest.js }}"></script>
</body>
</html>
`;
        fs.writeFileSync(path.join(wwwDir, "index.html"), wwwTemplate);
      },
    },
  ],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "src"),
    },
  },
  build: {
    outDir,
    emptyOutDir: true,
    manifest: true,
    rollupOptions: {
      input: path.resolve(__dirname, "index.html"),
    },
  },
  server: {
    port: 8081,
    proxy: {
      "^/(api|assets|files|private)": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
