<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	// Results after each question on the teacher's screen: answer chart + leaderboard.
	import VotingResults from './voting_results.svelte';
	import { flip } from 'svelte/animate';
	import { fly } from 'svelte/transition';
	import { onMount } from 'svelte';
	import { getLocalization } from '$lib/i18n';
	import Avatar from '$lib/play/avatar/avatar.svelte';
	import type { Question } from '$lib/quiz_types';
	import { QuizQuestionType } from '$lib/quiz_types';

	const { t } = getLocalization();
	const LEADERBOARD_SIZE = 5;

	interface Props {
		data: any;
		question: Question;
		new_data: Array<{
			username: string;
			answer: string;
			right: boolean;
			time_taken: number;
			score: number;
		}>;
	}

	let { data = $bindable(), question, new_data }: Props = $props();

	// --- Score keeping (unchanged): `data` holds everyone's running total and feeds the final results ---
	const group_username_by_score = (new_d: any[]): object => {
		let ret_data = {};
		for (const i of new_data) {
			ret_data[i.username] = i.score;
		}
		return ret_data;
	};
	let score_by_username = $derived(group_username_by_score(new_data));

	let player_names = $derived(
		Object.keys(data).sort((a, b) => {
			const scoreA = parseFloat(data[a]) || 0;
			const scoreB = parseFloat(data[b]) || 0;
			return scoreB - scoreA;
		})
	);

	if (JSON.stringify(data) === '{}') {
		for (const i of new_data) {
			data[i.username] = 0;
		}
	}

	let show_new_score_clicked = $state(false);

	const show_new_score = () => {
		for (const i of player_names) {
			if (isNaN(data[i])) {
				data[i] = 0;
			}
			data[i] = (score_by_username[i] ?? 0) + data[i];
		}
		for (const i of new_data) {
			if (!data[i.username]) {
				data[i.username] = score_by_username[i.username];
			}
		}
		show_new_score_clicked = true;
		setTimeout(() => {
			data = data;
		}, 800);
	};

	onMount(() => {
		setTimeout(show_new_score, 1000);
	});

	// --- Display ---
	const has_chart = $derived([QuizQuestionType.ABCD, QuizQuestionType.VOTING].includes(question.type));
	const right_count = $derived(new_data.filter((a) => a.right).length);
	const top_players = $derived(player_names.slice(0, LEADERBOARD_SIZE));
	const card =
		'rounded-3xl bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10 shadow-xl shadow-brand-500/10 p-6';
</script>

<div class="w-full max-w-7xl mx-auto px-6 pb-10 grid lg:grid-cols-2 gap-6 text-ink dark:text-ink-dark">
	<section class={card}>
		<h2 class="text-2xl font-extrabold mb-5">{$t('host.answers_chart')}</h2>
		{#if has_chart}
			<VotingResults data={new_data} {question} />
		{:else}
			<div class="grid grid-cols-2 gap-4 text-center">
				<div class="rounded-2xl bg-green-500/10 p-6">
					<p class="text-6xl font-black text-green-600 tabular-nums">{right_count}</p>
					<p class="text-lg">{$t('host.right')}</p>
				</div>
				<div class="rounded-2xl bg-red-500/10 p-6">
					<p class="text-6xl font-black text-red-500 tabular-nums">{new_data.length - right_count}</p>
					<p class="text-lg">{$t('host.wrong')}</p>
				</div>
			</div>
		{/if}
	</section>

	<section class={card}>
		<h2 class="text-2xl font-extrabold mb-5">{$t('host.leaderboard')}</h2>
		<ol class="flex flex-col gap-3">
			{#each top_players as player, i (player)}
				<li
					animate:flip={{ duration: 600 }}
					class="flex items-center gap-3 rounded-2xl px-4 py-3 {i === 0
						? 'bg-accent-400/20'
						: 'bg-brand-50 dark:bg-white/5'}"
				>
					<span
						class="grid place-items-center size-10 shrink-0 rounded-full font-black text-lg {i === 0
							? 'bg-accent-500 text-ink'
							: 'bg-brand-500 text-white'}">{i + 1}</span
					>
					<Avatar name={player} class="size-14 -my-2" />
					<span class="flex-1 min-w-0 truncate text-2xl font-bold">{player}</span>
					{#if show_new_score_clicked}
						<span
							in:fly|global={{ x: 60, duration: 400 }}
							class="px-2 py-0.5 rounded-full font-bold tabular-nums {score_by_username[player]
								? 'bg-green-500/15 text-green-600'
								: 'bg-black/5 dark:bg-white/10 text-ink/50 dark:text-ink-dark/50'}"
							>+{score_by_username[player] ?? 0}</span
						>
					{/if}
					<span class="min-w-16 text-right text-2xl font-black tabular-nums">{data[player]}</span>
				</li>
			{/each}
		</ol>
	</section>
</div>
