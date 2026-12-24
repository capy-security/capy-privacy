<script lang="ts">
	import { onMount } from 'svelte';
	import { authorizationStore } from '$lib/stores/authorization';
	import {
		Trash,
		ArrowPath,
		DocumentText,
		CheckCircle,
		ArrowUturnLeft
	} from 'svelte-heros-v2';
	import {
		listBlocklistSourcesDatabaseBlocklistSourceGet,
		upsertBlocklistSourceDatabaseBlocklistSourcePut,
		validateBlocklistSourceDatabaseBlocklistSourceValidatePost,
		deleteBlocklistSourceDatabaseBlocklistSourceDelete,
		resetBlocklistSourceDatabaseBlocklistSourceResetCategoryIdPost
	} from '$lib/api/generated/database/database';
	import { BlocklistSourceFormat } from '$lib/api/generated/models';
	import { getErrorMessage } from '$lib/utils/errorHandler';
	import type { ApiResponse } from '$lib/api/generated/models';

	type BlocklistDraft = {
		category_id: number;
		category_name: string;
		category_description: string;
		url: string;
		format: 'plain' | 'hosts';
		has_builtin_default: boolean;
		busy: boolean;
		message: string | null;
		error: string | null;
	};

	let user = $derived($authorizationStore);
	let blocklistDrafts = $state<BlocklistDraft[]>([]);
	let isLoadingBlocklists = $state(false);
	let blocklistsError = $state<string | null>(null);

	async function fetchBlocklistSources() {
		if (!user.token) {
			blocklistsError = 'Not authenticated';
			return;
		}
		isLoadingBlocklists = true;
		blocklistsError = null;
		try {
			const response = await listBlocklistSourcesDatabaseBlocklistSourceGet({
				headers: { Authorization: `Bearer ${user.token}` }
			});
			if (response.status === 200 && response.data) {
				const apiResponse = response.data as ApiResponse;
				if (apiResponse.success) {
					const items = (apiResponse.data ?? []) as Array<{
						category_id: number;
						category_name: string;
						category_description?: string;
						url?: string | null;
						format?: 'plain' | 'hosts' | null;
						has_builtin_default?: boolean;
					}>;
					blocklistDrafts = items.map((item) => ({
						category_id: item.category_id,
						category_name: item.category_name,
						category_description: item.category_description ?? '',
						url: item.url ?? '',
						format: item.format === 'hosts' ? 'hosts' : 'plain',
						has_builtin_default: Boolean(item.has_builtin_default),
						busy: false,
						message: null,
						error: null
					}));
				} else {
					blocklistsError = getErrorMessage(apiResponse, 'Failed to load blocklist sources');
				}
			} else {
				blocklistsError = 'Failed to load blocklist sources';
			}
		} catch (err) {
			console.error('Error loading blocklist sources:', err);
			blocklistsError =
				err instanceof Error ? err.message : 'Failed to load blocklist sources';
		} finally {
			isLoadingBlocklists = false;
		}
	}

	function authHeaders() {
		return { Authorization: `Bearer ${user.token}` };
	}

	function setDraftStatus(
		categoryId: number,
		patch: Partial<Pick<BlocklistDraft, 'busy' | 'message' | 'error'>>
	) {
		blocklistDrafts = blocklistDrafts.map((row) =>
			row.category_id === categoryId ? { ...row, ...patch } : row
		);
	}

	async function handleValidateBlocklist(row: BlocklistDraft) {
		if (!user.token) return;
		if (!row.url.trim()) {
			setDraftStatus(row.category_id, { error: 'URL is required', message: null });
			return;
		}
		setDraftStatus(row.category_id, { busy: true, error: null, message: null });
		try {
			const response = await validateBlocklistSourceDatabaseBlocklistSourceValidatePost(
				{
					url: row.url.trim(),
					format:
						row.format === 'hosts'
							? BlocklistSourceFormat.hosts
							: BlocklistSourceFormat.plain
				},
				{ headers: authHeaders() }
			);
			const apiResponse = response.data as ApiResponse | undefined;
			const data = apiResponse?.data as { ok?: boolean; message?: string } | undefined;
			if (data?.ok || apiResponse?.success) {
				setDraftStatus(row.category_id, {
					busy: false,
					message: data?.message ?? apiResponse?.message ?? 'Valid',
					error: null
				});
			} else {
				setDraftStatus(row.category_id, {
					busy: false,
					error: data?.message ?? apiResponse?.message ?? 'Validation failed',
					message: null
				});
			}
		} catch (err) {
			setDraftStatus(row.category_id, {
				busy: false,
				error: err instanceof Error ? err.message : 'Validation failed',
				message: null
			});
		}
	}

	async function handleSaveBlocklist(row: BlocklistDraft) {
		if (!user.token) return;
		if (!row.url.trim()) {
			setDraftStatus(row.category_id, { error: 'URL is required', message: null });
			return;
		}
		setDraftStatus(row.category_id, { busy: true, error: null, message: null });
		try {
			const response = await upsertBlocklistSourceDatabaseBlocklistSourcePut(
				{
					category_id: row.category_id,
					url: row.url.trim(),
					format:
						row.format === 'hosts'
							? BlocklistSourceFormat.hosts
							: BlocklistSourceFormat.plain
				},
				{ headers: authHeaders() }
			);
			if (response.status === 200 && response.data) {
				const apiResponse = response.data as ApiResponse;
				if (apiResponse.success) {
					setDraftStatus(row.category_id, {
						busy: false,
						message: apiResponse.message ?? 'Saved',
						error: null
					});
				} else {
					setDraftStatus(row.category_id, {
						busy: false,
						error: getErrorMessage(apiResponse, 'Save failed'),
						message: null
					});
				}
			} else {
				const detail =
					(response.data as { detail?: string } | undefined)?.detail ??
					getErrorMessage(response.data as ApiResponse | undefined, 'Save failed');
				setDraftStatus(row.category_id, { busy: false, error: detail, message: null });
			}
		} catch (err) {
			setDraftStatus(row.category_id, {
				busy: false,
				error: err instanceof Error ? err.message : 'Save failed',
				message: null
			});
		}
	}

	async function handleClearBlocklist(row: BlocklistDraft) {
		if (!user.token) return;
		setDraftStatus(row.category_id, { busy: true, error: null, message: null });
		try {
			if (row.url.trim()) {
				const response = await deleteBlocklistSourceDatabaseBlocklistSourceDelete(
					{ category_id: row.category_id },
					{ headers: authHeaders() }
				);
				if (response.status !== 200 && response.status !== 404) {
					const apiResponse = response.data as ApiResponse | undefined;
					setDraftStatus(row.category_id, {
						busy: false,
						error: getErrorMessage(apiResponse, 'Clear failed'),
						message: null
					});
					return;
				}
			}
			blocklistDrafts = blocklistDrafts.map((draft) =>
				draft.category_id === row.category_id
					? {
							...draft,
							url: '',
							busy: false,
							message: 'Cleared — remote update disabled',
							error: null
						}
					: draft
			);
		} catch (err) {
			setDraftStatus(row.category_id, {
				busy: false,
				error: err instanceof Error ? err.message : 'Clear failed',
				message: null
			});
		}
	}

	async function handleResetBlocklist(row: BlocklistDraft) {
		if (!user.token || !row.has_builtin_default) return;
		setDraftStatus(row.category_id, { busy: true, error: null, message: null });
		try {
			const response = await resetBlocklistSourceDatabaseBlocklistSourceResetCategoryIdPost(
				row.category_id,
				{ headers: authHeaders() }
			);
			if (response.status === 200 && response.data) {
				const apiResponse = response.data as ApiResponse;
				const saved = apiResponse.data as { url?: string; format?: string } | undefined;
				blocklistDrafts = blocklistDrafts.map((draft) =>
					draft.category_id === row.category_id
						? {
								...draft,
								url: saved?.url ?? draft.url,
								format: saved?.format === 'hosts' ? 'hosts' : 'plain',
								busy: false,
								message: apiResponse.message ?? 'Reset to default',
								error: null
							}
						: draft
				);
			} else {
				setDraftStatus(row.category_id, {
					busy: false,
					error: getErrorMessage(response.data as ApiResponse | undefined, 'Reset failed'),
					message: null
				});
			}
		} catch (err) {
			setDraftStatus(row.category_id, {
				busy: false,
				error: err instanceof Error ? err.message : 'Reset failed',
				message: null
			});
		}
	}

	onMount(() => {
		fetchBlocklistSources();
	});
</script>

<div>
	<h1 class="mb-4 text-2xl font-bold text-white md:mb-6 md:text-3xl">Blocklists</h1>

	{#if user.authenticated && user.profile}
		<div
			class="mb-6 rounded-lg border border-white/20 bg-white/10 p-4 shadow-lg backdrop-blur-sm md:p-8"
		>
			<div class="mb-4 flex flex-col items-center gap-4 md:flex-row md:items-center">
				<div
					class="flex h-14 w-14 items-center justify-center rounded-full bg-gradient-to-br from-violet-500 to-purple-600 md:h-16 md:w-16"
				>
					<DocumentText class="h-8 w-8 text-white md:h-9 md:w-9" />
				</div>
				<div class="flex-1 text-center md:text-left">
					<h2 class="text-lg font-bold text-white md:text-xl">Remote sources</h2>
					<p class="mt-1 text-sm text-gray-300">
						Override remote list URLs per category (sample-validated before save)
					</p>
				</div>
				<button
					onclick={fetchBlocklistSources}
					disabled={isLoadingBlocklists}
					class="rounded-md p-1.5 text-violet-300 transition-colors hover:bg-violet-500/20 hover:text-violet-200 disabled:cursor-not-allowed disabled:opacity-50"
					aria-label="Refresh blocklist sources"
					title="Refresh"
				>
					<ArrowPath class="h-5 w-5 {isLoadingBlocklists ? 'animate-spin' : ''}" />
				</button>
			</div>

			{#if blocklistsError}
				<div class="mb-4 rounded-lg border border-red-500/30 bg-red-500/20 p-3 backdrop-blur-sm">
					<p class="text-sm text-red-200">{blocklistsError}</p>
				</div>
			{/if}

			{#if isLoadingBlocklists && blocklistDrafts.length === 0}
				<div class="text-sm text-gray-400">Loading blocklist sources...</div>
			{:else if blocklistDrafts.length === 0}
				<div class="text-sm text-gray-400">No categories yet. Run Setup Database first.</div>
			{:else}
				<div class="space-y-3">
					{#each blocklistDrafts as row (row.category_id)}
						<div class="rounded-md border border-white/10 bg-white/5 p-3 md:p-4">
							<div class="mb-2 flex flex-wrap items-center gap-2">
								<span class="text-sm font-semibold capitalize text-white">
									{row.category_name}
								</span>
								{#if row.category_description}
									<span class="text-xs text-gray-400">{row.category_description}</span>
								{/if}
							</div>
							<div class="flex flex-col gap-2 md:flex-row md:items-center">
								<input
									type="url"
									bind:value={row.url}
									placeholder="https://example.com/list.txt"
									disabled={row.busy}
									class="min-w-0 flex-1 rounded-md border border-white/20 bg-white/10 px-3 py-2 text-sm text-white placeholder-gray-400 backdrop-blur-sm focus:border-violet-500 focus:ring-1 focus:ring-violet-500 focus:outline-none disabled:opacity-50"
								/>
								<select
									bind:value={row.format}
									disabled={row.busy}
									class="rounded-md border border-white/20 bg-white/10 px-3 py-2 text-sm text-white backdrop-blur-sm focus:border-violet-500 focus:ring-1 focus:ring-violet-500 focus:outline-none disabled:opacity-50"
								>
									<option value="plain">plain</option>
									<option value="hosts">hosts</option>
								</select>
							</div>
							<div class="mt-3 flex flex-wrap gap-2">
								<button
									type="button"
									onclick={() => handleValidateBlocklist(row)}
									disabled={row.busy}
									class="flex items-center gap-1 rounded-md border border-white/20 bg-white/10 px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-white/20 disabled:cursor-not-allowed disabled:opacity-50"
								>
									<CheckCircle class="h-4 w-4" />
									Validate
								</button>
								<button
									type="button"
									onclick={() => handleSaveBlocklist(row)}
									disabled={row.busy}
									class="flex items-center gap-1 rounded-md bg-gradient-to-r from-violet-600 to-purple-600 px-3 py-1.5 text-xs font-medium text-white transition-all hover:from-violet-700 hover:to-purple-700 disabled:cursor-not-allowed disabled:opacity-50"
								>
									Save
								</button>
								{#if row.has_builtin_default}
									<button
										type="button"
										onclick={() => handleResetBlocklist(row)}
										disabled={row.busy}
										class="flex items-center gap-1 rounded-md border border-white/20 bg-white/10 px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-white/20 disabled:cursor-not-allowed disabled:opacity-50"
										title="Restore built-in default URL"
									>
										<ArrowUturnLeft class="h-4 w-4" />
										Reset
									</button>
								{/if}
								<button
									type="button"
									onclick={() => handleClearBlocklist(row)}
									disabled={row.busy}
									class="flex items-center gap-1 rounded-md border border-red-500/30 bg-red-500/10 px-3 py-1.5 text-xs font-medium text-red-200 transition-colors hover:bg-red-500/20 disabled:cursor-not-allowed disabled:opacity-50"
								>
									<Trash class="h-4 w-4" />
									Clear
								</button>
							</div>
							{#if row.error}
								<p class="mt-2 text-xs text-red-300">{row.error}</p>
							{:else if row.message}
								<p class="mt-2 text-xs text-emerald-300">{row.message}</p>
							{/if}
						</div>
					{/each}
				</div>
			{/if}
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
