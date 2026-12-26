<script lang="ts">
    import      { ScrollArea } from "bits-ui";
    import ScheduleCard from "#lib/components/schedule/ScheduleCard.svelte"
    import { onMount } from "svelte";
    import { api } from "#lib/api/api.js";
    import type { components } from "#lib/api/v2.d.ts";
	import { Checkbox } from "@ftcvanguard/design";

    let schedule = $state<components["schemas"]["Schedule"]>();
    let failed = $state(false);

    onMount(() => {
        const controller = new AbortController();
        api.GET("/api/v2/schedule", {
            params: { query: { event: "USMOKSKCWM7" } },
            signal: controller.signal,
        })
            .then(({ data, response }) => {
                if (!response.ok) throw new Error(`Schedule API returned HTTP ${response.status}`);
                schedule = data;
            })
            .catch(() => {
                if (!controller.signal.aborted) failed = true;
            });
        return () => controller.abort();
    });

    let leftWidth = $state(30);
    let container: HTMLDivElement;

    let showAll: boolean = $state(false);

    let teamNumber = 6547;

    function startResize(e: PointerEvent) {
        const handle = e.currentTarget as HTMLDivElement;
        handle.setPointerCapture(e.pointerId);
    }

    function resize(e: PointerEvent) {
        const handle = e.currentTarget as HTMLDivElement;
        if (!handle.hasPointerCapture(e.pointerId)) return;

        const { left, width } = container.getBoundingClientRect();
        const handleWidth = handle.offsetWidth;
        const position = e.clientX - left - handleWidth / 2;
        leftWidth = Math.max(25, Math.min(35, (position / (width - handleWidth)) * 100));
    }

</script>

<svelte:head>
    <title>Schedule | Vanguard</title>
</svelte:head>

<div class="flex min-h-0 min-w-0 flex-1 flex-col lg:flex-row" bind:this={container}>
    <div
        class="flex h-3/5 min-h-0 min-w-0 shrink-0 flex-col border-b lg:h-full lg:w-(--schedule-width) lg:border-b-0"
        style={`--schedule-width: calc((100% - 1px) * ${leftWidth / 100})`}
    >
        <div class="w-full bg-chrome p-3 border-b border-b-border-muted">
            <Checkbox bind:checked={showAll} class="text-bold text-2xl" label="Show non-team matches" />
        </div>
        <ScrollArea.Root class="min-h-0 min-w-0 flex-1">
            <ScrollArea.Viewport class="size-full overscroll-contain">
                {#if failed}
                    <p class="p-2 text-center text-fg-subtle" role="alert">Could not load the schedule.</p>
                {:else if !schedule}
                    <p class="p-2 text-center text-fg-subtle" role="status">Loading schedule…</p>
                {:else if schedule.schedule.length === 0}
                    <p class="text-fg-subtle justify-center align-middle text-center">There are no matches for the selected event.</p>
                {:else}
                    <div class="flex flex-col gap-2 p-2 pr-3">
                        {#if showAll}
                            {#each schedule.schedule as match}
                                <ScheduleCard match={match} />
                            {/each}
                        {:else}
                            {#each schedule.schedule as match}
                                {#if match.teams.red.some(team => team.number == teamNumber) || match.teams.blue.some(team => team.number == teamNumber)}
                                    <ScheduleCard match={match} />
                                {/if}
                            {/each}
                        {/if}
                    </div>
                {/if}
            </ScrollArea.Viewport>
            <ScrollArea.Scrollbar orientation="vertical" class="flex w-2 touch-none p-0.5">
                <ScrollArea.Thumb class="flex-1 rounded-full bg-current/30" />
            </ScrollArea.Scrollbar>
        </ScrollArea.Root>
    </div>
    <div class="relative z-10 hidden w-px shrink-0 touch-none cursor-col-resize bg-border after:absolute after:inset-y-0 after:-inset-x-1 lg:block" role="separator" aria-label="Resize panels" aria-orientation="vertical" onpointerdown={startResize} onpointermove={resize}></div>
    <div class="flex min-h-0 min-w-0 flex-1 overflow-auto bg-chrome justify-center items-center">
        u won the match yayyy
    </div>
</div>
