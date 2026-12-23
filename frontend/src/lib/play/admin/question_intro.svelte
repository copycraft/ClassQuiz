<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	// "Get ready" on the teacher's screen: the class reads the question before the answers appear.
	import { onDestroy } from 'svelte';
	import { getLocalization } from '$lib/i18n';
	import { sounds } from './sounds.svelte';

	interface Props {
		question: string;
		number: number;
		total: number;
		seconds: number;
	}

	let { question, number, total, seconds }: Props = $props();
	const { t } = getLocalization();

	// svelte-ignore state_referenced_locally
	let left = $state(seconds);
	sounds.countdown();
	const interval = setInterval(() => {
		if (left <= 1) return clearInterval(interval);
		left -= 1;
		sounds.countdown();
	}, 1000);
	onDestroy(() => clearInterval(interval));
</script>

<div
	class="fixed inset-0 z-40 flex flex-col items-center justify-center gap-10 px-10 text-center bg-brand-700 text-white"
>
	<p class="text-2xl font-bold">{$t('host.question_counter', { current: number, total })}</p>
	<h1 class="text-5xl md:text-7xl font-black leading-tight max-w-6xl text-balance">{@html question}</h1>
	{#key left}
		<p class="count text-8xl font-black tabular-nums">{left}</p>
	{/key}
</div>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.count {
			animation: pop 350ms ease-out;
		}
	}
	@keyframes pop {
		from {
			transform: scale(1.5);
			opacity: 0.2;
		}
	}
</style>
