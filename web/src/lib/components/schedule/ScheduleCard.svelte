<script lang="ts">
    import { Card } from "@ftcvanguard/design"
    import type { components } from "#lib/api/v2.js";
    import {onMount} from "svelte";

    type Match = components["schemas"]["Match"]

    const team_number = 6547;

    let {match}: {match: Match} = $props();

    let alliance: "red" | "blue" | undefined = $state();

    onMount(() => {
        if (match.teams.red.some(team => team.number == team_number)) {
            alliance = "red"
        } else if (match.teams.blue.some(team => team.number == team_number)) {
            alliance = "blue"
        } else {
            alliance = undefined
        }
    })
</script>

<Card stripe={alliance} class="w-full hover:bg-control motion-safe:transition-[background-color] duration-300 ease-vd cursor-pointer">
    <div class="flex flex-col justify-between gap-2">
        <div class="flex flex-row justify-between align-middle">
            <p class="font-bold text-xl">{match.name}</p>
            <p class="font-light text-l text-fg-subtle">{match.timestamps.actual === null ? "" : new Date(match.timestamps.actual).toLocaleTimeString(undefined, {
                hour: 'numeric',
                minute: '2-digit',
                hour12: true
            })}</p>
        </div>
        <div class="flex flex-row justify-between">
            <p class="text-alliance-red">{match.teams.red[0].number} & {match.teams.red[1].number}</p>
            <p>vs</p>
            <p class="text-alliance-blue">{match.teams.blue[0].number} & {match.teams.blue[1].number}</p>
        </div>
    </div>
</Card>
