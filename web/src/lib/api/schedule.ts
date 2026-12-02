import { API_SERVER } from "$app/env/public";
import type { components } from "#lib/api/v2.d.ts";

export async function getSchedule(event: string, signal: AbortSignal) {
    const url = new URL("/api/v2/schedule", API_SERVER);
    url.searchParams.set("event", event);
    const response = await fetch(url, { signal });
    if (!response.ok) throw new Error(`Schedule API returned HTTP ${response.status}`);

    return (await response.json()) as components["schemas"]["Schedule"];
}
