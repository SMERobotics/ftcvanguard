<script lang="ts">
    import { Button, Input } from "@ftcvanguard/design"
    import { API_SERVER } from "$app/env/public";
    import { goto } from "$app/navigation";
    import vanguardLogo from "#lib/assets/vanguardLogo.png"
    import { api } from "#lib/api/api.ts"
    import { auth } from "#lib/auth.svelte.ts"

    let username: string = $state("")
    let fullName: string = $state("")
    let password: string = $state("")
    let passwordConfirm: string = $state("")

    let error: string = $state("")
    let loading: boolean = $state(false)

    $effect(() => {
        if (auth.ready && auth.authenticated) void goto(auth.destination, { replaceState: true })
    })

    async function register(): Promise<void> {
        error = ""
        if (password != passwordConfirm) {
            error = "Passwords do not match"
            return;
        }
        try {
            loading = true
            const { response, error: apiError } = await api.POST("/api/v2/auth/register", {
                body: { username, password, full_name: fullName },
                credentials: "include"
            })

            if (!response.ok) {
                error = typeof apiError?.detail === "string" ? apiError.detail : "Unable to register."
                loading = false
                return
            }

            await auth.refresh()
            error = auth.error || (auth.authenticated ? "" : "Unable to verify your new session.")
        } catch (e) {
            console.error(e)
            error = e instanceof Error ? e.message : "Unable to register."
            loading = false
            return;
        }
        loading = false
    }
</script>

<svelte:head>
    <title>Register for Vanguard</title>
</svelte:head>

<main class="flex min-h-dvh bg-inset">
    <section class="grid w-full place-items-center px-5 py-10 sm:px-8" aria-labelledby="login-title">
        <div class="w-full max-w-[360px]">
            <header class="mb-6 flex items-center justify-center gap-3 select-none">
                <img src={vanguardLogo} class="object-fit h-16 w-auto" alt="vanguard logo">
                <h1 id="login-title" class="text-4xl font-bold">Vanguard</h1>
            </header>
            <form class="flex w-full flex-col gap-4" onsubmit={(event) => {
                event.preventDefault()
                void register()
            }}>
                <div class="grid gap-1">
                    <label for="full-name" class="text-base font-medium text-fg-strong">Name</label>
                    <Input id="full-name" name="full_name" autocomplete="name" size="lg" wrapperClass="bg-canvas text-base" required bind:value={fullName} placeholder="John Smith"/>
                </div>
                <div class="grid gap-1">
                    <label for="email" class="text-base font-medium text-fg-strong">Email</label>
                    <Input id="email" name="email" type="email" autocomplete="username" size="lg" wrapperClass="bg-canvas text-base" placeholder="you@example.com" required bind:value={username} />
                </div>
                <div class="grid gap-1">
                    <label for="password" class="text-base font-medium text-fg-strong">Password</label>
                    <Input id="password" name="password" type="password" autocomplete="new-password" size="lg" wrapperClass="bg-canvas text-base" placeholder="••••••••" required bind:value={password} />
                </div>
                <div class="grid gap-1">
                    <label for="password-confirm" class="text-base font-medium text-fg-strong">Confirm password</label>
                    <Input id="password-confirm" name="password_confirm" type="password" autocomplete="new-password" placeholder="••••••••" size="lg" wrapperClass="bg-canvas text-base" required bind:value={passwordConfirm} />
                </div>
                {#if error}
                    <p role="alert" class="text-base text-danger">{error}</p>
                {/if}
                <Button class="text-base" type="submit" size="lg" variant="primary" disabled={loading} block>
                    {#if loading}
                        Creating account...
                    {:else}
                        Create account
                    {/if}
                </Button>
            </form>
            <div class="my-5 flex items-center gap-2 text-base text-fg-muted">
                <span class="h-px flex-1 bg-border" aria-hidden="true"></span>
                <span>or</span>
                <span class="h-px flex-1 bg-border" aria-hidden="true"></span>
            </div>
            <div class="flex flex-col gap-2">
                <Button class="text-base" size="lg" variant="secondary" block href="{API_SERVER}/api/v2/auth/oauth/google">
                    <svg class="size-4 shrink-0" viewBox="0 0 48 48" aria-hidden="true">
                        <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"></path>
                        <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"></path>
                        <path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"></path>
                        <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"></path>
                    </svg>
                    Continue with Google
                </Button>
                <Button class="text-base" size="lg" variant="secondary" block href="{API_SERVER}/api/v2/auth/oauth/github">
                    <svg class="size-4 shrink-0" fill="currentColor" viewBox="0 0 16 16" aria-hidden="true">
                        <path d="M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01-.27.38.01.53.34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z"/>
                    </svg>
                    Continue with GitHub
                </Button>
            </div>
            <p class="mt-6 text-base text-fg-muted">
                Already have an account? <a href="/auth/login" class="text-accent hover:underline">Sign in</a>
            </p>
        </div>
    </section>
</main>
