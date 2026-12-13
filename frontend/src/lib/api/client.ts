import createClient from "openapi-fetch";
import type { paths } from "./schema";

// Toujours la même origine : /api est relayé vers FastAPI (proxy Vite en dev, nginx en prod).
export const api = createClient<paths>({ baseUrl: "/api" });
