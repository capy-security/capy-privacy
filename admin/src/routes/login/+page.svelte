<script lang="ts">
	import { authorizationStore } from '$lib/stores/authorization';
	import { goto } from '$app/navigation';
	import {
		createFirstRunAuthFirstRunGet,
		createGetUserTokenAuthTokenPost,
		createCreateAdminAuthAdminPost
	} from '$lib/api/generated/authentication/authentication';
	import type { ApiResponse } from '$lib/api/generated/models';
	import { UserRole } from '$lib/api/generated/models/userRole';
	import {
		Envelope,
		LockClosed,
		ExclamationCircle,
		ArrowRightOnRectangle,
		ArrowPath,
		User as UserIcon
	} from 'svelte-heros-v2';

	let email = $state('');
	let password = $state('');
	let localError = $state<string | null>(null);

	const firstRunQuery = createFirstRunAuthFirstRunGet(() => ({
		query: {
			retry: false,
			staleTime: 60_000
		}
	}));

	let needsSetup = $derived.by(() => {
		if (firstRunQuery.isPending) return null as boolean | null;
		if (firstRunQuery.isError) return false;
		const d = firstRunQuery.data;
		if (d?.status === 200 && d.data && typeof d.data === 'object' && 'needs_setup' in d.data) {
			return (d.data as { needs_setup: boolean }).needs_setup;
		}
		return false;
	});

	function firstRunErrorMessage(err: unknown): string {
		if (err instanceof Error) return err.message;
		return 'Could not reach the API. Check your connection and try again.';
	}

	let firstRunError = $derived(
		firstRunQuery.isError ? firstRunErrorMessage(firstRunQuery.error) : null
	);

	const loginMutation = createGetUserTokenAuthTokenPost();
	const createAdminMutation = createCreateAdminAuthAdminPost();

	let isLoading = $derived(loginMutation.isPending);

	let wizardDisplayName = $state('Admin');
	let wizardEmail = $state('');
	let wizardPassword = $state('');
	let wizardError = $state<string | null>(null);
	let wizardLoading = $derived(createAdminMutation.isPending || loginMutation.isPending);

	const error = $derived(localError);

	const inputClass =
		'block w-full rounded-lg border border-[color:var(--shell-border)] bg-[color:var(--shell-faint)] py-2.5 pr-3 pl-10 text-[color:var(--shell-text)] placeholder:text-[color:var(--shell-muted)] focus:border-[color:var(--shell-accent)] focus:ring-1 focus:ring-[color:var(--shell-accent)] sm:text-sm';
	const labelClass = 'block text-sm font-medium text-[color:var(--shell-muted)]';
	const iconClass = 'h-5 w-5 text-[color:var(--shell-muted)]';
	const primaryBtnClass =
		'group relative flex w-full items-center justify-center rounded-lg bg-gradient-to-r from-violet-600 to-purple-600 px-4 py-2.5 text-sm font-medium text-white shadow-lg transition-all hover:from-violet-700 hover:to-purple-700 focus:ring-2 focus:ring-violet-500 focus:ring-offset-2 focus:outline-none disabled:cursor-not-allowed disabled:opacity-50';

	async function handleSubmit() {
		localError = null;

		if (!email || !password) {
			localError = 'Please fill in all fields';
			return;
		}

		if (!/^\S+@\S+$/.test(email)) {
			localError = 'Invalid email format';
			return;
		}

		try {
			const res = await loginMutation.mutateAsync({ data: { email, password } });
			if (res.status !== 200) {
				localError = 'Login failed. Please try again.';
				return;
			}
			const apiResponse = res.data as ApiResponse;
			const token = (apiResponse?.data as { token?: string })?.token;
			if (!token) {
				localError = 'No token received from server';
				return;
			}
			authorizationStore.applyToken(token);
			goto('/');
		} catch (err) {
			localError = err instanceof Error ? err.message : 'Login failed. Please try again.';
		}
	}

	async function handleWizardSubmit() {
		wizardError = null;

		if (!wizardDisplayName?.trim() || !wizardEmail?.trim() || !wizardPassword) {
			wizardError = 'Please fill in all fields';
			return;
		}
		if (!/^\S+@\S+$/.test(wizardEmail)) {
			wizardError = 'Invalid email format';
			return;
		}
		if (wizardDisplayName.trim().length > 64) {
			wizardError = 'Display name must be at most 64 characters';
			return;
		}

		const trimmedEmail = wizardEmail.trim();
		try {
			await createAdminMutation.mutateAsync({
				data: {
					display_name: wizardDisplayName.trim(),
					email: trimmedEmail,
					password: wizardPassword,
					role: UserRole.NUMBER_1
				}
			});
			const tokenRes = await loginMutation.mutateAsync({
				data: { email: trimmedEmail, password: wizardPassword }
			});
			const apiResponse = tokenRes.data as ApiResponse;
			const token = (apiResponse?.data as { token?: string })?.token;
			if (!token) {
				wizardError = 'Account created but sign-in failed. Try signing in manually.';
				return;
			}
			authorizationStore.applyToken(token);
			goto('/');
		} catch (err) {
			wizardError = err instanceof Error ? err.message : 'Failed to complete setup.';
		}
	}
</script>

<div class="flex min-h-screen items-center justify-center px-4 py-10">
	<div
		class="w-full max-w-md rounded-2xl border border-[color:var(--shell-border)] bg-[color:var(--shell-surface-strong)] p-8 shadow-[var(--shell-card-shadow)] backdrop-blur-xl"
	>
		{#if needsSetup === null}
			<div class="flex flex-col items-center justify-center gap-4 py-8">
				<ArrowPath class="h-10 w-10 animate-spin text-violet-500" />
				<p class="text-center text-sm text-[color:var(--shell-muted)]">Checking setup…</p>
			</div>
		{:else if needsSetup === true}
			<div class="mb-8 text-center">
				<p
					class="text-[10px] tracking-[0.2em] text-[color:var(--shell-muted)] uppercase"
				>
					Capy Privacy
				</p>
				<h2 class="mt-3 text-2xl font-bold tracking-tight text-[color:var(--shell-text)]">
					Set up your admin account
				</h2>
				<p class="mt-2 text-sm text-[color:var(--shell-muted)]">
					Create the first admin. Default categories and DNS client are configured automatically.
				</p>
			</div>
			<form
				class="space-y-5"
				onsubmit={(e) => {
					e.preventDefault();
					handleWizardSubmit();
				}}
			>
				{#if wizardError}
					<div
						class="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-600 dark:text-red-200"
					>
						<div class="flex items-start gap-2">
							<ExclamationCircle class="mt-0.5 h-5 w-5 shrink-0" />
							<span>{wizardError}</span>
						</div>
					</div>
				{/if}

				<div class="space-y-4">
					<div>
						<label for="wiz_display_name" class={labelClass}>Display name</label>
						<div class="relative mt-1.5">
							<div class="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3">
								<UserIcon class={iconClass} />
							</div>
							<input
								id="wiz_display_name"
								type="text"
								autocomplete="name"
								required
								maxlength="64"
								class={inputClass}
								placeholder="Admin"
								bind:value={wizardDisplayName}
								disabled={wizardLoading}
							/>
						</div>
					</div>
					<div>
						<label for="wiz_email" class={labelClass}>Email</label>
						<div class="relative mt-1.5">
							<div class="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3">
								<Envelope class={iconClass} />
							</div>
							<input
								id="wiz_email"
								type="email"
								autocomplete="email"
								required
								class={inputClass}
								placeholder="your.email@example.com"
								bind:value={wizardEmail}
								disabled={wizardLoading}
							/>
						</div>
					</div>
					<div>
						<label for="wiz_password" class={labelClass}>Password</label>
						<div class="relative mt-1.5">
							<div class="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3">
								<LockClosed class={iconClass} />
							</div>
							<input
								id="wiz_password"
								type="password"
								autocomplete="new-password"
								required
								class={inputClass}
								placeholder="Your password"
								bind:value={wizardPassword}
								disabled={wizardLoading}
							/>
						</div>
					</div>
				</div>

				<button type="submit" disabled={wizardLoading} class={primaryBtnClass}>
					{#if wizardLoading}
						<ArrowPath class="mr-3 -ml-1 h-5 w-5 animate-spin text-white" />
						Setting up…
					{:else}
						Complete setup and sign in
					{/if}
				</button>
			</form>
		{:else}
			<div class="mb-8 text-center">
				<p
					class="text-[10px] tracking-[0.2em] text-[color:var(--shell-muted)] uppercase"
				>
					Capy Privacy
				</p>
				<h2 class="mt-3 text-2xl font-bold tracking-tight text-[color:var(--shell-text)]">
					Sign in
				</h2>
				<p class="mt-2 text-sm text-[color:var(--shell-muted)]">
					Sign in to manage your DNS privacy stack
				</p>
			</div>
			{#if firstRunError}
				<div
					class="mb-4 rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-center text-sm text-amber-800 dark:text-amber-100"
				>
					{firstRunError}
					<button
						type="button"
						class="mt-2 block w-full text-violet-600 underline hover:text-violet-500 dark:text-violet-300"
						onclick={() => firstRunQuery.refetch()}
					>
						Retry
					</button>
				</div>
			{/if}
			<form
				class="space-y-5"
				onsubmit={(e) => {
					e.preventDefault();
					handleSubmit();
				}}
			>
				{#if error}
					<div
						class="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-600 dark:text-red-200"
					>
						<div class="flex items-start gap-2">
							<ExclamationCircle class="mt-0.5 h-5 w-5 shrink-0" />
							<span>{error}</span>
						</div>
					</div>
				{/if}

				<div class="space-y-4">
					<div>
						<label for="email" class={labelClass}>Email address</label>
						<div class="relative mt-1.5">
							<div class="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3">
								<Envelope class={iconClass} />
							</div>
							<input
								id="email"
								name="email"
								type="email"
								autocomplete="email"
								required
								class={inputClass}
								placeholder="your.email@example.com"
								bind:value={email}
								disabled={isLoading}
							/>
						</div>
					</div>
					<div>
						<label for="password" class={labelClass}>Password</label>
						<div class="relative mt-1.5">
							<div class="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3">
								<LockClosed class={iconClass} />
							</div>
							<input
								id="password"
								name="password"
								type="password"
								autocomplete="current-password"
								required
								class={inputClass}
								placeholder="Your password"
								bind:value={password}
								disabled={isLoading}
							/>
						</div>
					</div>
				</div>

				<button type="submit" disabled={isLoading} class={primaryBtnClass}>
					{#if isLoading}
						<ArrowPath class="mr-3 -ml-1 h-5 w-5 animate-spin text-white" />
						Signing in...
					{:else}
						<ArrowRightOnRectangle class="mr-2 -ml-1 h-5 w-5 text-white" />
						Sign in
					{/if}
				</button>
			</form>
		{/if}
	</div>
</div>
