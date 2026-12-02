<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { getLocalization } from '$lib/i18n';
	import { signedIn, pathname } from '$lib/stores';
	import { browser } from '$app/environment';
	import LanguageToggle from './language-toggle.svelte';
	import { registration_disabled } from './config';

	const { t } = getLocalization();

	let darkMode = $state(false);
	if (browser) {
		darkMode =
			localStorage.theme === 'dark' ||
			(!('theme' in localStorage) &&
				window.matchMedia('(prefers-color-scheme: dark)').matches);
	}

	const switchDarkMode = () => {
		localStorage.setItem('theme', darkMode ? 'light' : 'dark');
		window.location.reload();
	};
</script>

<nav
	class="fixed top-0 inset-x-0 z-30 h-16 px-4 sm:px-8 flex items-center justify-between gap-2 bg-page/80 dark:bg-page-dark/80 backdrop-blur-xl border-b border-brand-100/70 dark:border-white/5"
>
	<a
		href="/"
		class="flex items-center gap-2 font-extrabold text-xl tracking-tight text-ink dark:text-ink-dark"
	>
		<span
			class="grid place-items-center size-8 rounded-lg bg-brand-500 text-white text-lg font-black shadow-sm"
			aria-hidden="true">Q</span
		>
		<span class="hidden sm:inline">ClassQuiz</span>
	</a>

	<div class="flex items-center gap-1 sm:gap-2">
		<div class="hidden md:block"><LanguageToggle /></div>
		<button
			type="button"
			class="btn-nav"
			onclick={switchDarkMode}
			aria-label={darkMode ? $t('nav.light_mode') : $t('nav.dark_mode')}
			title={darkMode ? $t('nav.light_mode') : $t('nav.dark_mode')}
		>
			{#if darkMode}
				<svg class="size-5" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"
					><circle cx="12" cy="12" r="4" /><path
						stroke-linecap="round"
						d="M12 2v2m0 16v2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4M2 12h2m16 0h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"
					/></svg
				>
			{:else}
				<svg class="size-5" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"
					><path
						stroke-linecap="round"
						stroke-linejoin="round"
						d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"
					/></svg
				>
			{/if}
		</button>

		{#if $signedIn}
			<a class="btn-nav" href="/dashboard">{$t('words.dashboard')}</a>
			<a class="btn-nav" href="/api/v1/users/logout">{$t('nav.log_out')}</a>
		{:else}
			<a class="btn-nav" href="/account/login?returnTo={$pathname}">{$t('nav.log_in')}</a>
			{#if !registration_disabled}
				<a
					class="px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-semibold shadow-sm transition-colors"
					href="/account/register">{$t('nav.sign_up')}</a
				>
			{/if}
		{/if}
	</div>
</nav>
