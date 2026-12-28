import { api } from "./api/api"
import type { components } from "./api/v2.d.ts"

export type User = components["schemas"]["UserPublic"]
export type Registration = components["schemas"]["Registration"]

export function assertSuccess(response: Response, error: unknown): void {
    if (response.ok) return;

    const detail = (
        error as { detail?: unknown } | undefined
    )?.detail

    throw new Error(
        typeof detail === "string" ? detail : `Request failed (${response.status}`
    )
}

export async function getSession(): Promise<User | null> {
    const { data, error, response } = await api.GET(
        "/api/v2/auth/session"
    );

    if (response.status === 401) return null;

    assertSuccess(response, error)

    if (!data) {
        throw new Error("Missing session data")
    }

    return data
}

export async function signIn(
    username: string,
    password: string,
): Promise<void> {
    const { response, error } = await api.POST(
        "/api/v2/auth/token",
        {
            headers: {
                "Content-Type": "application/x-www-form-urlencoded",
            },
            body: {
                username,
                password,
                scope: ""
            }
        }
    )

    assertSuccess(response, error)
}

export async function logOut(): Promise<void> {
    const { response, error } = await api.POST("/api/v2/auth/logout");

    assertSuccess(response, error)
}

export async function register(
    body: components["schemas"]["PasswordRegistration"],
): Promise<void> {
    const { response, error } = await api.POST(
        "/api/v2/auth/register",
        { body }
    )
}

export async function onboard(teamNumber: number): Promise<void> {
    const { response, error } = await api.POST("/api/v2/auth/register/onboard", {
        body: {
            team_number: teamNumber,
        }
    })
}