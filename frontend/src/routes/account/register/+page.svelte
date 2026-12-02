<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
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

	// Same rules as the server (classquiz/routers/users/__init__.py)
	const USERNAME_REGEX = /^[A-Za-z0-9._-]{3,30}$/;

	let username = $state('');
	let password = $state('');
	let password_repeat = $state('');
	let error = $state('');
	let submitting = $state(false);
	let result: 'pending' | 'approved' | undefined = $state();

	const clear = () => (error = '');

	const submit = async (e: SubmitEvent) => {
		e.preventDefault();
		if (!USERNAME_REGEX.test(username.trim())) {
			error = $t('register.invalid_username');
			return;
		}
		if (password.length < 8) {
			error = $t('register.password_too_short');
			return;
		}
		if (password !== password_repeat) {
			error = $t('register.passwords_differ');
			return;
		}
		submitting = true;
		try {
			const res = await fetch('/api/v1/users/register', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ username: username.trim(), password })
			});
			if (res.ok) {
				result = (await res.json()).approved ? 'approved' : 'pending';
			} else if (res.status === 409) {
				error = $t('register.username_taken');
			} else if (res.status === 423) {
				error = $t('register.disabled');
			} else {
				error = $t('register.failed');
			}
		} catch {
			error = $t('register.failed');
		} finally {
			submitting = false;
		}
	};
</script>

<svelte:head>
	<title>ClassQuiz - {$t('nav.sign_up')}</title>
</svelte:head>

{#if result === 'pending'}
	<AuthCard title={$t('register.pending_title')}>
		<p class="text-center">{$t('register.pending_body')}</p>
		<a
			href="/"
			class="mt-6 block w-full text-center rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-semibold py-2.5 transition-colors"
			>{$t('register.back_home')}</a
		>
	</AuthCard>
{:else if result === 'approved'}
	<AuthCard title={$t('register.admin_title')}>
		<p class="text-center">{$t('register.admin_body')}</p>
		<a
			href="/account/login"
			class="mt-6 block w-full text-center rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-semibold py-2.5 transition-colors"
			>{$t('nav.log_in')}</a
		>
	</AuthCard>
{:else}
	<AuthCard title={$t('register.title')} subtitle={$t('register.subtitle')}>
		{#if registration_disabled}
			<p class="text-center">{$t('register.disabled')}</p>
		{:else}
			<form onsubmit={submit} class="flex flex-col gap-4" novalidate>
				<AuthInput
					id="username"
					label={$t('register.username')}
					bind:value={username}
					autocomplete="username"
					hint={$t('register.username_hint')}
					oninput={clear}
				/>
				<AuthInput
					id="password"
					type="password"
					label={$t('register.password')}
					bind:value={password}
					autocomplete="new-password"
					hint={$t('register.password_hint')}
					oninput={clear}
				/>
				<AuthInput
					id="password-repeat"
					type="password"
					label={$t('register.password_repeat')}
					bind:value={password_repeat}
					autocomplete="new-password"
					oninput={clear}
				/>
				{#if error}
					<p class="text-sm text-red-600 dark:text-red-400" role="alert">{error}</p>
				{/if}
				<button
					type="submit"
					disabled={submitting}
					class="w-full rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-semibold py-2.5 shadow-sm transition-colors disabled:opacity-60"
					>{$t('register.submit')}</button
				>
				<p class="text-xs text-center text-ink/50 dark:text-ink-dark/50">{$t('register.approval_note')}</p>
			</form>
		{/if}
		{#snippet footer()}
			{$t('register.have_account')}
			<a href="/account/login" class="font-semibold text-brand-600 dark:text-brand-300 hover:underline"
				>{$t('nav.log_in')}</a
			>
		{/snippet}
	</AuthCard>
{/if}
