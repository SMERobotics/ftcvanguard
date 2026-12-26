<script lang="ts">
    import { goto } from "$app/navigation"
    import { auth } from "#lib/auth.svelte.ts"

    $effect(() => {
        if (auth.ready) void goto(auth.destination, { replaceState: true })
    })
</script>

{#if auth.error}
    <p role="alert" class="p-4">{auth.error}</p>
{/if}
