<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { onMount } from 'svelte';
	import { getLocalization } from '$lib/i18n';
	import { navbarVisible } from '$lib/stores.svelte.ts';

	navbarVisible.visible = true;
	const { t } = getLocalization();

	interface PendingSignUp {
		id: string;
		username: string;
		created_at: string;
	}

	let state: 'loading' | 'ready' | 'forbidden' | 'error' = $state('loading');
	let pending: PendingSignUp[] = $state([]);
	let busy: string | null = $state(null);

	const load = async () => {
		const res = await fetch('/api/v1/admin/sign-ups');
		if (res.ok) {
			pending = await res.json();
			state = 'ready';
		} else {
			state = res.status === 401 || res.status === 403 ? 'forbidden' : 'error';
		}
	};
	onMount(load);

	const decide = async (user: PendingSignUp, approve: boolean) => {
		if (!approve && !confirm($t('approvals.reject_confirm', { username: user.username }))) {
			return;
		}
		busy = user.id;
		const res = approve
			? await fetch(`/api/v1/admin/sign-ups/${user.id}/approve`, { method: 'POST' })
			: await fetch(`/api/v1/admin/sign-ups/${user.id}`, { method: 'DELETE' });
		busy = null;
		if (res.ok) {
			pending = pending.filter((p) => p.id !== user.id);
		} else {
			alert($t('approvals.failed'));
			await load();
		}
	};

	const when = (iso: string) => new Date(iso).toLocaleString();
</script>

<svelte:head>
	<title>ClassQuiz - {$t('approvals.title')}</title>
</svelte:head>

<main class="max-w-2xl mx-auto px-4 py-10">
	<a href="/dashboard" class="text-sm text-brand-600 dark:text-brand-300 hover:underline"
		>← {$t('words.dashboard')}</a
	>
	<h1 class="mt-2 text-3xl font-extrabold tracking-tight">{$t('approvals.title')}</h1>
	<p class="mt-1 text-ink/60 dark:text-ink-dark/60">{$t('approvals.subtitle')}</p>

	<div class="mt-6">
		{#if state === 'loading'}
			<p class="text-ink/60 dark:text-ink-dark/60">…</p>
		{:else if state === 'forbidden'}
			<p class="rounded-2xl bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10 p-6">
				{$t('approvals.admin_only')}
			</p>
		{:else if state === 'error'}
			<p class="text-red-600 dark:text-red-400">{$t('approvals.failed')}</p>
		{:else if pending.length === 0}
			<p
				class="rounded-2xl bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10 p-6 text-center text-ink/70 dark:text-ink-dark/70"
			>
				{$t('approvals.none')}
			</p>
		{:else}
			<ul
				class="rounded-2xl bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10 divide-y divide-brand-100 dark:divide-white/10"
			>
				{#each pending as user (user.id)}
					<li class="flex flex-wrap items-center gap-3 p-4">
						<div class="flex-1 min-w-40">
							<p class="font-semibold">{user.username}</p>
							<p class="text-sm text-ink/50 dark:text-ink-dark/50">
								{$t('approvals.signed_up')}
								{when(user.created_at)}
							</p>
						</div>
						<button
							type="button"
							disabled={busy !== null}
							class="px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-semibold transition-colors disabled:opacity-60"
							onclick={() => decide(user, true)}>{$t('approvals.approve')}</button
						>
						<button
							type="button"
							disabled={busy !== null}
							class="px-4 py-2 rounded-xl border border-red-200 dark:border-red-900 text-red-700 dark:text-red-300 hover:bg-red-50 dark:hover:bg-red-950 font-semibold transition-colors disabled:opacity-60"
							onclick={() => decide(user, false)}>{$t('approvals.reject')}</button
						>
					</li>
				{/each}
			</ul>
		{/if}
	</div>
</main>
