<script lang="ts">
	import { useQueryClient } from '@tanstack/svelte-query';
	import { authorizationStore } from '$lib/stores/authorization';
	import {
		createListGroupsDatabaseGroupGet,
		createListCategoriesDatabaseCategoryGet,
		createListClientsDatabaseClientGet,
		createCreateGroupDatabaseGroupPost,
		createUpdateGroupDatabaseGroupPut,
		createDeleteGroupDatabaseGroupDelete,
		createCreateClientDatabaseClientPost,
		createCreateCategoryDatabaseCategoryPost,
		getListGroupsDatabaseGroupGetQueryKey,
		getListClientsDatabaseClientGetQueryKey,
		getListCategoriesDatabaseCategoryGetQueryKey
	} from '$lib/api/generated/database/database';
	import type { ApiResponse } from '$lib/api/generated/models';
	import { parseTableResponse } from '$lib/api/fetchTableData';
	import { Plus, Trash, XMark, PencilSquare } from 'svelte-heros-v2';
	import type { Group } from '$lib/models/group';
	import type { Category } from '$lib/models/category';
	import type { Client } from '$lib/models/client';

	const queryClient = useQueryClient();
	let user = $derived($authorizationStore);

	const authHeaders = () => ({ Authorization: `Bearer ${user.token}` });

	function asId(value: unknown): number | null {
		if (value == null || value === '') return null;
		const n = typeof value === 'number' ? value : Number.parseInt(String(value), 10);
		return Number.isFinite(n) ? n : null;
	}

	function parseIds(value: unknown): number[] {
		if (Array.isArray(value)) {
			return value.map(asId).filter((v): v is number => v != null);
		}
		if (typeof value === 'string') {
			try {
				const parsed = JSON.parse(value);
				if (Array.isArray(parsed)) {
					return parsed.map(asId).filter((v): v is number => v != null);
				}
			} catch {
				return value
					.split(',')
					.map((v) => asId(v.trim()))
					.filter((v): v is number => v != null);
			}
		}
		return [];
	}

	const validClient = (c: Client) => !!(c.ip && typeof c.ip === 'string' && c.ip.trim().length > 0);

	const groupsQuery = createListGroupsDatabaseGroupGet<{ items: Group[]; totalItems: number }>(
		() => ({ page_number: 1, items_per_page: 1000 }),
		() => ({
			request: { headers: authHeaders() },
			query: {
				select: (res) => {
					const parsed = parseTableResponse<
						Group & { categories_ids?: unknown; clients_ids?: unknown }
					>({ status: res.status, data: res.data as ApiResponse | undefined }, {
						itemsPerPage: 1000,
						currentPage: 1
					});
					return {
						...parsed,
						items: parsed.items.map((group) => ({
							id: group.id,
							name: group.name,
							categories_ids: parseIds(group.categories_ids),
							clients_ids: parseIds(group.clients_ids)
						}))
					};
				}
			}
		})
	);

	const categoriesQuery = createListCategoriesDatabaseCategoryGet<{
		items: Category[];
		totalItems: number;
	}>(
		() => ({ page_number: 1, items_per_page: 1000 }),
		() => ({
			request: { headers: authHeaders() },
			query: {
				select: (res) =>
					parseTableResponse<Category>(
						{ status: res.status, data: res.data as ApiResponse | undefined },
						{ itemsPerPage: 1000, currentPage: 1 }
					)
			}
		})
	);

	const clientsQuery = createListClientsDatabaseClientGet<{ items: Client[]; totalItems: number }>(
		() => ({ page_number: 1, items_per_page: 1000 }),
		() => ({
			request: { headers: authHeaders() },
			query: {
				select: (res) => {
					const parsed = parseTableResponse<Client>(
						{ status: res.status, data: res.data as ApiResponse | undefined },
						{ itemsPerPage: 1000, currentPage: 1 }
					);
					return {
						...parsed,
						items: parsed.items
							.filter(validClient)
							.map((c) => {
								const id = asId(c.id);
								return id != null ? { ...c, id } : c;
							})
					};
				}
			}
		})
	);

	let groupsFromQuery = $derived(groupsQuery.data?.items ?? []);
	let categoriesFromQuery = $derived(categoriesQuery.data?.items ?? []);
	let clientsFromQuery = $derived(clientsQuery.data?.items ?? []);
	let isLoading = $derived(
		groupsQuery.isPending || categoriesQuery.isPending || clientsQuery.isPending
	);
	let error = $derived(
		(groupsQuery.error as Error | undefined)?.message ??
			(categoriesQuery.error as Error | undefined)?.message ??
			(clientsQuery.error as Error | undefined)?.message ??
			null
	);

	let selectedGroupId = $state<number | null>(null);
	let libraryOpen = $state(false);
	let actionError = $state<string | null>(null);
	let renaming = $state(false);
	let renameValue = $state('');

	/** Immediate membership after attach/detach so the list does not wait on refetch. */
	let membershipOverlay = $state<{
		groupId: number;
		clients_ids: number[];
		categories_ids: number[];
	} | null>(null);

	/** Newly created clients/categories until the list query catches up. */
	let clientOverlay = $state<Client[]>([]);
	let categoryOverlay = $state<Category[]>([]);

	// Pickers / create drawers
	type PanelMode = null | 'pick-device' | 'create-device' | 'pick-category' | 'create-category';
	let panelMode = $state<PanelMode>(null);
	let newClient = $state({ ip: '', name: '', description: '' });
	let newCategory = $state({ name: '', description: '' });
	let newPolicyName = $state('');
	let creatingPolicy = $state(false);

	let groups = $derived.by(() => {
		const items = groupsFromQuery.map((g) => {
			const gid = asId(g.id);
			if (
				membershipOverlay &&
				gid != null &&
				gid === membershipOverlay.groupId
			) {
				return {
					...g,
					clients_ids: membershipOverlay.clients_ids,
					categories_ids: membershipOverlay.categories_ids
				};
			}
			return g;
		});
		return items;
	});

	let allClients = $derived.by(() => {
		const byId = new Map<number, Client>();
		for (const c of clientsFromQuery) {
			const id = asId(c.id);
			if (id != null) byId.set(id, { ...c, id });
		}
		for (const c of clientOverlay) {
			const id = asId(c.id);
			if (id != null && !byId.has(id)) byId.set(id, { ...c, id });
		}
		return [...byId.values()];
	});

	let allCategories = $derived.by(() => {
		const byId = new Map<number, Category>();
		for (const c of categoriesFromQuery) {
			const id = asId(c.id);
			if (id != null) byId.set(id, { ...c, id });
		}
		for (const c of categoryOverlay) {
			const id = asId(c.id);
			if (id != null && !byId.has(id)) byId.set(id, { ...c, id });
		}
		return [...byId.values()];
	});

	$effect(() => {
		if (selectedGroupId != null) return;
		const first = groups.find((g) => asId(g.id) != null);
		const id = first ? asId(first.id) : null;
		if (id != null) selectedGroupId = id;
	});

	/** Drop overlay entries once the query includes them. */
	$effect(() => {
		if (clientOverlay.length === 0) return;
		const present = new Set(
			clientsFromQuery.map((c) => asId(c.id)).filter((n): n is number => n != null)
		);
		const remaining = clientOverlay.filter((c) => {
			const id = asId(c.id);
			return id == null || !present.has(id);
		});
		if (remaining.length !== clientOverlay.length) clientOverlay = remaining;
	});

	$effect(() => {
		if (categoryOverlay.length === 0) return;
		const present = new Set(
			categoriesFromQuery.map((c) => asId(c.id)).filter((n): n is number => n != null)
		);
		const remaining = categoryOverlay.filter((c) => {
			const id = asId(c.id);
			return id == null || !present.has(id);
		});
		if (remaining.length !== categoryOverlay.length) categoryOverlay = remaining;
	});

	$effect(() => {
		if (!membershipOverlay) return;
		const server = groupsFromQuery.find(
			(g) => asId(g.id) === membershipOverlay?.groupId
		);
		if (!server) return;
		const sameClients =
			JSON.stringify([...(server.clients_ids ?? [])].map(asId).sort()) ===
			JSON.stringify([...membershipOverlay.clients_ids].sort());
		const sameCategories =
			JSON.stringify([...(server.categories_ids ?? [])].map(asId).sort()) ===
			JSON.stringify([...membershipOverlay.categories_ids].sort());
		if (sameClients && sameCategories) membershipOverlay = null;
	});

	let selectedGroup = $derived(
		groups.find((g) => asId(g.id) === asId(selectedGroupId)) ?? null
	);

	let selectedClientIds = $derived(
		(selectedGroup?.clients_ids ?? []).map(asId).filter((n): n is number => n != null)
	);

	let selectedClients = $derived.by(() => {
		const ids = new Set(selectedClientIds);
		return allClients.filter((c) => {
			const id = asId(c.id);
			return id != null && ids.has(id);
		});
	});

	/** IDs on the policy that are not yet present in the clients query result. */
	let missingClientIds = $derived.by(() => {
		const present = new Set(
			selectedClients.map((c) => asId(c.id)).filter((n): n is number => n != null)
		);
		return selectedClientIds.filter((id) => !present.has(id));
	});

	let selectedCategories = $derived.by(() => {
		const ids = new Set(
			(selectedGroup?.categories_ids ?? []).map(asId).filter((n): n is number => n != null)
		);
		return allCategories.filter((c) => {
			const id = asId(c.id);
			return id != null && ids.has(id);
		});
	});

	let assignedClientIds = $derived.by(() => {
		const ids = new Set<number>();
		for (const g of groups) {
			for (const id of g.clients_ids ?? []) {
				const n = asId(id);
				if (n != null) ids.add(n);
			}
		}
		return ids;
	});

	let assignedCategoryIds = $derived.by(() => {
		const ids = new Set<number>();
		for (const g of groups) {
			for (const id of g.categories_ids ?? []) {
				const n = asId(id);
				if (n != null) ids.add(n);
			}
		}
		return ids;
	});

	let libraryClients = $derived(
		allClients.filter((c) => {
			const id = asId(c.id);
			return id != null && !assignedClientIds.has(id);
		})
	);
	let libraryCategories = $derived(
		allCategories.filter((c) => {
			const id = asId(c.id);
			return id != null && !assignedCategoryIds.has(id);
		})
	);

	let pickableClients = $derived.by(() => {
		const inGroup = new Set(
			(selectedGroup?.clients_ids ?? []).map(asId).filter((n): n is number => n != null)
		);
		return allClients.filter((c) => {
			const id = asId(c.id);
			return id != null && !inGroup.has(id);
		});
	});

	let pickableCategories = $derived.by(() => {
		const inGroup = new Set(
			(selectedGroup?.categories_ids ?? []).map(asId).filter((n): n is number => n != null)
		);
		return allCategories.filter((c) => {
			const id = asId(c.id);
			return id != null && !inGroup.has(id);
		});
	});

	async function invalidateAll() {
		await Promise.all([
			queryClient.invalidateQueries({ queryKey: getListGroupsDatabaseGroupGetQueryKey() }),
			queryClient.invalidateQueries({ queryKey: getListClientsDatabaseClientGetQueryKey() }),
			queryClient.invalidateQueries({ queryKey: getListCategoriesDatabaseCategoryGetQueryKey() })
		]);
	}

	const createGroupMutation = createCreateGroupDatabaseGroupPost(() => ({
		request: { headers: authHeaders() },
		mutation: {
			onSuccess: (res) => {
				creatingPolicy = false;
				newPolicyName = '';
				invalidateAll();
				const data = res.data as ApiResponse | undefined;
				const created = data?.data as Group | undefined;
				if (created?.id != null) selectedGroupId = created.id;
			}
		}
	}));

	const updateGroupMutation = createUpdateGroupDatabaseGroupPut(() => ({
		request: { headers: authHeaders() }
	}));

	const deleteGroupMutation = createDeleteGroupDatabaseGroupDelete(() => ({
		request: { headers: authHeaders() },
		mutation: {
			onSuccess: () => {
				selectedGroupId = null;
				invalidateAll();
			}
		}
	}));

	const createClientMutation = createCreateClientDatabaseClientPost(() => ({
		request: { headers: authHeaders() }
	}));

	const createCategoryMutation = createCreateCategoryDatabaseCategoryPost(() => ({
		request: { headers: authHeaders() }
	}));

	$effect(() => {
		actionError =
			(updateGroupMutation.error as Error | undefined)?.message ??
			(createGroupMutation.error as Error | undefined)?.message ??
			(createClientMutation.error as Error | undefined)?.message ??
			(createCategoryMutation.error as Error | undefined)?.message ??
			(deleteGroupMutation.error as Error | undefined)?.message ??
			null;
	});

	async function persistGroup(patch: Partial<Group>) {
		const groupId = asId(selectedGroup?.id);
		if (groupId == null) return;
		actionError = null;
		const clients_ids = (patch.clients_ids ?? selectedGroup?.clients_ids ?? [])
			.map(asId)
			.filter((n): n is number => n != null);
		const categories_ids = (patch.categories_ids ?? selectedGroup?.categories_ids ?? [])
			.map(asId)
			.filter((n): n is number => n != null);
		const name = patch.name ?? selectedGroup?.name ?? '';
		membershipOverlay = { groupId, clients_ids, categories_ids };
		renaming = false;
		panelMode = null;
		try {
			await updateGroupMutation.mutateAsync({
				data: {
					id: groupId,
					name,
					categories_ids,
					clients_ids
				}
			});
			await invalidateAll();
			await Promise.all([
				groupsQuery.refetch(),
				clientsQuery.refetch(),
				categoriesQuery.refetch()
			]);
		} catch (err) {
			membershipOverlay = null;
			actionError = err instanceof Error ? err.message : 'Failed to update policy';
			throw err;
		}
	}

	async function attachClient(clientId: number) {
		const id = asId(clientId);
		if (id == null) return;
		const ids = (selectedGroup?.clients_ids ?? [])
			.map(asId)
			.filter((n): n is number => n != null);
		if (ids.includes(id)) return;
		await persistGroup({ clients_ids: [...ids, id] });
	}

	async function detachClient(clientId: number) {
		const id = asId(clientId);
		if (id == null) return;
		await persistGroup({
			clients_ids: (selectedGroup?.clients_ids ?? [])
				.map(asId)
				.filter((n): n is number => n != null && n !== id)
		});
	}

	async function attachCategory(categoryId: number) {
		const id = asId(categoryId);
		if (id == null) return;
		const ids = (selectedGroup?.categories_ids ?? [])
			.map(asId)
			.filter((n): n is number => n != null);
		if (ids.includes(id)) return;
		await persistGroup({ categories_ids: [...ids, id] });
	}

	async function detachCategory(categoryId: number) {
		const id = asId(categoryId);
		if (id == null) return;
		await persistGroup({
			categories_ids: (selectedGroup?.categories_ids ?? [])
				.map(asId)
				.filter((n): n is number => n != null && n !== id)
		});
	}

	function createPolicy() {
		const name = newPolicyName.trim();
		if (!name) {
			actionError = 'Give the policy a name';
			return;
		}
		actionError = null;
		createGroupMutation.mutate({
			data: { name, categories_ids: [], clients_ids: [] }
		});
	}

	function startRename() {
		if (!selectedGroup) return;
		renaming = true;
		renameValue = selectedGroup.name || '';
	}

	function saveRename() {
		const name = renameValue.trim();
		if (!name) {
			actionError = 'Name cannot be empty';
			return;
		}
		persistGroup({ name });
	}

	function deleteSelectedPolicy() {
		if (!selectedGroup?.id) return;
		if (!confirm(`Delete policy “${selectedGroup.name}”?`)) return;
		deleteGroupMutation.mutate({
			params: { id: selectedGroup.id }
		});
	}

	function entityFromCreateResponse(res: unknown): Record<string, unknown> | null {
		const body = res as { data?: ApiResponse } | undefined;
		const payload = body?.data?.data;
		if (payload && typeof payload === 'object') return payload as Record<string, unknown>;
		return null;
	}

	async function createDevice() {
		if (!newClient.ip.trim()) {
			actionError = 'IP is required';
			return;
		}
		actionError = null;
		const ip = newClient.ip.trim();
		const name = newClient.name.trim() || '';
		const description = newClient.description.trim() || '';
		try {
			const res = await createClientMutation.mutateAsync({
				data: { ip, name, description }
			});
			let created = entityFromCreateResponse(res) as Client | null;
			const createdId = asId(created?.id);
			if (createdId == null) {
				await queryClient.invalidateQueries({
					queryKey: getListClientsDatabaseClientGetQueryKey()
				});
				const refreshed = await clientsQuery.refetch();
				created =
					(refreshed.data?.items ?? []).find((c) => c.ip === ip) ?? null;
			}
			const id = asId(created?.id);
			if (id == null) {
				actionError = 'Device created but could not be linked to this policy';
				return;
			}
			const device: Client = {
				id,
				ip: created?.ip ?? ip,
				name: created?.name ?? name,
				description: created?.description ?? description
			};
			clientOverlay = [...clientOverlay.filter((c) => asId(c.id) !== id), device];
			await attachClient(id);
			newClient = { ip: '', name: '', description: '' };
			panelMode = null;
		} catch (err) {
			actionError = err instanceof Error ? err.message : 'Failed to create device';
		}
	}

	async function createBlockList() {
		if (!newCategory.name.trim()) {
			actionError = 'Name is required';
			return;
		}
		actionError = null;
		const name = newCategory.name.trim();
		const description = newCategory.description.trim() || '';
		try {
			const res = await createCategoryMutation.mutateAsync({
				data: { name, description }
			});
			let created = entityFromCreateResponse(res) as Category | null;
			const createdId = asId(created?.id);
			if (createdId == null) {
				await queryClient.invalidateQueries({
					queryKey: getListCategoriesDatabaseCategoryGetQueryKey()
				});
				const refreshed = await categoriesQuery.refetch();
				created =
					(refreshed.data?.items ?? []).find((c) => c.name === name) ?? null;
			}
			const id = asId(created?.id);
			if (id == null) {
				actionError = 'Block list created but could not be linked to this policy';
				return;
			}
			const category: Category = {
				id,
				name: created?.name ?? name,
				description: created?.description ?? description
			};
			categoryOverlay = [
				...categoryOverlay.filter((c) => asId(c.id) !== id),
				category
			];
			await attachCategory(id);
			newCategory = { name: '', description: '' };
			panelMode = null;
		} catch (err) {
			actionError = err instanceof Error ? err.message : 'Failed to create block list';
		}
	}

	function clientLabel(c: Client): string {
		return c.name?.trim() || c.ip;
	}
</script>

<div class="space-y-4">
	<div class="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
		<div>
			<h1 class="text-2xl font-bold text-[color:var(--shell-text)] md:text-3xl">Policies</h1>
			<p class="mt-1 text-sm text-[color:var(--shell-muted)]">
				Assign devices and block lists to household groups.
			</p>
		</div>
		{#if !creatingPolicy}
			<button
				type="button"
				class="inline-flex items-center justify-center gap-2 rounded-lg bg-gradient-to-r from-violet-600 to-purple-600 px-4 py-2 text-sm font-medium text-white shadow-lg hover:from-violet-700 hover:to-purple-700"
				onclick={() => {
					creatingPolicy = true;
					newPolicyName = '';
					actionError = null;
				}}
			>
				<Plus class="h-5 w-5" />
				New policy
			</button>
		{/if}
	</div>

	{#if error}
		<div class="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-300">
			{error}
		</div>
	{/if}
	{#if actionError}
		<div class="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-300">
			{actionError}
		</div>
	{/if}

	{#if creatingPolicy}
		<div
			class="flex flex-col gap-3 rounded-xl border border-white/20 bg-white/10 p-4 backdrop-blur-sm sm:flex-row sm:items-center"
		>
			<input
				class="field-input flex-1"
				placeholder="Policy name (e.g. Kids, Living room)"
				bind:value={newPolicyName}
				onkeydown={(e) => e.key === 'Enter' && createPolicy()}
			/>
			<div class="flex gap-2">
				<button type="button" class="btn-ghost" onclick={() => (creatingPolicy = false)}
					>Cancel</button
				>
				<button
					type="button"
					class="btn-primary"
					disabled={createGroupMutation.isPending}
					onclick={createPolicy}
				>
					Create
				</button>
			</div>
		</div>
	{/if}

	{#if isLoading && groups.length === 0}
		<div class="grid grid-cols-1 gap-4 lg:grid-cols-[16rem_1fr]">
			<div class="h-64 animate-pulse rounded-xl border border-white/20 bg-white/5"></div>
			<div class="h-64 animate-pulse rounded-xl border border-white/20 bg-white/5"></div>
		</div>
	{:else if groups.length === 0}
		<div
			class="rounded-xl border border-dashed border-white/20 bg-white/5 p-10 text-center text-[color:var(--shell-muted)]"
		>
			<p class="text-sm">No policies yet. Create one to start assigning devices and block lists.</p>
		</div>
	{:else}
		<div class="grid grid-cols-1 gap-4 lg:grid-cols-[16rem_1fr]">
			<!-- Policy list -->
			<aside
				class="rounded-xl border border-white/20 bg-white/10 p-2 backdrop-blur-sm lg:min-h-[28rem]"
			>
				<p
					class="px-3 py-2 text-[10px] tracking-[0.18em] text-[color:var(--shell-muted)] uppercase"
				>
					Policies
				</p>
				<ul class="flex flex-col gap-1">
					{#each groups as group (group.id)}
						<button
							type="button"
							class="flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-left text-sm transition-colors {selectedGroupId ===
							group.id
								? 'bg-violet-500/20 font-semibold text-violet-300'
								: 'text-[color:var(--shell-muted)] hover:bg-white/10 hover:text-[color:var(--shell-text)]'}"
							onclick={() => {
								selectedGroupId = group.id ?? null;
								renaming = false;
								panelMode = null;
							}}
						>
							<span class="truncate">{group.name || `Policy #${group.id}`}</span>
							<span class="ml-2 shrink-0 text-[10px] opacity-70">
								{(group.clients_ids ?? []).length}/{(group.categories_ids ?? []).length}
							</span>
						</button>
					{/each}
				</ul>
			</aside>

			<!-- Selected policy -->
			{#if selectedGroup}
				<section class="space-y-4">
					<div
						class="flex flex-col gap-3 rounded-xl border border-white/20 border-l-4 border-l-violet-500 bg-white/10 p-5 backdrop-blur-sm sm:flex-row sm:items-center sm:justify-between"
					>
						<div class="min-w-0 flex-1">
							{#if renaming}
								<div class="flex flex-wrap gap-2">
									<input class="field-input max-w-sm" bind:value={renameValue} />
									<button type="button" class="btn-primary" onclick={saveRename}>Save</button>
									<button type="button" class="btn-ghost" onclick={() => (renaming = false)}
										>Cancel</button
									>
								</div>
							{:else}
								<h2 class="truncate text-xl font-semibold text-violet-500">
									{selectedGroup.name || `Policy #${selectedGroup.id}`}
								</h2>
								<p class="mt-1 text-xs text-[color:var(--shell-muted)]">
									{(selectedGroup.clients_ids ?? []).length} devices ·
									{(selectedGroup.categories_ids ?? []).length} block lists
								</p>
							{/if}
						</div>
						{#if !renaming}
							<div class="flex shrink-0 gap-1">
								<button
									type="button"
									class="rounded-md p-1.5 text-[color:var(--shell-muted)] hover:bg-white/20 hover:text-[color:var(--shell-text)]"
									onclick={startRename}
									aria-label="Rename policy"
								>
									<PencilSquare class="h-5 w-5" />
								</button>
								<button
									type="button"
									class="rounded-md p-1.5 text-[color:var(--shell-muted)] hover:bg-red-500/20 hover:text-red-300"
									onclick={deleteSelectedPolicy}
									aria-label="Delete policy"
								>
									<Trash class="h-5 w-5" />
								</button>
							</div>
						{/if}
					</div>

					<div class="grid grid-cols-1 gap-4 md:grid-cols-2">
						<!-- Devices -->
						<div class="rounded-xl border border-white/20 bg-white/10 p-4 backdrop-blur-sm">
							<div class="mb-3 flex items-center justify-between gap-2">
								<h3 class="text-sm font-semibold text-[color:var(--shell-text)]">Devices</h3>
								<div class="flex gap-1">
									<button
										type="button"
										class="btn-secondary"
										onclick={() => (panelMode = 'pick-device')}
									>
										Add
									</button>
									<button
										type="button"
										class="inline-flex items-center gap-1 rounded-lg bg-violet-600/80 px-2.5 py-1 text-xs font-semibold text-white hover:bg-violet-600"
										onclick={() => (panelMode = 'create-device')}
									>
										<Plus class="h-3.5 w-3.5" />
										New
									</button>
								</div>
							</div>
							{#if selectedClientIds.length === 0}
								<p class="text-sm text-[color:var(--shell-muted)]">No devices in this policy.</p>
							{:else}
								<ul class="flex flex-col gap-2">
									{#each selectedClients as client (asId(client.id))}
										<li
											class="flex items-center justify-between gap-2 rounded-lg border border-white/10 bg-white/5 px-3 py-2"
										>
											<div class="min-w-0">
												<p class="truncate text-sm font-medium text-violet-400">
													{clientLabel(client)}
												</p>
												{#if client.name && client.ip}
													<p class="truncate text-xs text-[color:var(--shell-muted)] tabular-nums">
														{client.ip}
													</p>
												{/if}
											</div>
											<button
												type="button"
												class="rounded-md p-1 text-[color:var(--shell-muted)] hover:bg-red-500/20 hover:text-red-300"
												onclick={() => {
													const id = asId(client.id);
													if (id != null) void detachClient(id);
												}}
												aria-label="Remove device"
											>
												<XMark class="h-4 w-4" />
											</button>
										</li>
									{/each}
									{#each missingClientIds as id (id)}
										<li
											class="flex items-center justify-between gap-2 rounded-lg border border-dashed border-white/15 bg-white/5 px-3 py-2"
										>
											<p class="text-sm text-[color:var(--shell-muted)]">Device #{id}…</p>
											<button
												type="button"
												class="rounded-md p-1 text-[color:var(--shell-muted)] hover:bg-red-500/20 hover:text-red-300"
												onclick={() => void detachClient(id)}
												aria-label="Remove device"
											>
												<XMark class="h-4 w-4" />
											</button>
										</li>
									{/each}
								</ul>
							{/if}
						</div>

						<!-- Block lists -->
						<div class="rounded-xl border border-white/20 bg-white/10 p-4 backdrop-blur-sm">
							<div class="mb-3 flex items-center justify-between gap-2">
								<h3 class="text-sm font-semibold text-[color:var(--shell-text)]">Block lists</h3>
								<div class="flex gap-1">
									<button
										type="button"
										class="btn-secondary"
										onclick={() => (panelMode = 'pick-category')}
									>
										Add
									</button>
									<button
										type="button"
										class="inline-flex items-center gap-1 rounded-lg bg-violet-600/80 px-2.5 py-1 text-xs font-semibold text-white hover:bg-violet-600"
										onclick={() => (panelMode = 'create-category')}
									>
										<Plus class="h-3.5 w-3.5" />
										New
									</button>
								</div>
							</div>
							{#if selectedCategories.length === 0}
								<p class="text-sm text-[color:var(--shell-muted)]">No block lists in this policy.</p>
							{:else}
								<div class="flex flex-wrap gap-2">
									{#each selectedCategories as category (category.id)}
										<span
											class="inline-flex items-center gap-1.5 rounded-full border border-violet-500/30 bg-violet-500/15 py-1 pr-1 pl-2.5 text-xs font-medium text-violet-300"
										>
											{category.name || `Category #${category.id}`}
											<button
												type="button"
												class="rounded-full p-0.5 hover:bg-violet-500/30"
												onclick={() => {
													const id = asId(category.id);
													if (id != null) void detachCategory(id);
												}}
												aria-label="Remove block list"
											>
												<XMark class="h-3.5 w-3.5" />
											</button>
										</span>
									{/each}
								</div>
							{/if}
						</div>
					</div>

					<!-- Library -->
					<div class="rounded-xl border border-white/20 bg-white/5 backdrop-blur-sm">
						<button
							type="button"
							class="flex w-full items-center justify-between px-4 py-3 text-left text-sm font-medium text-[color:var(--shell-muted)] hover:text-[color:var(--shell-text)]"
							onclick={() => (libraryOpen = !libraryOpen)}
						>
							<span
								>Library — unused devices ({libraryClients.length}) & block lists ({libraryCategories.length})</span
							>
							<span class="text-xs">{libraryOpen ? 'Hide' : 'Show'}</span>
						</button>
						{#if libraryOpen}
							<div class="grid grid-cols-1 gap-4 border-t border-white/10 p-4 md:grid-cols-2">
								<div>
									<p class="mb-2 text-xs tracking-wide text-[color:var(--shell-muted)] uppercase">
										Devices
									</p>
									{#if libraryClients.length === 0}
										<p class="text-sm text-[color:var(--shell-muted)]">All devices are assigned.</p>
									{:else}
										<ul class="flex flex-col gap-1">
											{#each libraryClients as client (client.id)}
												<li class="flex items-center justify-between gap-2 text-sm">
													<span class="truncate text-[color:var(--shell-text)]"
														>{clientLabel(client)}</span
													>
													<button
														type="button"
														class="text-xs font-medium text-violet-400 hover:text-violet-300"
														onclick={() => {
															const id = asId(client.id);
															if (id != null) void attachClient(id);
														}}
													>
														Add to policy
													</button>
												</li>
											{/each}
										</ul>
									{/if}
								</div>
								<div>
									<p class="mb-2 text-xs tracking-wide text-[color:var(--shell-muted)] uppercase">
										Block lists
									</p>
									{#if libraryCategories.length === 0}
										<p class="text-sm text-[color:var(--shell-muted)]">
											All block lists are assigned.
										</p>
									{:else}
										<ul class="flex flex-col gap-1">
											{#each libraryCategories as category (category.id)}
												<li class="flex items-center justify-between gap-2 text-sm">
													<span class="truncate text-[color:var(--shell-text)]"
														>{category.name || `#${category.id}`}</span
													>
													<button
														type="button"
														class="text-xs font-medium text-violet-400 hover:text-violet-300"
														onclick={() => {
															const id = asId(category.id);
															if (id != null) void attachCategory(id);
														}}
													>
														Add to policy
													</button>
												</li>
											{/each}
										</ul>
									{/if}
								</div>
							</div>
						{/if}
					</div>
				</section>
			{/if}
		</div>
	{/if}
</div>

{#if panelMode}
	<div
		class="fixed inset-0 z-[2000] flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm"
		role="presentation"
		onclick={() => (panelMode = null)}
		onkeydown={(e) => e.key === 'Escape' && (panelMode = null)}
	>
		<div
			class="w-full max-w-md rounded-xl border border-white/20 bg-[color:var(--shell-surface-strong)] p-5 shadow-2xl"
			role="dialog"
			aria-modal="true"
			tabindex="-1"
			onclick={(e) => e.stopPropagation()}
			onkeydown={(e) => e.stopPropagation()}
		>
			<div class="mb-4 flex items-center justify-between">
				<h3 class="text-lg font-semibold text-[color:var(--shell-text)]">
					{#if panelMode === 'pick-device'}Add device
					{:else if panelMode === 'create-device'}New device
					{:else if panelMode === 'pick-category'}Add block list
					{:else}New block list{/if}
				</h3>
				<button
					type="button"
					class="rounded-md p-1 text-[color:var(--shell-muted)] hover:bg-white/10"
					onclick={() => (panelMode = null)}
					aria-label="Close"
				>
					<XMark class="h-5 w-5" />
				</button>
			</div>

			{#if panelMode === 'pick-device'}
				{#if pickableClients.length === 0}
					<p class="text-sm text-[color:var(--shell-muted)]">No other devices available.</p>
				{:else}
					<ul class="max-h-72 space-y-1 overflow-y-auto">
						{#each pickableClients as client (client.id)}
							<button
								type="button"
								class="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm hover:bg-white/10"
								onclick={() => {
									const id = asId(client.id);
									if (id != null) void attachClient(id);
								}}
							>
								<span class="truncate text-[color:var(--shell-text)]">{clientLabel(client)}</span>
								<span class="text-xs text-[color:var(--shell-muted)] tabular-nums">{client.ip}</span>
							</button>
						{/each}
					</ul>
				{/if}
			{:else if panelMode === 'create-device'}
				<div class="space-y-3">
					<div>
						<label class="field-label" for="new-client-ip">IP</label>
						<input id="new-client-ip" class="field-input" bind:value={newClient.ip} placeholder="192.168.1.20" />
					</div>
					<div>
						<label class="field-label" for="new-client-name">Name</label>
						<input
							id="new-client-name"
							class="field-input"
							bind:value={newClient.name}
							placeholder="Kids iPad"
						/>
					</div>
					<div>
						<label class="field-label" for="new-client-desc">Description</label>
						<input
							id="new-client-desc"
							class="field-input"
							bind:value={newClient.description}
							placeholder="Optional"
						/>
					</div>
					<button
						type="button"
						class="btn-primary w-full"
						disabled={createClientMutation.isPending}
						onclick={createDevice}
					>
						Create & add to policy
					</button>
				</div>
			{:else if panelMode === 'pick-category'}
				{#if pickableCategories.length === 0}
					<p class="text-sm text-[color:var(--shell-muted)]">No other block lists available.</p>
				{:else}
					<ul class="max-h-72 space-y-1 overflow-y-auto">
						{#each pickableCategories as category (category.id)}
							<button
								type="button"
								class="flex w-full rounded-lg px-3 py-2 text-left text-sm text-[color:var(--shell-text)] hover:bg-white/10"
								onclick={() => {
									const id = asId(category.id);
									if (id != null) void attachCategory(id);
								}}
							>
								{category.name || `Category #${category.id}`}
							</button>
						{/each}
					</ul>
				{/if}
			{:else if panelMode === 'create-category'}
				<div class="space-y-3">
					<div>
						<label class="field-label" for="new-cat-name">Name</label>
						<input
							id="new-cat-name"
							class="field-input"
							bind:value={newCategory.name}
							placeholder="social"
						/>
					</div>
					<div>
						<label class="field-label" for="new-cat-desc">Description</label>
						<input
							id="new-cat-desc"
							class="field-input"
							bind:value={newCategory.description}
							placeholder="Optional"
						/>
					</div>
					<button
						type="button"
						class="btn-primary w-full"
						disabled={createCategoryMutation.isPending}
						onclick={createBlockList}
					>
						Create & add to policy
					</button>
				</div>
			{/if}
		</div>
	</div>
{/if}
