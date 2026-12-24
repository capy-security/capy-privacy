<script lang="ts">
	import '../app.css';
	import { browser } from '$app/environment';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import { onMount } from 'svelte';
	import { QueryClient, QueryClientProvider } from '@tanstack/svelte-query';
	import Sidebar, { type NavItem } from '$lib/components/Sidebar.svelte';
	import TopBar from '$lib/components/TopBar.svelte';
	import { authorizationStore } from '$lib/stores/authorization';
	import { theme } from '$lib/theme.svelte';

	let { children } = $props();

	let user = $derived($authorizationStore);
	let sidebarExpanded = $state(false);
	let authReady = $state(false);

	const queryClient = new QueryClient({
		defaultOptions: {
			queries: {
				enabled: browser,
				retry: 1,
				refetchOnWindowFocus: false
			}
		}
	});

	const mainItems: NavItem[] = [
		{ icon: 'home', label: 'Home', href: '/' },
		{ icon: 'globe', label: 'Domains', href: '/domains' },
		{ icon: 'userGroup', label: 'Policies', href: '/policies' },
		{ icon: 'documentSearch', label: 'Metrics', href: '/metrics' },
		{ icon: 'chart', label: 'Statistics', href: '/statistics' }
	];

	const bottomItems: NavItem[] = [
		{ icon: 'signal', label: 'Client IPs', href: '/client-ips' },
		{ icon: 'users', label: 'Users', href: '/users' },
		{ icon: 'computer', label: 'System', href: '/configuration' },
		{ icon: 'cog', label: 'Database', href: '/database' },
		{ icon: 'tag', label: 'Blocklists', href: '/blocklists' }
	];

	const PATH_TITLES: [string, string][] = [
		['/blocklists', 'Blocklists'],
		['/database', 'Database'],
		['/configuration', 'System'],
		['/client-ips', 'Client IPs'],
		['/statistics', 'Statistics'],
		['/policies', 'Policies'],
		['/domains', 'Domains'],
		['/metrics', 'Metrics'],
		['/profile', 'Profile'],
		['/users', 'Users'],
		['/login', 'Login'],
		['/', 'Home']
	];

	function isAuthFlowPath(pathname: string): boolean {
		return pathname.includes('/login');
	}

	const showShell = $derived(!isAuthFlowPath(page.url.pathname));

	function getPageTitle(): string {
		const path = page.url.pathname;
		if (path === '/' || path.endsWith('/')) return 'Home';
		const entry = PATH_TITLES.find(([prefix]) => prefix !== '/' && path.includes(prefix));
		return entry ? entry[1] : 'Capy Privacy';
	}

	function toggleSidebar() {
		sidebarExpanded = !sidebarExpanded;
	}

	onMount(() => {
		theme.init();
		authorizationStore.checkTokenValidity();
		authReady = true;

		const onVisibilityChange = () => {
			if (document.visibilityState === 'visible') {
				authorizationStore.checkTokenValidity();
			}
		};
		document.addEventListener('visibilitychange', onVisibilityChange);
		return () => document.removeEventListener('visibilitychange', onVisibilityChange);
	});

	$effect(() => {
		if (!authReady || !browser) return;
		const path = page.url.pathname;
		if (isAuthFlowPath(path)) return;
		if (user.authenticated) return;

		const returnTo = `${path}${page.url.search}`;
		const redirect =
			returnTo && returnTo !== '/' ? `?redirect=${encodeURIComponent(returnTo)}` : '';
		void goto(`${resolve('/login')}${redirect}`);
	});
</script>

<svelte:head>
	<link rel="icon" href="/favicon.ico" type="image/x-icon" />
	<title>{getPageTitle()} · Capy Privacy</title>
</svelte:head>

<QueryClientProvider client={queryClient}>
	{#if showShell}
		<div class="app-shell min-h-screen">
			{#if authReady && user.authenticated}
				<TopBar
					title={getPageTitle()}
					{sidebarExpanded}
					onToggleSidebar={toggleSidebar}
				/>

				<Sidebar
					expanded={sidebarExpanded}
					{mainItems}
					{bottomItems}
					onToggle={toggleSidebar}
				/>

				<div
					class="relative z-10 flex min-h-screen min-w-0 flex-col"
					style:padding-top="var(--shell-top)"
					style:padding-left="var(--shell-rail)"
				>
					<main class="flex-1 overflow-x-hidden px-4 py-6 sm:px-6 sm:py-8">
						<div class="mx-auto w-full max-w-7xl">
							{@render children()}
						</div>
					</main>
				</div>
			{:else}
				<div
					class="flex min-h-screen items-center justify-center text-sm text-[color:var(--shell-muted)]"
				>
					{authReady ? 'Redirecting to login…' : 'Loading…'}
				</div>
			{/if}
		</div>
	{:else}
		{@render children()}
	{/if}
</QueryClientProvider>
