import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Při vývoji (npm run dev) se volání /api posílají na běžící backend.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://localhost:8000" } },
});
