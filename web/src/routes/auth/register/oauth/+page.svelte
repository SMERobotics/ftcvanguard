<script lang="ts">
    import { onMount } from "svelte"
    import { goto } from "$app/navigation"
    import { Button } from "@ftcvanguard/design"
    import { api } from "#lib/api/api.ts"
    import { auth } from "#lib/auth.svelte.ts"
    import type { components } from "#lib/api/v2.d.ts"
    import vanguardLogo from "#lib/assets/vanguardLogo.png"
    import Skeleton from "#lib/components/util/Skeleton.svelte"

    let loading = $state(true)
    let submitting = $state(false)
    let error = $state("")
    let registration = $state<components["schemas"]["Registration"]>()

    onMount(async () => {
        try {
            const { data, error: apiError } = await api.GET("/api/v2/auth/oauth/register", {
                credentials: "include"
            })
            registration = data
            if (!data) error = typeof apiError?.detail === "string" ? apiError.detail : "Unable to load your registration."
        } catch {
            error = "Unable to load your registration."
        } finally {
            loading = false
        }
    })

    $effect(() => {
        if (auth.ready && auth.authenticated) void goto(auth.destination, { replaceState: true })
    })

    async function register() {
        if (submitting) return
        submitting = true
        error = ""
        try {
            const { response, error: apiError } = await api.POST("/api/v2/auth/oauth/register", {
                credentials: "include"
            })
            if (!response.ok) {
                error = typeof apiError?.detail === "string" ? apiError.detail : "Unable to create your account."
                if (response.status === 401) registration = undefined
                return
            }
            await auth.refresh()
            error = auth.error || (auth.authenticated ? "" : "Unable to verify your new session.")
        } catch {
            error = "Unable to create your account."
        } finally {
            submitting = false
        }
    }
</script>

<svelte:head>
    <title>Finish signing up for Vanguard</title>
</svelte:head>

<main class="grid min-h-dvh place-items-center bg-inset px-5 py-10 sm:px-8">
    <section class="w-full max-w-[360px]" aria-labelledby="registration-title" aria-busy={loading}>
        <header class="mb-6 flex items-center justify-center gap-3 select-none">
            <img src={vanguardLogo} class="h-16 w-auto object-fit" alt="">
            <span class="text-4xl font-bold">Vanguard</span>
        </header>

        <h1 id="registration-title" class="mb-4 text-lg font-bold">Vanguard will make an account with the following details</h1>

        {#if loading}
            <div class="grid gap-4" role="status">
                <span class="sr-only">Loading your registration details</span>
                <div class="grid gap-1">
                    <Skeleton width="3rem" />
                    <Skeleton width="55%" height="1.25rem" />
                </div>
                <div class="grid gap-1">
                    <Skeleton width="3rem" />
                    <Skeleton width="75%" height="1.25rem" />
                </div>
                <Skeleton height="2.5rem" />
            </div>
        {:else if registration}
            <form class="grid gap-4" onsubmit={(event) => {
                event.preventDefault()
                void register()
            }}>
                <dl class="grid gap-4 text-base">
                    <div>
                        <dt class="font-medium text-fg-strong">Name</dt>
                        <dd class="break-words text-fg-muted">{registration.full_name || "Unavailable"}</dd>
                    </div>
                    <div>
                        <dt class="font-medium text-fg-strong">Email</dt>
                        <dd class="break-words text-fg-muted">{registration.email}</dd>
                    </div>
                </dl>
                {#if error}
                    <p role="alert" class="text-base text-danger">{error}</p>
                {/if}
                <div class="flex flex-row gap-2 w-full">
                    <Button class="text-base flex-1" size="lg" variant="secondary" href="/auth/login" block>
                        Back
                    </Button>
                    <Button class="text-base flex-1" type="submit" size="lg" variant="primary" loading={submitting} block>
                        {submitting ? "Creating account…" : "Create account"}
                    </Button>
                </div>
            </form>
        {:else}
            <p role="alert" class="mb-4 text-base text-danger">{error}</p>
            <Button class="text-base" size="lg" variant="secondary" href="/auth/login" block>
                Back to sign in
            </Button>
        {/if}
    </section>
</main>
