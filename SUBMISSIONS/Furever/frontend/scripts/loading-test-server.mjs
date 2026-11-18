// Local-only controlled backend for manually checking loading lifecycles. Run from frontend:
// node scripts/loading-test-server.mjs. No real registry data is read or written.
import { createServer } from "vite";
import react from "@vitejs/plugin-react";

const question = {
  kind: "emergency_screen",
  prompt: "Is your dog showing any of the following right now?",
  options: [{ symptom_id: "seizure", label: "Seizure", lay_description: "Uncontrolled shaking." }],
};

const server = await createServer({
  configFile: false,
  root: process.cwd(),
  server: { host: "127.0.0.1", port: 5176, strictPort: true },
  plugins: [react(), {
    name: "loading-lifecycle-test-backend",
    configureServer(vite) {
      vite.middlewares.use((req, res, next) => {
        if (req.url?.startsWith("/api/registry/dogs/")) {
          setTimeout(() => {
            res.statusCode = 404;
            res.setHeader("Content-Type", "application/json");
            res.end(JSON.stringify({ detail: { code: "test_not_found", message: "The test passport could not be found." } }));
          }, 6000);
          return;
        }
        if (req.url === "/api/registry/sightings") {
          req.resume();
          req.on("end", () => setTimeout(() => {
            res.setHeader("Content-Type", "application/json");
            res.end(JSON.stringify({ state: "preview", dog_confidence: .9, health_observation_summary: "No health observation will be saved until a separate observation review is completed.", message: "Review this photo and privacy choice, then confirm to create the passport." }));
          }, 6000));
          return;
        }
        if (req.url === "/api/registry/match") {
          req.resume();
          req.on("end", () => setTimeout(() => {
            res.setHeader("Content-Type", "application/json");
            res.end(JSON.stringify({ state: "new_or_uncertain", message: "No safe identity match was found.", threshold: .72, dog_confidence: .9, candidates: [] }));
          }, 2500));
          return;
        }
        if (!req.url?.startsWith("/api/triage/sessions")) return next();
        let body = "";
        req.on("data", (part) => { body += part; });
        req.on("end", () => {
          const payload = JSON.parse(body || "{}");
          const mode = payload.registry_dog_id?.slice(-1) || "5";
          const isScreen = req.url.endsWith("/screen");
          const delay = isScreen ? 6000 : mode === "2" ? 2500 : mode === "3" ? 25000 : 30;
          setTimeout(() => {
            res.setHeader("Content-Type", "application/json");
            if (mode === "4" || isScreen) {
              res.statusCode = 503;
              res.end(JSON.stringify({ detail: { code: "test_failure", message: "The test request could not finish." } }));
              return;
            }
            res.end(JSON.stringify({ session_id: "00000000-0000-0000-0000-000000000005", urgency: "monitor_at_home", is_complete: false, pending_question: question, result: null, registry_context: null }));
          }, delay);
        });
      });
    },
  }],
});

await server.listen();
server.printUrls();
