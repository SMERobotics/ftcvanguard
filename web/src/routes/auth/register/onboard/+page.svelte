<script lang="ts">
    import { goto } from "$app/navigation"
    import { Button, Input, Spinner } from "@ftcvanguard/design"
    import { api } from "#lib/api/api.ts"
    import { auth } from "#lib/auth.svelte.ts"
    import vanguardLogo from "#lib/assets/vanguardLogo.png"

    let teamNumber = $state("")
    let submitting = $state(false)
    let saved = $state(false)
    let error = $state("")
    let invalid = $state(false)
    let input = $state<HTMLInputElement | null>(null)
    let needsTeam = $derived(auth.authenticated && auth.user?.team_number == null)

    $effect(() => {
        if (auth.ready && !needsTeam) void goto(auth.destination, { replaceState: true })
    })

    async function saveTeam() {
        if (submitting) return
        error = ""
        invalid = false

        const entry = teamNumber.trim()
        const number = Number(entry)
        if (!saved && (!/^\d+$/.test(entry) || number < 1 || number > 2_147_483_647)) {
            invalid = true
            error = "Enter a valid FTC team number."
            input?.focus()
            return
        }

        submitting = true
        try {
            if (!saved) {
                const { response, error: apiError } = await api.POST("/api/v2/auth/register/onboard", {
                    credentials: "include",
                    body: { team_number: number }
                })
                if (!response.ok) {
                    if (response.status === 401) auth.clear()
                    error = typeof apiError?.detail === "string" ? apiError.detail : "Couldn’t save your team number. Try again."
                    return
                }
                saved = true
            }

            await auth.refresh()
            if (auth.error || needsTeam) {
                error = "Your team number was saved. Try continuing again."
            }
        } catch {
            error = "Couldn’t save your team number. Try again."
        } finally {
            submitting = false
        }
    }
</script>

<svelte:head>
    <title>Set your team number | Vanguard</title>
</svelte:head>

<main class="grid min-h-dvh place-items-center bg-inset px-5 py-10">
    <section class="w-full max-w-[360px]" aria-labelledby="team-title">
        <header class="mb-6 flex items-center gap-3">
            <img src={vanguardLogo} class="h-10 w-auto" alt="">
            <span class="text-2xl font-bold">Vanguard</span>
        </header>

        <h1 id="team-title" class="mb-4 text-xl font-bold">Set your team number</h1>

        {#if needsTeam}
            <form class="grid gap-4" aria-busy={submitting} onsubmit={(event) => {
                event.preventDefault()
                void saveTeam()
            }}>
                <div class="grid gap-1">
                    <label for="team-number" class="font-medium text-fg-strong">FTC team number</label>
                    <Input id="team-number" name="team_number" type="text" inputmode="numeric" size="lg"
                        wrapperClass="bg-canvas" class="tabular-nums" placeholder="12345"
                        required readonly={saved || submitting} {invalid}
                        aria-describedby={error ? "team-error" : undefined}
                        bind:ref={input} bind:value={teamNumber} />
                </div>
                {#if error}
                    <p id="team-error" role="alert" class="text-danger">{error}</p>
                {/if}
                <Button type="submit" size="lg" variant="primary" loading={submitting} disabled={submitting} block>
                    {submitting ? (saved ? "Opening dashboard…" : "Saving team number…") : (saved ? "Continue to dashboard" : "Save team number")}
                </Button>
            </form>
        {:else if auth.error}
            <p role="alert" class="mb-4 text-danger">{auth.error}</p>
            <Button size="lg" variant="secondary" onclick={() => auth.refresh()} block>Retry session check</Button>
        {:else}
            <div role="status" class="flex min-h-24 items-center gap-2 text-fg-muted">
                <Spinner />
                {auth.ready ? "Redirecting…" : "Checking your session…"}
            </div>
        {/if}
    </section>
</main>
