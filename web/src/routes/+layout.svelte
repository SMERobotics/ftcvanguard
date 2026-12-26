<script lang="ts">
    import './layout.css';
    import favicon from '#lib/assets/favicon.png';
    import type { LayoutProps } from './$types';
    import {onMount} from "svelte";
    import {auth} from "#lib/auth.svelte.ts";

    let { children }: LayoutProps = $props();

    onMount(() => {
        auth.initialize();
    })
</script>

<svelte:head>
    <link rel="icon" type="image/png" sizes="64x64" href={favicon} />
</svelte:head>

{@render children()}
