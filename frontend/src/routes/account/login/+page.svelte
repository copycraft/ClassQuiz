<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { getLocalization } from '$lib/i18n';
	import { navbarVisible } from '$lib/stores.svelte.ts';
	import { registration_disabled } from '$lib/config';
	import AuthCard from '$lib/auth_card.svelte';
	import AuthInput from '$lib/auth_input.svelte';

	navbarVisible.visible = true;
	const { t } = getLocalization();

	let { data } = $props();

	let username = $state('');
	let password = $state('');
	let error = $state('');
	let needs_classic = $state(false); // passkey / two-factor accounts use the full login flow
	let submitting = $state(false);

	const clear = () => {
		error = '';
		needs_classic = false;
	};

	const post = (url: string, body: object) =>
		fetch(url, {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify(body)
		});

	const submit = async (e: SubmitEvent) => {
		e.preventDefault();
		if (!username.trim() || !password) {
			error = $t('login.fill_in_both');
			return;
		}
		submitting = true;
		try {
			const start = await post('/api/v1/login/start', { email: username.trim() });
			const session = await start.json();
			if (!session.step_1?.includes('PASSWORD')) {
				needs_classic = true;
				return;
			}
			const res = await post(`/api/v1/login/step/1?session_id=${session.session_id}`, {
				auth_type: 'PASSWORD',
				data: password
			});
			if (res.status === 200) {
				window.location.assign(data.return_to);
			} else if (res.status === 202) {
				needs_classic = true; // a second step (code or passkey) is required
			} else if (res.status === 403) {
				error = $t('login.pending_approval');
			} else {
				error = $t('login.wrong_credentials');
			}
		} catch {
			error = $t('login.failed');
		} finally {
			submitting = false;
		}
	};
</script>

<svelte:head>
	<title>ClassQuiz - {$t('nav.log_in')}</title>
</svelte:head>

<AuthCard title={$t('login.title')} subtitle={$t('login.subtitle')}>
	<form onsubmit={submit} class="flex flex-col gap-4" novalidate>
		<AuthInput
			id="username"
			label={$t('register.username')}
			bind:value={username}
			autocomplete="username"
			oninput={clear}
		/>
		<AuthInput
			id="password"
			type="password"
			label={$t('register.password')}
			bind:value={password}
			autocomplete="current-password"
			oninput={clear}
		/>
		{#if error}
			<p class="text-sm text-red-600 dark:text-red-400" role="alert">{error}</p>
		{/if}
		{#if needs_classic}
			<p class="text-sm" role="alert">
				{$t('login.needs_classic')}
				<a
					href="/account/login/classic?returnTo={encodeURIComponent(data.return_to)}"
					class="font-semibold text-brand-600 dark:text-brand-300 hover:underline"
					>{$t('login.classic_link')}</a
				>
			</p>
		{/if}
		<button
			type="submit"
			disabled={submitting}
			class="w-full rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-semibold py-2.5 shadow-sm transition-colors disabled:opacity-60"
			>{$t('nav.log_in')}</button
		>
	</form>
	{#snippet footer()}
		{#if !registration_disabled}
			{$t('login.no_account')}
			<a
				href="/account/register"
				class="font-semibold text-brand-600 dark:text-brand-300 hover:underline">{$t('nav.sign_up')}</a
			>
		{/if}
	{/snippet}
</AuthCard>
