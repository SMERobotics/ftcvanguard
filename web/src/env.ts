import { defineEnvVars } from "@sveltejs/kit/env";

export const variables = defineEnvVars({
    API_SERVER: { public: true, schema: (value) => value || "http://localhost:8000" },
});
