<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { authorizationStore } from '$lib/stores/authorization';
	import Icon from '$lib/components/Icon.svelte';
	import { theme, type Theme } from '$lib/theme.svelte';
	import { getRoleName, isAdminRole } from '$lib/utils/roles';

	let user = $derived($authorizationStore);
	let open = $state(false);
	let rootEl: HTMLDivElement | undefined = $state();
	let menuEl: HTMLDivElement | undefined = $state();
	let menuTop = $state(0);
	let menuRight = $state(0);

	function placeMenu() {
		if (!rootEl) return;
		const rect = rootEl.getBoundingClientRect();
		menuTop = rect.bottom + 8;
		menuRight = Math.max(8, window.innerWidth - rect.right);
	}

	function toggle() {
		open = !open;
		if (open) placeMenu();
	}

	function close() {
		open = false;
	}

	function setTheme(next: Theme) {
		theme.set(next);
	}

	function handleLogout() {
		close();
		authorizationStore.logout();
		void goto(resolve('/login'));
	}

	function onWindowPointerDown(event: PointerEvent) {
		if (!open) return;
		const target = event.target;
		if (!(target instanceof Node)) return;
		if (rootEl?.contains(target) || menuEl?.contains(target)) return;
		close();
	}

	function onWindowKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape') close();
	}

	function onWindowResize() {
		if (open) placeMenu();
	}

	onMount(() => {
		return () => {
			menuEl?.remove();
		};
	});

	$effect(() => {
		if (!open || !menuEl) return;
		if (menuEl.parentElement !== document.body) {
			document.body.appendChild(menuEl);
		}
		placeMenu();
	});
</script>

<svelte:window
	onpointerdown={onWindowPointerDown}
	onkeydown={onWindowKeydown}
	onresize={onWindowResize}
/>

<div class="relative" bind:this={rootEl}>
	{#if user.authenticated && user.profile}
		<button
			type="button"
			onclick={toggle}
			class="flex h-9 max-w-[16rem] items-center gap-2 rounded-full border border-[color:var(--shell-border)] bg-[color:var(--shell-chip)] px-3 text-sm transition-colors hover:bg-[color:var(--shell-hover-strong)]"
			class:border-[color:var(--shell-accent)]={open}
			aria-haspopup="menu"
			aria-expanded={open}
			title="Profile"
		>
			<span class="truncate">
				<span
					class="font-semibold {isAdminRole(user.profile.role)
						? 'text-[color:var(--shell-role)]'
						: 'text-[color:var(--shell-text)]'}"
				>
					{getRoleName(user.profile.role)}
				</span>
				<span class="text-[color:var(--shell-muted)]"> · </span>
				<span class="font-semibold text-[color:var(--shell-text)]">
					{user.profile.display_name || user.profile.email}
				</span>
			</span>
			<Icon
				name={open ? 'chevronUp' : 'chevronDown'}
				class="h-4 w-4 shrink-0 text-[color:var(--shell-muted)]"
			/>
		</button>

		{#if open}
			<div
				bind:this={menuEl}
				class="fixed z-[120] w-80 rounded-lg border border-[color:var(--shell-border)] bg-[color:var(--shell-surface-strong)] p-4 shadow-2xl backdrop-blur-xl"
				style:top="{menuTop}px"
				style:right="{menuRight}px"
				role="menu"
			>
				<div class="mb-4">
					<p class="text-[10px] tracking-[0.18em] text-[color:var(--shell-muted)] uppercase">
						Email
					</p>
					<p class="mt-1 truncate text-sm text-[color:var(--shell-text)]">
						{user.profile.email || '—'}
					</p>
				</div>

				<div class="mb-4">
					<p class="text-[10px] tracking-[0.18em] text-[color:var(--shell-muted)] uppercase">
						Role
					</p>
					<p
						class="mt-1 text-sm {isAdminRole(user.profile.role)
							? 'text-[color:var(--shell-role)]'
							: 'text-[color:var(--shell-text)]'}"
					>
						{getRoleName(user.profile.role)}
					</p>
				</div>

				<div class="mb-4">
					<p class="text-[10px] tracking-[0.18em] text-[color:var(--shell-muted)] uppercase">
						Theme
					</p>
					<div
						class="mt-2 grid grid-cols-2 gap-1 rounded-lg border border-[color:var(--shell-border)] bg-[color:var(--shell-inset)] p-1"
						role="group"
						aria-label="Color theme"
					>
						<button
							type="button"
							onclick={() => setTheme('dark')}
							class="flex items-center justify-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors {theme.isDark
								? 'bg-[color:var(--shell-surface-strong)] text-[color:var(--shell-text)] shadow-sm'
								: 'text-[color:var(--shell-muted)] hover:text-[color:var(--shell-text)]'}"
							aria-pressed={theme.isDark}
						>
							<Icon name="moon" class="h-3.5 w-3.5" />
							Dark
						</button>
						<button
							type="button"
							onclick={() => setTheme('light')}
							class="flex items-center justify-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors {theme.isLight
								? 'bg-[color:var(--shell-surface-strong)] text-[color:var(--shell-text)] shadow-sm'
								: 'text-[color:var(--shell-muted)] hover:text-[color:var(--shell-text)]'}"
							aria-pressed={theme.isLight}
						>
							<Icon name="sun" class="h-3.5 w-3.5" />
							Light
						</button>
					</div>
				</div>

				<div class="flex items-center justify-between border-t border-[color:var(--shell-border)] pt-3">
					<a
						href={resolve('/profile')}
						onclick={close}
						class="text-sm text-[color:var(--shell-muted)] transition-colors hover:text-[color:var(--shell-text)]"
						role="menuitem"
					>
						Profile
					</a>
					<button
						type="button"
						onclick={handleLogout}
						class="text-sm text-[color:var(--shell-text)] transition-colors hover:text-[color:var(--shell-danger)]"
						role="menuitem"
					>
						Log out
					</button>
				</div>
			</div>
		{/if}
	{:else}
		<a
			href={resolve('/login')}
			class="flex h-9 items-center gap-2 rounded-lg px-2.5 text-sm text-[color:var(--shell-muted)] transition-colors hover:bg-[color:var(--shell-hover)] hover:text-[color:var(--shell-text)]"
			title="Login"
		>
			<Icon name="user" class="h-4 w-4" />
			<span class="hidden sm:inline">Login</span>
		</a>
	{/if}
</div>
