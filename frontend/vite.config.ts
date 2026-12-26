import basicSsl from "@vitejs/plugin-basic-ssl";
import react from "@vitejs/plugin-react";
import { qrcode } from "vite-plugin-qrcode";
import { defineConfig } from "vitest/config";

const API = process.env.SOTHIX_API ?? "http://127.0.0.1:8000"; // SOTHIX_API: otra API (p. ej. para capturas)

// Solo desarrollo: un recurso lento que retiene el evento «load» para fotografiar la página ya con datos.
const espera = {
  name: "espera-captura",
  configureServer(server: import("vite").ViteDevServer) {
    server.middlewares.use("/espera", (req, res) => {
      const ms = Math.min(60000, Number(new URL(req.url ?? "", "http://x").searchParams.get("ms")) || 5000);
      setTimeout(() => { res.setHeader("content-type", "image/gif"); res.end(Buffer.from("R0lGODlhAQABAAAAACw=", "base64")); }, ms);
    });
  },
};

export default defineConfig({
  // Modo celular en tu red (npm run dev:celular): HTTPS con un certificado propio, porque el navegador del celular solo
  // da la brújula, el giroscopio y el GPS en una conexión segura, y un QR con la dirección para abrirla con la cámara.
  plugins: [react(), espera, ...(process.env.SOTHIX_HTTPS ? [basicSsl(), qrcode()] : [])],
  server: { proxy: { "/api": API } },
  test: { environment: "jsdom", globals: true },
});
