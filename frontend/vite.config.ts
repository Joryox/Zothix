import basicSsl from "@vitejs/plugin-basic-ssl";
import react from "@vitejs/plugin-react";
import { qrcode } from "vite-plugin-qrcode";
import { defineConfig } from "vitest/config";

const API = process.env.SOTHIX_API ?? "http://127.0.0.1:8000"; // SOTHIX_API: otra API (p. ej. para capturas)

// Solo desarrollo: un recurso lento que retiene el evento «load» para fotografiar la página ya con datos.
const espera = {
  name: "espera-captura",
  configureServer(server: import("vite").ViteDevServer) {
    server.middlewares.use("/espera", (_req, res) => {
      setTimeout(() => { res.setHeader("content-type", "image/gif"); res.end(Buffer.from("R0lGODlhAQABAAAAACw=", "base64")); }, 5000);
    });
  },
};

export default defineConfig({
  // Modo celular en tu red (npm run dev:celular): HTTPS con un certificado propio, porque el navegador del celular solo
  // da la brújula, el giroscopio y el GPS en una conexión segura, y un QR con la dirección para abrirla con la cámara.
  plugins: [react(), espera, ...(process.env.SOTHIX_HTTPS ? [basicSsl(), qrcode()] : [])],
  server: { proxy: { "/api": API } },
  // `make celular` (scripts/celular.sh): «vite preview» detrás de un túnel de Cloudflare.
  preview: {
    allowedHosts: [".trycloudflare.com"], // Vite rechaza los nombres que no conoce; este es el del túnel
    // Con SOTHIX_TUNEL=1 solo se reenvía la API pública (/api/v1); el admin de Django (/api/admin) no sale por el túnel.
    proxy: process.env.SOTHIX_TUNEL ? { "/api/v1": { target: API, changeOrigin: true } } : undefined,
  },
  test: { environment: "jsdom", globals: true },
});
