<script lang="ts">
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import { auth } from '#lib/auth.svelte.ts';
	import vanguardLogo from '#lib/assets/vanguardLogo.png';
	import { Button, IconButton, Select } from '@ftcvanguard/design';
	import { Menu, PanelLeftClose, PanelLeftOpen } from '@lucide/svelte';
	import { MediaQuery } from 'svelte/reactivity';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();

	const events = [
		{ value: 'USMOKSKCWLT', label: 'KC West League Tournament' },
		{ value: 'USMOKSKCMM4', label: 'Piper Meet @ 1PM' }
	];
	let eventID = $state(events[0].value);

	const mobile = new MediaQuery('(width < 48rem)');
	const narrow = new MediaQuery('(width < 72rem)');
	let sidebar = $state<HTMLElement>();
	let collapsed = $derived(!mobile.current && narrow.current);
	const toggleLabel = $derived(collapsed ? 'Expand sidebar' : 'Collapse sidebar');
	let ready = $derived(auth.ready && auth.destination === '/dash');
	const navItem = 'h-9 justify-start px-2.5 max-md:h-11';

	$effect(() => {
		if (auth.ready && !ready) void goto(auth.destination, { replaceState: true });
	});
</script>

{#if ready}
	<div class="flex h-dvh select-none">
		<aside
			id="sidebar"
			bind:this={sidebar}
			popover={mobile.current ? 'auto' : undefined}
			class="m-0 h-full shrink-0 flex-col border-r bg-chrome text-fg backdrop:bg-backdrop open:flex motion-safe:transition-[width,translate] max-md:w-60 md:flex max-md:starting:-translate-x-full {collapsed
				? 'w-13'
				: 'w-48'}"
		>
			<div class="flex h-11 shrink-0 items-center justify-between overflow-hidden border-b px-2">
				{#if !collapsed}
					<h1 class="flex items-center gap-2 font-bold">
						<img src={vanguardLogo} alt="" class="h-8" />
						Vanguard
					</h1>
				{/if}
				{#if mobile.current}
					<IconButton
						popovertarget="sidebar"
						variant="ghost"
						icon="x"
						label="Close sidebar"
						size="lg"
						tooltip={false}
					/>
				{:else}
					<Button
						variant="ghost"
						class="size-9 p-0"
						aria-label={toggleLabel}
						title={toggleLabel}
						aria-controls="dashboard-nav"
						aria-expanded={!collapsed}
						onclick={() => (collapsed = !collapsed)}
					>
						{#if collapsed}<PanelLeftOpen size={17} />{:else}<PanelLeftClose size={17} />{/if}
					</Button>
				{/if}
			</div>
			<nav id="dashboard-nav" aria-label="Dashboard" class="flex flex-1 flex-col justify-between p-2">
				<Button
					variant="ghost"
					leadingIcon="calendar"
					href={resolve('/dash/schedule')}
					aria-current={page.route.id === '/dash/schedule' ? 'page' : undefined}
					title={collapsed ? 'Schedule' : undefined}
					class="{navItem} aria-[current=page]:bg-accent-muted aria-[current=page]:text-accent"
					onclick={() => mobile.current && sidebar?.hidePopover()}
				>
					<span class:sr-only={collapsed}>Schedule</span>
				</Button>
				<Button
					variant="ghost"
					leadingIcon="log-out"
					onclick={() => goto("/auth/logout")}
					title={collapsed ? 'Logout' : undefined}
					class="{navItem} hover:text-danger"
				>
					<span class:sr-only={collapsed}>Logout</span>
				</Button>
			</nav>
		</aside>

		<div class="flex min-w-0 flex-1 flex-col">
			<header class="flex h-11 shrink-0 items-center gap-2 border-b bg-chrome px-2">
				{#if mobile.current}
					<Button
						popovertarget="sidebar"
						variant="ghost"
						class="size-10 p-0"
						aria-label="Open sidebar"
					>
						<Menu size={18} />
					</Button>
				{/if}
				<Select
					class="mx-auto h-7 min-w-0 md:w-2/5"
					items={events}
					bind:value={eventID}
					aria-label="Event"
				/>
			</header>
			{@render children()}
		</div>
	</div>
{:else if auth.error}
	<p role="alert" class="p-4">{auth.error}</p>
{/if}
