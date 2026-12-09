import path from "node:path";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const rawApiPublicBaseUrl = process.env.API_PUBLIC_BASE_URL ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@": path.resolve(import.meta.dirname, "./src"),
    },
  },
  define: {
    // Public parameter only (environment-contract.md). Never inject secrets or VITE_* credentials.
    __DOCUFLOW_API_PUBLIC_BASE_URL__: JSON.stringify(rawApiPublicBaseUrl),
  },
  build: {
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [
            { name: "vendor-pdf", test: /node_modules[\\/](react-pdf|pdfjs-dist)/ },
            { name: "vendor-charts", test: /node_modules[\\/](recharts|d3-|victory-vendor)/ },
            { name: "vendor-tanstack", test: /node_modules[\\/]@tanstack/ },
            { name: "vendor-radix", test: /node_modules[\\/](radix-ui|@radix-ui)/ },
          ],
        },
      },
    },
  },
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
  },
  preview: {
    host: "127.0.0.1",
    port: 4173,
    strictPort: true,
  },
});
