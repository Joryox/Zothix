import basicSsl from "@vitejs/plugin-basic-ssl";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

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
  // Modo celular (npm run dev:celular): HTTPS con un certificado propio, porque el navegador del celular solo da
  // la brújula, el giroscopio y el GPS en una conexión segura. El modo normal sigue en http://127.0.0.1.
  plugins: [react(), espera, ...(process.env.SOTHIX_HTTPS ? [basicSsl()] : [])],
  server: { proxy: { "/api": process.env.SOTHIX_API ?? "http://127.0.0.1:8000" } },  // SOTHIX_API: otra API (p. ej. capturas)
  test: { environment: "jsdom", globals: true },
});
