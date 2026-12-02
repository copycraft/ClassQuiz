<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { goto } from '$app/navigation';
	import { getLocalization } from '$lib/i18n';
	import { navbarVisible } from '$lib/stores.svelte.ts';
	import { signedIn } from '$lib/stores';

	navbarVisible.visible = true;
	const { t } = getLocalization();

	let pin = $state('');
	let error = $state('');
	const digits = $derived(pin.replace(/\D/g, ''));

	const join = (e: SubmitEvent) => {
		e.preventDefault();
		if (digits.length < 6) {
			error = $t('home.pin_too_short');
			return;
		}
		// The play page checks the PIN by itself and moves on to choosing a name.
		goto(`/play?pin=${digits}`);
	};
</script>

<svelte:head>
	<title>ClassQuiz</title>
</svelte:head>

<main
	class="relative min-h-[calc(100vh-4rem)] flex flex-col items-center px-4 pt-[12vh] pb-6 overflow-hidden"
>
	<div
		aria-hidden="true"
		class="pointer-events-none absolute -top-40 -left-40 size-[28rem] rounded-full bg-brand-300/30 dark:bg-brand-700/20 blur-3xl"
	></div>
	<div
		aria-hidden="true"
		class="pointer-events-none absolute -bottom-48 -right-32 size-[30rem] rounded-full bg-accent-400/25 dark:bg-accent-500/10 blur-3xl"
	></div>

	<div class="relative w-full max-w-md text-center">
		<h1 class="text-4xl sm:text-5xl font-extrabold tracking-tight">{$t('home.title')}</h1>
		<p class="mt-3 text-lg text-ink/70 dark:text-ink-dark/70">{$t('home.subtitle')}</p>

		<form
			onsubmit={join}
			class="mt-8 rounded-3xl bg-surface dark:bg-surface-dark shadow-xl shadow-brand-500/10 border border-brand-100 dark:border-white/10 p-5 sm:p-6 flex flex-col gap-4"
		>
			<label for="pin" class="sr-only">{$t('home.pin_label')}</label>
			<input
				id="pin"
				bind:value={pin}
				oninput={() => (error = '')}
				inputmode="numeric"
				autocomplete="off"
				maxlength="9"
				placeholder={$t('home.pin_label')}
				aria-invalid={error !== ''}
				class="w-full text-center text-4xl font-bold tracking-[0.3em] rounded-2xl border-2 border-brand-100 dark:border-white/10 bg-page dark:bg-page-dark text-ink dark:text-ink-dark py-4 outline-hidden focus:border-brand-500 transition-colors placeholder:tracking-normal placeholder:text-2xl placeholder:font-semibold placeholder:text-ink/30 dark:placeholder:text-ink-dark/30"
			/>
			{#if error}
				<p class="text-sm text-red-600 dark:text-red-400" role="alert">{error}</p>
			{/if}
			<button
				type="submit"
				class="w-full rounded-2xl bg-brand-500 hover:bg-brand-600 active:scale-[0.99] text-white text-xl font-bold py-4 shadow-md transition"
				>{$t('home.join')}</button
			>
		</form>

		<p class="mt-6 text-ink/70 dark:text-ink-dark/70">
			{#if $signedIn}
				<a href="/dashboard" class="font-semibold text-brand-600 dark:text-brand-300 hover:underline"
					>{$t('home.to_dashboard')} →</a
				>
			{:else}
				{$t('home.teacher_hint')}
				<a href="/account/login" class="font-semibold text-brand-600 dark:text-brand-300 hover:underline"
					>{$t('nav.log_in')}</a
				>
				·
				<a
					href="/account/register"
					class="font-semibold text-brand-600 dark:text-brand-300 hover:underline">{$t('nav.sign_up')}</a
				>
			{/if}
		</p>
	</div>

	<footer class="relative mt-auto pt-16 text-sm text-ink/50 dark:text-ink-dark/50 text-center">
		{$t('home.based_on')}
		<a
			href="https://github.com/mawoka-myblock/ClassQuiz"
			target="_blank"
			rel="noopener noreferrer"
			class="underline hover:text-brand-600">ClassQuiz</a
		> by Mawoka · MPL-2.0
	</footer>
</main>
