<script lang="ts">
	import { onMount } from 'svelte';
	import { authorizationStore } from '$lib/stores/authorization';
	import config from '$lib/config';
	import { ArrowPath, CpuChip, DocumentText, Server } from 'svelte-heros-v2';
	import {
		systemHealthSystemHealthGet,
		systemInfoSystemInfoGet,
		systemNetworkSystemNetworkGet
	} from '$lib/api/generated/system/system';
	import type { ApiResponse } from '$lib/api/generated/models';

	let user = $derived($authorizationStore);

	let health = $state<Record<string, string> | null>(null);
	let isLoadingHealth = $state(false);
	let healthError = $state<string | null>(null);

	const serviceLabels: Record<string, string> = {
		'53/udp': 'DNS (UDP)',
		'853/tcp': 'DNS over TLS',
		'5301/tcp': 'DNS over HTTPS (internal)'
	};

	let sysInfo = $state<any>(null);
	let isLoadingSysInfo = $state(false);
	let sysInfoError = $state<string | null>(null);

	let networkInterfaces = $state<any[] | null>(null);
	let isLoadingNetwork = $state(false);
	let networkError = $state<string | null>(null);

	async function fetchHealth() {
		isLoadingHealth = true;
		healthError = null;
		try {
			const response = await systemHealthSystemHealthGet();
			if (response.status === 200 && response.data) {
				const apiResponse = response.data as ApiResponse;
				health = apiResponse.data as Record<string, string>;
				healthError = null;
			} else {
				healthError = 'Failed to fetch health status';
				health = null;
			}
		} catch (err) {
			console.error('Error fetching health:', err);
			healthError = err instanceof Error ? err.message : 'An error occurred';
			health = null;
		} finally {
			isLoadingHealth = false;
		}
	}

	async function fetchSystemInfo() {
		isLoadingSysInfo = true;
		sysInfoError = null;
		try {
			const response = await systemInfoSystemInfoGet();
			if (response.status === 200 && response.data) {
				const apiResponse = response.data as ApiResponse;
				if (apiResponse.success) {
					sysInfo = apiResponse.data;
				} else {
					sysInfoError = 'Failed to fetch system info';
				}
			} else {
				sysInfoError = 'Failed to fetch system info';
			}
		} catch (err) {
			console.error('Error fetching system info:', err);
			sysInfoError = err instanceof Error ? err.message : 'An error occurred';
		} finally {
			isLoadingSysInfo = false;
		}
	}

	async function fetchNetwork() {
		isLoadingNetwork = true;
		networkError = null;
		try {
			const response = await systemNetworkSystemNetworkGet();
			if (response.status === 200 && response.data) {
				const apiResponse = response.data as ApiResponse;
				if (apiResponse.success) {
					networkInterfaces = (apiResponse.data as any)?.interfaces ?? [];
				} else {
					networkError = 'Failed to fetch network info';
				}
			} else {
				networkError = 'Failed to fetch network info';
			}
		} catch (err) {
			console.error('Error fetching network info:', err);
			networkError = err instanceof Error ? err.message : 'An error occurred';
		} finally {
			isLoadingNetwork = false;
		}
	}

	onMount(() => {
		fetchHealth();
		fetchSystemInfo();
		fetchNetwork();
	});
</script>

<div>
	<h1 class="mb-4 text-2xl font-bold text-white md:mb-6 md:text-3xl">System</h1>

	{#if user.authenticated && user.profile}
		<!-- Health Card -->
		<div
			class="mb-6 rounded-lg border border-white/20 bg-white/10 p-4 shadow-lg backdrop-blur-sm md:p-8"
		>
			<div class="mb-4 flex flex-col items-center gap-4 md:flex-row md:items-center">
				<div
					class="flex h-14 w-14 items-center justify-center rounded-full bg-gradient-to-br from-violet-500 to-purple-600 md:h-16 md:w-16"
				>
					<Server class="h-8 w-8 text-white md:h-9 md:w-9" />
				</div>
				<div class="flex-1 text-center md:text-left">
					<h2 class="text-lg font-bold text-white md:text-xl">Service Health</h2>
					<p class="mt-1 text-sm text-gray-300">Core DNS service status</p>
				</div>
				<button
					onclick={fetchHealth}
					disabled={isLoadingHealth}
					class="rounded-md p-1.5 text-violet-300 transition-colors hover:bg-violet-500/20 hover:text-violet-200 disabled:cursor-not-allowed disabled:opacity-50"
					aria-label="Refresh health"
					title="Refresh health"
				>
					<ArrowPath class="h-5 w-5 {isLoadingHealth ? 'animate-spin' : ''}" />
				</button>
			</div>

			{#if isLoadingHealth && !health}
				<div class="text-sm text-gray-400">Checking services...</div>
			{:else if healthError}
				<div class="rounded-lg border border-red-500/30 bg-red-500/20 p-3 backdrop-blur-sm">
					<p class="text-sm text-red-200">{healthError}</p>
				</div>
			{:else if health}
				<div class="grid grid-cols-3 gap-3">
					{#each Object.entries(serviceLabels) as [key, label]}
						{@const status = health[key]}
						{@const isUp = status === 'up'}
						<div
							class="flex flex-col items-center gap-2 rounded-md border border-white/10 bg-white/5 py-4"
						>
							<span
								class="h-3 w-3 rounded-full {isUp
									? 'bg-emerald-400 shadow-[0_0_6px_rgba(52,211,153,0.5)]'
									: 'bg-red-400 shadow-[0_0_6px_rgba(248,113,113,0.5)]'}"
							></span>
							<span class="text-sm font-medium text-white">{key}</span>
							<span class="text-xs text-gray-400">{label}</span>
						</div>
					{/each}
				</div>
			{/if}
		</div>

		<!-- System Info Card -->
		<div
			class="mb-6 rounded-lg border border-white/20 bg-white/10 p-4 shadow-lg backdrop-blur-sm md:p-8"
		>
			<div class="mb-4 flex flex-col items-center gap-4 md:flex-row md:items-center">
				<div
					class="flex h-14 w-14 items-center justify-center rounded-full bg-gradient-to-br from-violet-500 to-purple-600 md:h-16 md:w-16"
				>
					<CpuChip class="h-8 w-8 text-white md:h-9 md:w-9" />
				</div>
				<div class="flex-1 text-center md:text-left">
					<h2 class="text-lg font-bold text-white md:text-xl">System Information</h2>
					<p class="mt-1 text-sm text-gray-300">CPU, memory, disk and architecture</p>
				</div>
				<button
					onclick={fetchSystemInfo}
					disabled={isLoadingSysInfo}
					class="rounded-md p-1.5 text-violet-300 transition-colors hover:bg-violet-500/20 hover:text-violet-200 disabled:cursor-not-allowed disabled:opacity-50"
					aria-label="Refresh system info"
					title="Refresh system info"
				>
					<ArrowPath class="h-5 w-5 {isLoadingSysInfo ? 'animate-spin' : ''}" />
				</button>
			</div>

			{#if isLoadingSysInfo && !sysInfo}
				<div class="text-sm text-gray-400">Loading system info...</div>
			{:else if sysInfoError}
				<div class="rounded-lg border border-red-500/30 bg-red-500/20 p-3 backdrop-blur-sm">
					<p class="text-sm text-red-200">{sysInfoError}</p>
				</div>
			{:else if sysInfo}
				<div class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
					<div class="rounded-md border border-white/10 bg-white/5 p-4">
						<div class="mb-2 text-xs font-medium text-gray-400">CPU</div>
						<div class="text-lg font-semibold text-white">
							{sysInfo.cpu?.usage_percent ?? '–'}%
						</div>
						<div class="mt-1 text-xs text-gray-400">
							{sysInfo.cpu?.cores_physical ?? '–'} cores / {sysInfo.cpu?.cores_logical ?? '–'} threads
						</div>
					</div>
					<div class="rounded-md border border-white/10 bg-white/5 p-4">
						<div class="mb-2 text-xs font-medium text-gray-400">Memory</div>
						<div class="text-lg font-semibold text-white">
							{sysInfo.memory?.usage_percent ?? '–'}%
						</div>
						<div class="mt-1 text-xs text-gray-400">
							{sysInfo.memory?.used ?? '–'} / {sysInfo.memory?.total ?? '–'}
						</div>
					</div>
					<div class="rounded-md border border-white/10 bg-white/5 p-4">
						<div class="mb-2 text-xs font-medium text-gray-400">Disk</div>
						<div class="text-lg font-semibold text-white">
							{sysInfo.disk?.usage_percent ?? '–'}%
						</div>
						<div class="mt-1 text-xs text-gray-400">
							{sysInfo.disk?.used ?? '–'} / {sysInfo.disk?.total ?? '–'}
						</div>
					</div>
					<div class="rounded-md border border-white/10 bg-white/5 p-4">
						<div class="mb-2 text-xs font-medium text-gray-400">Architecture</div>
						<div class="text-lg font-semibold text-white">
							{sysInfo.architecture?.machine ?? '–'}
						</div>
						<div class="mt-1 text-xs text-gray-400">
							{sysInfo.architecture?.system ?? '–'} · Python {sysInfo.architecture?.python ?? '–'}
						</div>
					</div>
				</div>
			{/if}
		</div>

		<!-- Network Card -->
		<div
			class="mb-6 rounded-lg border border-white/20 bg-white/10 p-4 shadow-lg backdrop-blur-sm md:p-8"
		>
			<div class="mb-4 flex flex-col items-center gap-4 md:flex-row md:items-center">
				<div
					class="flex h-14 w-14 items-center justify-center rounded-full bg-gradient-to-br from-violet-500 to-purple-600 md:h-16 md:w-16"
				>
					<Server class="h-8 w-8 text-white md:h-9 md:w-9" />
				</div>
				<div class="flex-1 text-center md:text-left">
					<h2 class="text-lg font-bold text-white md:text-xl">Network</h2>
					<p class="mt-1 text-sm text-gray-300">Interfaces, IPs and CIDR ranges</p>
				</div>
				<button
					onclick={fetchNetwork}
					disabled={isLoadingNetwork}
					class="rounded-md p-1.5 text-violet-300 transition-colors hover:bg-violet-500/20 hover:text-violet-200 disabled:cursor-not-allowed disabled:opacity-50"
					aria-label="Refresh network info"
					title="Refresh network info"
				>
					<ArrowPath class="h-5 w-5 {isLoadingNetwork ? 'animate-spin' : ''}" />
				</button>
			</div>

			{#if isLoadingNetwork && !networkInterfaces}
				<div class="text-sm text-gray-400">Loading network info...</div>
			{:else if networkError}
				<div class="rounded-lg border border-red-500/30 bg-red-500/20 p-3 backdrop-blur-sm">
					<p class="text-sm text-red-200">{networkError}</p>
				</div>
			{:else if networkInterfaces && networkInterfaces.length > 0}
				<div class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
					{#each networkInterfaces as iface}
						<div class="rounded-md border border-white/10 bg-white/5 p-4">
							<div class="mb-2 text-xs font-medium text-gray-400">{iface.interface}</div>
							<div class="text-base font-semibold text-white">{iface.ip}</div>
							<div class="mt-1 text-xs text-gray-400">{iface.cidr}</div>
						</div>
					{/each}
				</div>
			{:else if networkInterfaces}
				<div class="text-sm text-gray-400">No network interfaces found</div>
			{/if}
		</div>

		<!-- API documentation Card -->
		<div
			class="mb-6 rounded-lg border border-white/20 bg-white/10 p-4 shadow-lg backdrop-blur-sm md:p-8"
		>
			<div class="flex flex-col items-center gap-4 md:flex-row md:items-center">
				<div
					class="flex h-14 w-14 items-center justify-center rounded-full bg-gradient-to-br from-violet-500 to-purple-600 md:h-16 md:w-16"
				>
					<DocumentText class="h-8 w-8 text-white md:h-9 md:w-9" />
				</div>
				<div class="flex-1 text-center md:text-left">
					<h2 class="text-lg font-bold text-white md:text-xl">API documentation</h2>
					<p class="mt-1 text-sm text-gray-300">Open the interactive ReDoc API reference</p>
				</div>
				<a
					href="{config.apiUrl.replace(/\/$/, '')}/docs"
					target="_blank"
					rel="noopener noreferrer"
					class="rounded-md bg-white/10 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-white/20 focus:outline-none focus:ring-2 focus:ring-violet-500"
				>
					Open docs
				</a>
			</div>
		</div>
	{:else}
		<div
			class="rounded-lg border border-white/20 bg-white/10 p-4 shadow-lg backdrop-blur-sm md:p-8"
		>
			<p class="mb-4 text-sm text-gray-300 md:text-base">You are not authenticated.</p>
			<a
				href="/login"
				class="inline-block w-full rounded-md bg-gradient-to-r from-violet-600 to-purple-600 px-6 py-3 text-center font-medium text-white shadow-lg transition-all hover:from-violet-700 hover:to-purple-700 md:w-auto"
			>
				Sign In
			</a>
		</div>
	{/if}
</div>
