import { defineConfig } from "vite";

export default defineConfig({
  // The production CSP allows same-origin audio worklets, not data URLs.
  build: { assetsInlineLimit: 0 },
  server: {
    host: "127.0.0.1",
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8001",
        changeOrigin: true,
      },
    },
  },
});
