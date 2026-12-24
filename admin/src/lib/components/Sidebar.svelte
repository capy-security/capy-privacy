<script lang="ts">
	import { page } from '$app/state';
	import { resolve } from '$app/paths';
	import type { RouteId } from '$app/types';
	import Icon from '$lib/components/Icon.svelte';
	import type { IconName } from '$lib/icons';

	/** Static nav targets only (no dynamic `[param]` routes). */
	export type NavHref = Extract<
		RouteId,
		| '/'
		| '/domains'
		| '/policies'
		| '/client-ips'
		| '/metrics'
		| '/statistics'
		| '/users'
		| '/configuration'
		| '/database'
		| '/blocklists'
		| '/profile'
	>;

	export type NavItem = {
		icon: IconName;
		label: string;
		href: NavHref;
	};

	interface Props {
		expanded: boolean;
		mainItems: NavItem[];
		bottomItems?: NavItem[];
		onToggle: () => void;
	}

	let { expanded, mainItems, bottomItems = [], onToggle }: Props = $props();

	function isActive(href: string): boolean {
		const path = page.url.pathname.replace(/\/+$/, '') || '/';
		const target = href.replace(/\/+$/, '') || '/';
		if (target === '/') return path === '/';
		return path === target || path.startsWith(`${target}/`);
	}
</script>

{#if expanded}
	<button
		type="button"
		class="fixed inset-x-0 bottom-0 z-40 bg-[color:var(--shell-overlay-soft)] backdrop-blur-[2px]"
		style:top="var(--shell-top)"
		aria-label="Close navigation"
		onclick={onToggle}
	></button>
{/if}

<aside
	class="fixed bottom-0 left-0 z-40 flex flex-col overflow-hidden border-r border-[color:var(--shell-border)] bg-[color:var(--shell-surface)] backdrop-blur-xl transition-[width] duration-300 ease-out"
	style:top="var(--shell-top)"
	style:width={expanded ? '16rem' : 'var(--shell-rail)'}
	aria-label="Main navigation"
>
	<nav class="shell-sidebar-nav flex flex-1 flex-col gap-1 py-2">
		{#each mainItems as item (item.href)}
			{@const active = isActive(item.href)}
			<a
				href={resolve(item.href)}
				onclick={() => {
					if (expanded) onToggle();
				}}
				class="nav-link mx-2 flex h-10 items-center rounded-lg text-sm transition-[color,background,box-shadow] duration-200 {active
					? 'nav-link-active text-[color:var(--shell-accent)]'
					: 'text-[color:var(--shell-muted)] hover:bg-[color:var(--shell-hover)] hover:text-[color:var(--shell-text)]'}"
				title={item.label}
			>
				<span
					class="flex h-10 shrink-0 items-center justify-center"
					style:width="calc(var(--shell-rail) - 1rem)"
				>
					<Icon name={item.icon} class="h-5 w-5" />
				</span>
				<span
					class="min-w-0 truncate pr-3 font-medium transition-opacity duration-200 {expanded
						? 'opacity-100'
						: 'pointer-events-none opacity-0'} {active ? 'font-semibold' : ''}"
				>
					{item.label}
				</span>
			</a>
		{/each}
	</nav>

	{#if bottomItems.length > 0}
		<nav
			class="flex shrink-0 flex-col gap-1 border-t border-[color:var(--shell-border)] py-2"
			aria-label="Admin"
		>
			{#each bottomItems as item (item.href)}
				{@const active = isActive(item.href)}
				<a
					href={resolve(item.href)}
					onclick={() => {
						if (expanded) onToggle();
					}}
					class="nav-link mx-2 flex h-10 items-center rounded-lg text-sm transition-[color,background,box-shadow] duration-200 {active
						? 'nav-link-active text-[color:var(--shell-accent)]'
						: 'text-[color:var(--shell-muted)] hover:bg-[color:var(--shell-hover)] hover:text-[color:var(--shell-text)]'}"
					title={item.label}
				>
					<span
						class="flex h-10 shrink-0 items-center justify-center"
						style:width="calc(var(--shell-rail) - 1rem)"
					>
						<Icon name={item.icon} class="h-5 w-5" />
					</span>
					<span
						class="min-w-0 truncate pr-3 font-medium transition-opacity duration-200 {expanded
							? 'opacity-100'
							: 'pointer-events-none opacity-0'} {active ? 'font-semibold' : ''}"
					>
						{item.label}
					</span>
				</a>
			{/each}
		</nav>
	{/if}
</aside>

<style>
	.nav-link-active {
		background: linear-gradient(
			135deg,
			color-mix(in srgb, var(--shell-accent) 22%, transparent),
			color-mix(in srgb, var(--shell-accent) 8%, transparent)
		);
		box-shadow:
			inset 0 0 0 1px color-mix(in srgb, var(--shell-accent) 28%, transparent),
			0 0 18px color-mix(in srgb, var(--shell-accent) 10%, transparent);
		backdrop-filter: blur(10px);
		-webkit-backdrop-filter: blur(10px);
	}
</style>
