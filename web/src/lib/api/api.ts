import { API_SERVER } from "$app/env/public";
import createClient from "openapi-fetch";
import type { paths } from "./v2";

export const api = createClient<paths>({ baseUrl: API_SERVER });
