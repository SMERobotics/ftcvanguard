import { getSchedule } from "#lib/api/api.server.js";
import type { PageServerLoad } from "./$types";

export const load: PageServerLoad = async () => ({
    schedule: await getSchedule("USMOKSKCWM7"),
});
