import createClient from "openapi-fetch"
import type { paths } from "./v2.d.ts"

export const API_SERVER = process.env.EXPO_PUBLIC_API_SERVER

export const api = createClient<paths>({
    baseUrl: API_SERVER,
    credentials: "include",
    headers: {
        "X-Vanguard-Client": "mobile"
    }
})