<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	// Everything an admin looks after: sign-ups, accounts and the games running right now.
	import { onDestroy, onMount } from 'svelte';
	import { getLocalization } from '$lib/i18n';
	import { navbarVisible } from '$lib/stores.svelte.ts';

	navbarVisible.visible = true;
	const { t } = getLocalization();
	const GAMES_REFRESH_MS = 5000;

	interface Account {
		id: string;
		username: string;
		created_at: string;
		approved: boolean;
		is_admin: boolean;
		is_owner: boolean;
		is_you: boolean;
		quiz_count: number;
	}
	interface Game {
		pin: string;
		title: string;
		host: string;
		started: boolean;
		pacing: string;
		question: number;
		question_count: number;
		players: number;
		online: number;
	}

	let view: 'loading' | 'ready' | 'forbidden' | 'error' = $state('loading');
	let accounts: Account[] = $state([]);
	let games: Game[] = $state([]);
	let search = $state('');
	let busy = $state(false);
	let message = $state('');
	let new_password: { username: string; password: string } | undefined = $state();

	// New sign-ups and suspended accounts: neither can log in until approved.
	const waiting = $derived(accounts.filter((a) => !a.approved));
	const active = $derived(
		accounts.filter((a) => a.approved && a.username.toLowerCase().includes(search.trim().toLowerCase()))
	);

	const load_games = async () => {
		const res = await fetch('/api/v1/admin/games');
		if (res.ok) games = await res.json();
	};
	const load = async () => {
		const res = await fetch('/api/v1/admin/users');
		if (res.ok) {
			accounts = await res.json();
			view = 'ready';
			await load_games();
		} else {
			view = res.status === 401 || res.status === 403 ? 'forbidden' : 'error';
		}
	};
	let interval: ReturnType<typeof setInterval>;
	onMount(() => {
		load();
		interval = setInterval(() => view === 'ready' && !document.hidden && load_games(), GAMES_REFRESH_MS);
	});
	onDestroy(() => clearInterval(interval));

	const send = async (path: string, method: string, body?: object) => {
		busy = true;
		message = '';
		try {
			const res = await fetch(`/api/v1/admin/${path}`, {
				method,
				headers: body ? { 'Content-Type': 'application/json' } : {},
				body: body ? JSON.stringify(body) : undefined
			});
			if (!res.ok) message = $t('approvals.failed');
			const data = res.ok ? await res.json() : undefined;
			await load();
			return data;
		} catch {
			message = $t('approvals.failed');
		} finally {
			busy = false;
		}
	};

	const change = (a: Account, body: object) => send(`users/${a.id}`, 'PATCH', body);
	const remove = (a: Account) => {
		const text = $t('manage.delete_confirm', { name: a.username, quizzes: a.quiz_count });
		if (confirm(text)) send(`users/${a.id}`, 'DELETE');
	};
	const suspend = (a: Account) => {
		if (confirm($t('manage.suspend_confirm', { name: a.username }))) change(a, { approved: false });
	};
	const reset_password = async (a: Account) => {
		if (!confirm($t('manage.reset_confirm', { name: a.username }))) return;
		new_password = await send(`users/${a.id}/reset-password`, 'POST');
	};
	const end_game = (g: Game) => {
		if (confirm($t('manage.end_confirm', { title: g.title }))) send(`games/${g.pin}/end`, 'POST');
	};

	const day = (iso: string) => new Date(iso).toLocaleDateString();
	const card =
		'rounded-2xl bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10 divide-y divide-brand-100 dark:divide-white/10';
	const quiet =
		'px-3 py-1.5 rounded-lg text-sm font-medium hover:bg-brand-50 dark:hover:bg-white/10 transition-colors disabled:opacity-50';
	const danger =
		'px-3 py-1.5 rounded-lg text-sm font-medium text-red-700 dark:text-red-300 hover:bg-red-500/10 transition-colors disabled:opacity-50';
	const muted = 'text-sm text-ink/70 dark:text-ink-dark/70';
</script>

<svelte:head>
	<title>ClassQuiz - {$t('manage.title')}</title>
</svelte:head>

<main class="max-w-4xl mx-auto px-4 py-10">
	<h1 class="text-3xl font-extrabold tracking-tight">{$t('manage.title')}</h1>

	{#if view === 'loading'}
		<p class="mt-6">…</p>
	{:else if view === 'forbidden'}
		<p class="mt-6 {card} p-6">{$t('manage.admin_only')}</p>
	{:else if view === 'error'}
		<p class="mt-6 text-red-700 dark:text-red-300">{$t('approvals.failed')}</p>
	{:else}
		{#if message}
			<p class="mt-4 font-semibold text-red-700 dark:text-red-300" role="alert">{message}</p>
		{/if}
		{#if new_password}
			<div class="mt-6 rounded-2xl bg-accent-400/20 border border-accent-500 p-5" role="status">
				<p>{$t('manage.new_password', { name: new_password.username })}</p>
				<p class="my-2 font-mono text-2xl font-bold select-all">{new_password.password}</p>
				<p class={muted}>{$t('manage.new_password_hint')}</p>
				<button type="button" class="{quiet} mt-2 -ml-3" onclick={() => (new_password = undefined)}
					>{$t('live.close')}</button
				>
			</div>
		{/if}

		<section class="mt-8">
			<h2 class="mb-3 text-xl font-bold">{$t('manage.waiting', { count: waiting.length })}</h2>
			{#if waiting.length === 0}
				<p class={muted}>{$t('approvals.none')}</p>
			{:else}
				<ul class={card}>
					{#each waiting as a (a.id)}
						<li class="flex flex-wrap items-center gap-2 p-4">
							<div class="flex-1 min-w-40">
								<p class="font-semibold">{a.username}</p>
								<p class={muted}>
									{$t('approvals.signed_up')}
									{day(a.created_at)}{#if a.quiz_count > 0}, {$t('manage.quizzes', {
											count: a.quiz_count
										})}{/if}
								</p>
							</div>
							<button type="button" disabled={busy} class="admin-button" onclick={() => change(a, { approved: true })}
								>{$t('approvals.approve')}</button
							>
							<button type="button" disabled={busy} class={danger} onclick={() => remove(a)}
								>{$t('manage.delete')}</button
							>
						</li>
					{/each}
				</ul>
			{/if}
		</section>

		<section class="mt-10">
			<h2 class="mb-3 text-xl font-bold">{$t('manage.games')}</h2>
			{#if games.length === 0}
				<p class={muted}>{$t('manage.no_games')}</p>
			{:else}
				<ul class={card}>
					{#each games as g (g.pin)}
						<li class="flex flex-wrap items-center gap-3 p-4">
							<div class="flex-1 min-w-52">
								<p class="font-semibold">{@html g.title}</p>
								<p class={muted}>
									{$t('manage.game_by', { host: g.host, pin: g.pin })}
								</p>
							</div>
							<p class="text-sm tabular-nums">{$t('host.online', { online: g.online, total: g.players })}</p>
							<p class="text-sm tabular-nums">
								{#if !g.started}{$t('manage.in_lobby')}
								{:else if g.pacing === 'student'}{$t('start_game.student_paced')}
								{:else}{$t('host.question_counter', {
										current: g.question,
										total: g.question_count
									})}{/if}
							</p>
							<button type="button" disabled={busy} class={danger} onclick={() => end_game(g)}
								>{$t('student_paced.end_game')}</button
							>
						</li>
					{/each}
				</ul>
			{/if}
		</section>

		<section class="mt-10">
			<div class="mb-3 flex flex-wrap items-center justify-between gap-3">
				<h2 class="text-xl font-bold">{$t('manage.accounts')}</h2>
				<input
					type="search"
					bind:value={search}
					placeholder={$t('manage.search')}
					aria-label={$t('manage.search')}
					class="rounded-xl border-2 border-brand-100 dark:border-white/10 bg-surface dark:bg-surface-dark px-3 py-2 outline-hidden focus:border-brand-500"
				/>
			</div>
			<ul class={card}>
				{#each active as a (a.id)}
					<li class="flex flex-wrap items-center gap-2 p-4">
						<div class="flex-1 min-w-40">
							<p class="font-semibold">
								{a.username}
								{#if a.is_you}<span class="font-normal">({$t('manage.you')})</span>{/if}
							</p>
							<p class={muted}>
								{a.is_owner ? $t('manage.owner') : a.is_admin ? $t('manage.admin') : $t('manage.teacher')},
								{$t('manage.quizzes', { count: a.quiz_count })}, {$t('manage.since', {
									date: day(a.created_at)
								})}
							</p>
						</div>
						{#if !a.is_owner && !a.is_you}
							<button
								type="button"
								disabled={busy}
								class={quiet}
								onclick={() => change(a, { is_admin: !a.is_admin })}
								>{a.is_admin ? $t('manage.remove_admin') : $t('manage.make_admin')}</button
							>
							<button type="button" disabled={busy} class={quiet} onclick={() => reset_password(a)}
								>{$t('manage.reset')}</button
							>
							<button type="button" disabled={busy} class={quiet} onclick={() => suspend(a)}
								>{$t('manage.suspend')}</button
							>
							<button type="button" disabled={busy} class={danger} onclick={() => remove(a)}
								>{$t('manage.delete')}</button
							>
						{/if}
					</li>
				{:else}
					<li class="p-4 {muted}">{$t('manage.no_match')}</li>
				{/each}
			</ul>
		</section>
	{/if}
</main>
