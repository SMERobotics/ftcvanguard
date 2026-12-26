import { api } from "#lib/api/api.ts"
import type { components } from "#lib/api/v2.d.ts"

class AuthState {
    user = $state<components["schemas"]["UserPublic"] | null>(null)
    initialized = $state(false)
    loading = $state(false)
    error = $state("")
    #request: AbortController | null = null

    get authenticated() {
        return this.user !== null
    }

    get ready() {
        return this.initialized && !this.loading && !this.error
    }

    get destination() {
        if (!this.authenticated) return "/auth/login"
        return this.user?.team_number == null ? "/auth/register/onboard" : "/dash"
    }

    async refresh() {
        this.#request?.abort()
        const request = new AbortController()
        this.#request = request
        this.loading = true
        this.error = ""

        try {
            const { data, response } = await api.GET("/api/v2/auth/session", {
                credentials: "include",
                cache: "no-store",
                signal: request.signal
            })

            if (this.#request !== request) return
            if (data) this.user = data
            else if (response.status === 401) this.user = null
            else throw new Error("Session check failed")
        } catch {
            if (this.#request === request) {
                this.error = "Unable to check your session. Reload the page to try again."
            }
        } finally {
            if (this.#request === request) {
                this.#request = null
                this.initialized = true
                this.loading = false
            }
        }
    }

    async initialize() {
        if (!this.initialized && !this.loading) await this.refresh()
    }

    clear() {
        this.#request?.abort()
        this.#request = null
        this.user = null
        this.initialized = true
        this.loading = false
        this.error = ""
    }
}

export const auth = new AuthState()
