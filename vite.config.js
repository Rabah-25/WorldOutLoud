import { defineConfig } from "vite";
import { lstatSync, realpathSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const repository = realpathSync(fileURLToPath(new URL(".", import.meta.url)));
const dashboard = join(repository, "dashboard");
const dist = join(repository, "dist");

export default defineConfig(({ command }) => {
  if (command === "build") {
    const output = lstatSync(dist, { throwIfNoEntry: false });
    if (output && (!output.isDirectory() || realpathSync(dist) !== dist)) {
      throw new Error("Dashboard build output must be a local dist directory.");
    }
  }

  return {
    root: dashboard,
    publicDir: join(dashboard, "public"),
    cacheDir: join(repository, "tmp", "vite-cache"),
    // The production CSP allows same-origin audio worklets, not data URLs.
    build: { outDir: dist, emptyOutDir: true, assetsInlineLimit: 0 },
    server: {
      host: "127.0.0.1",
      proxy: {
        "/api": {
          target: "http://127.0.0.1:8001",
          changeOrigin: true,
        },
      },
    },
  };
});
