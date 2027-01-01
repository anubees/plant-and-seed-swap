import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// While developing (npm run dev), send API and photo requests to the Flask app.
// Set API_ORIGIN to your Cloud Run URL, or run Flask locally on port 8080.
const api = process.env.API_ORIGIN || "http://localhost:8080";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": { target: api, changeOrigin: true },
      "/photo": { target: api, changeOrigin: true },
    },
  },
});
