import { error as httpError } from "@sveltejs/kit";
import { API_SERVER } from "$app/env/private";
import createClient from "openapi-fetch";
import type { paths } from "#lib/api/v2.d.ts";

export async function getSchedule(event: string) {
    const client = createClient<paths>({ baseUrl: API_SERVER });
    const { data, response } = await client.GET("/api/v2/schedule", {
        params: { query: { event } },
    });

    if (!data) httpError(502, `Schedule API returned HTTP ${response.status}`);
    return data;
}
