<script lang="ts">

    import {onMount} from "svelte";
    import {api} from "#lib/api/api.ts";
    import {auth} from "#lib/auth.svelte.ts";
	import { Button, Spinner } from "@ftcvanguard/design";
    import {goto} from "$app/navigation";

    let loggingOut = $state(true)
    let error: string = $state("")

    async function logOut(): Promise<void> {
        loggingOut = true
        error = ""
        try {
            const { response } = await api.POST("/api/v2/auth/logout", {
                credentials: "include"
            })
            if (!response.ok) {
                error = "Error logging out."
                return
            }
            auth.clear()
            await goto("/auth/login", { replaceState: true })
        } catch {
            error = "Error logging out."
        } finally {
            loggingOut = false
        }
    }

    onMount(async () => {
        await logOut()
    })
</script>
<div class="flex min-h-dvh bg-inset w-full items-center align-middle justify-center">
    {#if loggingOut}
        <div class="flex flex-row gap-2 align-middle items-center">
            <Spinner />
            <p class="text-fg font-bold">Logging out</p>
        </div>
    {:else if error != ""}
        <div class="flex flex-col gap-2 align-middle items-center">
            <p class="text-danger">{error}</p>
            <Button size="lg" onclick={logOut}>Try again</Button>
        </div>
    {/if}
</div>
