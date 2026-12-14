<script lang="ts">
	import { useQueryClient } from '@tanstack/svelte-query';
	import Icon from '$lib/components/Icon.svelte';
	import ProfileMenu from '$lib/components/ProfileMenu.svelte';

	interface Props {
		title: string;
		sidebarExpanded: boolean;
		onToggleSidebar: () => void;
	}

	let { title, sidebarExpanded, onToggleSidebar }: Props = $props();

	const queryClient = useQueryClient();
	let refreshing = $state(false);

	function goBack() {
		history.back();
	}

	function goForward() {
		history.forward();
	}

	async function refresh() {
		if (refreshing) return;
		refreshing = true;
		try {
			await queryClient.invalidateQueries();
		} finally {
			refreshing = false;
		}
	}
</script>

<header
	class="fixed inset-x-0 top-0 z-[110] box-border flex items-center gap-2 border-b border-[color:var(--shell-border)] bg-[color:var(--shell-surface-strong)] pr-3 backdrop-blur-xl sm:pr-4"
	style:height="var(--shell-top)"
>
	<div class="flex shrink-0 items-center justify-center" style:width="var(--shell-rail)">
		<button
			type="button"
			onclick={onToggleSidebar}
			class="flex h-9 w-9 items-center justify-center rounded-lg text-[color:var(--shell-text)] transition-colors hover:bg-[color:var(--shell-accent-soft)] hover:text-[color:var(--shell-accent)]"
			aria-label={sidebarExpanded ? 'Collapse navigation' : 'Expand navigation'}
			aria-expanded={sidebarExpanded}
			title="Menu"
		>
			<Icon name={sidebarExpanded ? 'close' : 'menu'} />
		</button>
	</div>

	<div class="flex items-center gap-0.5">
		<button
			type="button"
			onclick={goBack}
			class="flex h-9 w-9 items-center justify-center rounded-lg text-[color:var(--shell-muted)] transition-colors hover:bg-[color:var(--shell-hover)] hover:text-[color:var(--shell-text)]"
			title="Back"
			aria-label="Go back"
		>
			<Icon name="back" />
		</button>
		<button
			type="button"
			onclick={goForward}
			class="flex h-9 w-9 items-center justify-center rounded-lg text-[color:var(--shell-muted)] transition-colors hover:bg-[color:var(--shell-hover)] hover:text-[color:var(--shell-text)]"
			title="Forward"
			aria-label="Go forward"
		>
			<Icon name="forward" />
		</button>
		<button
			type="button"
			onclick={refresh}
			class="flex h-9 w-9 items-center justify-center rounded-lg text-[color:var(--shell-muted)] transition-colors hover:bg-[color:var(--shell-hover)] hover:text-[color:var(--shell-text)] disabled:opacity-50"
			title="Refresh"
			aria-label="Refresh data"
			disabled={refreshing}
		>
			<span class="inline-flex" class:animate-spin={refreshing}>
				<Icon name="refresh" />
			</span>
		</button>
	</div>

	<div class="pointer-events-none absolute inset-x-0 flex justify-center">
		<h1
			class="max-w-[50%] truncate text-center text-base font-semibold tracking-wide text-[color:var(--shell-text)]"
		>
			{title}
		</h1>
	</div>

	<div class="ml-auto flex items-center gap-2">
		<ProfileMenu />
	</div>
</header>
