<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	// Final podium, shown on the teacher's screen and on every player's device.
	import { onMount } from 'svelte';
	import { getLocalization } from '$lib/i18n';
	import Avatar from '$lib/play/avatar/avatar.svelte';
	import { fade, fly } from 'svelte/transition';
	import confetti from 'canvas-confetti';

	const { t } = getLocalization();

	interface Props {
		data: any;
		username?: any;
		show_final_results: boolean;
	}

	let { data = $bindable(), username, show_final_results }: Props = $props();

	let player_names = $derived(
		Object.keys(data).sort((a, b) => {
			const scoreA = parseFloat(data[a]) || 0;
			const scoreB = parseFloat(data[b]) || 0;
			return scoreB - scoreA;
		})
	);

	// Podium columns left to right: 2nd, 1st, 3rd. Revealed 3rd -> 2nd -> 1st.
	const podium = [
		{ place: 1, height: 'h-36', color: 'bg-slate-400', delay: 1200 },
		{ place: 0, height: 'h-52', color: 'bg-accent-500', delay: 2200 },
		{ place: 2, height: 'h-28', color: 'bg-amber-700', delay: 400 }
	];
	const CONFETTI_AT = 2600;

	let canvas: HTMLCanvasElement = $state();
	onMount(() => {
		const id = setTimeout(() => {
			confetti.create(canvas, { resize: true, useWorker: true });
			confetti({ particleCount: 200, spread: 160 });
		}, CONFETTI_AT);
		return () => clearTimeout(id);
	});

	const my_place = $derived(player_names.indexOf(username));
</script>

{#if show_final_results}
	<canvas bind:this={canvas} class="pointer-events-none fixed inset-0 w-full h-full"></canvas>
	<div class="w-full max-w-4xl mx-auto px-6 pt-8 pb-32 text-ink dark:text-ink-dark">
		<h1 class="text-center text-5xl font-black tracking-tight">{$t('host.final_results')}</h1>

		<div class="mt-10 grid grid-cols-3 items-end gap-4">
			{#each podium as column}
				{@const name = player_names[column.place]}
				{#if name}
					<div class="flex flex-col items-center min-w-0" in:fly|global={{ y: 120, delay: column.delay, duration: 600 }}>
						<Avatar {name} mood="happy" class={column.place === 0 ? 'size-28 sm:size-36' : 'size-20 sm:size-28'} />
						<p class="w-full text-center text-2xl font-extrabold truncate">{name}</p>
						<p class="text-lg tabular-nums text-ink/70 dark:text-ink-dark/70">{data[name]}</p>
						<div
							class="mt-2 w-full rounded-t-2xl {column.height} {column.color} shadow-lg flex justify-center pt-3 text-5xl font-black text-white"
						>
							{column.place + 1}
						</div>
					</div>
				{:else}
					<div></div>
				{/if}
			{/each}
		</div>

		{#if player_names.length > 3}
			<ol class="mt-6 flex flex-col gap-2" in:fade|global={{ delay: CONFETTI_AT + 400 }}>
				{#each player_names.slice(3, 5) as name, i}
					<li
						class="flex items-center gap-4 rounded-2xl px-5 py-3 bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10"
					>
						<span class="w-8 text-xl font-black text-ink/60 dark:text-ink-dark/60">{i + 4}.</span>
						<Avatar {name} class="size-12 -my-2" />
						<span class="flex-1 min-w-0 truncate text-xl font-bold">{name}</span>
						<span class="text-xl font-black tabular-nums">{data[name]}</span>
					</li>
				{/each}
			</ol>
		{/if}
	</div>

	{#if username && my_place !== -1}
		<div class="fixed bottom-4 inset-x-0 flex justify-center px-4" in:fly|global={{ y: 40, delay: CONFETTI_AT }}>
			<div
				class="rounded-2xl bg-surface dark:bg-surface-dark border-2 border-brand-300 shadow-xl px-6 py-3 text-center"
			>
				<p class="text-lg font-bold">{$t('play_page.your_score', { score: data[username] })}</p>
				<p>{$t('play_page.your_place', { place: my_place + 1 })}</p>
			</div>
		</div>
	{/if}
{/if}
