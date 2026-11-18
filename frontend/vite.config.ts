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
  plugins: [react(), espera],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  test: { environment: "jsdom", globals: true },
});
