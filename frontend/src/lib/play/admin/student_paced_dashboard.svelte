<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	import { socket } from '$lib/socket';
	import HostTools from './host_tools.svelte';
	import { getLocalization } from '$lib/i18n';
	import Avatar from '$lib/play/avatar/avatar.svelte';
	import { QuizQuestionType } from '$lib/quiz_types';
	import type { SpPlayerRow } from '$lib/play/student_paced/types';

	const { t } = getLocalization();

	interface Props {
		game_pin: string;
		game_state: any;
	}

	let { game_pin, game_state = $bindable() }: Props = $props();

	let rows: Record<string, SpPlayerRow> = $state({});
	let view: 'teacher' | 'projector' = $state('teacher');
	let all_finished = $state(false);

	const questions = $derived(game_state.quiz_data?.questions ?? []);
	const answerable = $derived(questions.filter((q) => q.type !== QuizQuestionType.SLIDE).length);

	const handlers: Record<string, (data: any) => void> = {
		sp_state: (data: { players: SpPlayerRow[] }) => {
			const next: Record<string, SpPlayerRow> = {};
			for (const row of data.players) next[row.username] = row;
			rows = next;
		},
		sp_progress: (row: SpPlayerRow) => {
			rows[row.username] = row;
			if (!row.finished) all_finished = false;
		},
		player_joined: (player: { username: string }) => {
			all_finished = false;
			rows[player.username] ??= {
				username: player.username,
				current: null,
				results: {},
				score: 0,
				answered: 0,
				total: answerable,
				finished: false
			};
		},
		player_connection: (d: { username: string; connected: boolean }) => {
			if (rows[d.username]) rows[d.username].connected = d.connected;
		},
		sp_all_finished: () => {
			all_finished = true;
		},
		sp_game_ended: (data: { player_scores: Record<string, number> }) => {
			game_state.player_scores = data.player_scores;
			game_state.final_results = [[]];
		}
	};
	for (const [event, handler] of Object.entries(handlers)) socket.on(event, handler);
	onDestroy(() => {
		for (const [event, handler] of Object.entries(handlers)) socket.off(event, handler);
	});
	// Covers updates sent while this view was mounting, and reloads of the host page.
	onMount(() => socket.emit('sp_get_state'));

	const sorted = $derived(
		Object.values(rows).sort((a, b) => b.score - a.score || a.username.localeCompare(b.username))
	);
	const finished_count = $derived(sorted.filter((r) => r.finished).length);

	const graded = (row: SpPlayerRow) => Object.values(row.results).filter((v) => v !== null);
	const percent = (right: number, total: number) =>
		total === 0 ? '–' : `${Math.round((100 * right) / total)}%`;
	const row_accuracy = (row: SpPlayerRow) => {
		const g = graded(row);
		return percent(g.filter(Boolean).length, g.length);
	};
	const class_accuracy = $derived.by(() => {
		const all = sorted.flatMap(graded);
		return percent(all.filter(Boolean).length, all.length);
	});

	type Cell = 'right' | 'wrong' | 'vote' | 'current' | 'pending' | 'slide';
	const cell = (row: SpPlayerRow, index: number): Cell => {
		if (questions[index]?.type === QuizQuestionType.SLIDE) return 'slide';
		const result = row.results[String(index)];
		if (result === true) return 'right';
		if (result === false) return 'wrong';
		if (result === null) return 'vote';
		return row.current === index ? 'current' : 'pending';
	};
	const cell_classes: Record<Cell, string> = {
		right: 'bg-green-200 text-green-900 dark:bg-green-800 dark:text-green-100',
		wrong: 'bg-red-200 text-red-900 dark:bg-red-800 dark:text-red-100',
		vote: 'bg-blue-100 text-blue-900 dark:bg-blue-900 dark:text-blue-100',
		current: 'bg-amber-100 ring-2 ring-amber-500 text-amber-900 dark:bg-amber-900 dark:text-amber-100',
		pending: 'bg-gray-100 dark:bg-gray-700',
		slide: 'bg-transparent text-gray-400'
	};
	const cell_symbol: Record<Cell, string> = {
		right: '✓',
		wrong: '✗',
		vote: '•',
		current: '…',
		pending: '',
		slide: '–'
	};

	const end_game = () => {
		if (confirm($t('student_paced.end_game_confirm'))) socket.emit('end_game');
	};
	const kick = (username: string) => {
		if (confirm(`${$t('words.kick')}: ${username}?`)) {
			socket.emit('kick_player', { username });
			delete rows[username];
		}
	};
</script>

<div class="min-h-screen p-4 flex flex-col gap-4 text-black dark:text-white">
	<div class="flex flex-wrap items-center justify-between gap-2">
		<div class="flex gap-2" role="radiogroup">
			{#each [['teacher', $t('student_paced.teacher_view')], ['projector', $t('student_paced.projector_view')]] as [value, label]}
				<button
					type="button"
					role="radio"
					aria-checked={view === value}
					class="px-3 py-1 rounded-lg ring-2 transition-colors bg-white dark:bg-gray-800"
					class:ring-sky-600={view === value}
					class:ring-gray-300={view !== value}
					onclick={() => (view = value === 'projector' ? 'projector' : 'teacher')}>{label}</button
				>
			{/each}
		</div>
		<div class="flex flex-wrap items-center gap-3">
			<HostTools locked={game_state.locked} />
			<span class="rounded-lg bg-white dark:bg-gray-800 px-3 py-1 shadow"
				>{$t('student_paced.join_at')}: <b class="font-mono text-lg">{game_pin}</b></span
			>
			<button
				type="button"
				class="px-4 py-1 rounded-lg bg-red-600 hover:bg-red-500 text-white transition"
				onclick={end_game}>{$t('student_paced.end_game')}</button
			>
		</div>
	</div>

	<div class="grid grid-cols-3 gap-3">
		<div class="rounded-lg bg-white dark:bg-gray-800 p-3 shadow">
			<p class="text-sm text-gray-500 dark:text-gray-400">{$t('student_paced.finished_count')}</p>
			<p class="text-2xl font-bold">{finished_count} / {sorted.length}</p>
		</div>
		<div class="rounded-lg bg-white dark:bg-gray-800 p-3 shadow">
			<p class="text-sm text-gray-500 dark:text-gray-400">{$t('student_paced.class_accuracy')}</p>
			<p class="text-2xl font-bold">{class_accuracy}</p>
		</div>
		<div class="rounded-lg bg-white dark:bg-gray-800 p-3 shadow">
			<p class="text-sm text-gray-500 dark:text-gray-400">{$t('student_paced.players')}</p>
			<p class="text-2xl font-bold">{sorted.length}</p>
		</div>
	</div>

	{#if all_finished}
		<p class="rounded-lg bg-green-100 dark:bg-green-900 text-green-900 dark:text-green-100 p-3 text-center">
			{$t('student_paced.everyone_finished')}
		</p>
	{/if}

	{#if sorted.length === 0}
		<p class="text-center text-gray-500 dark:text-gray-400 mt-8">{$t('student_paced.no_players')}</p>
	{:else if view === 'teacher'}
		<!-- Per-student right/wrong: for the teacher's own screen, not the projector -->
		<div class="overflow-x-auto rounded-lg bg-white dark:bg-gray-800 shadow">
			<table class="min-w-full text-sm">
				<thead>
					<tr class="text-gray-500 dark:text-gray-400">
						<th class="text-left p-2 sticky left-0 bg-white dark:bg-gray-800"
							>{$t('student_paced.player')}</th
						>
						{#each questions as _, i}
							<th class="p-1 font-normal">{i + 1}</th>
						{/each}
						<th class="p-2 text-right">{$t('student_paced.score')}</th>
						<th class="p-2 text-right">{$t('student_paced.accuracy')}</th>
						<th></th>
					</tr>
				</thead>
				<tbody>
					{#each sorted as row (row.username)}
						<tr class="border-t border-gray-100 dark:border-gray-700">
							<td class="p-2 sticky left-0 bg-white dark:bg-gray-800 whitespace-nowrap">
								{#if row.connected === false}<span
										class="inline-block size-2 rounded-full bg-gray-400 mr-1"
										title={$t('host.offline')}
									></span>{/if}
								<span class:opacity-50={row.connected === false}>{row.username}</span>
								{#if row.finished}<span class="text-green-600" title={$t('student_paced.finished')}>✓</span
									>{/if}
							</td>
							{#each questions as _, i}
								{@const state = cell(row, i)}
								<td class="p-0.5">
									<div
										class="h-7 min-w-7 rounded flex items-center justify-center {cell_classes[state]}"
									>
										{cell_symbol[state]}
									</div>
								</td>
							{/each}
							<td class="p-2 text-right font-mono font-bold">{row.score}</td>
							<td class="p-2 text-right">{row_accuracy(row)}</td>
							<td class="p-2">
								<button
									type="button"
									class="text-gray-400 hover:text-red-600"
									aria-label="{$t('words.kick')} {row.username}"
									onclick={() => kick(row.username)}>✕</button
								>
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	{:else}
		<!-- Safe to project: progress and scores only, no per-question mistakes -->
		<div class="flex flex-col gap-2 max-w-4xl w-full mx-auto">
			<p class="text-center text-4xl my-4">
				{$t('student_paced.join_at')}: <b class="font-mono">{game_pin}</b>
			</p>
			{#each sorted as row, i (row.username)}
				<div class="rounded-lg bg-white dark:bg-gray-800 shadow p-3 flex items-center gap-4">
					<span class="w-8 text-xl text-gray-500">{i + 1}.</span>
					<Avatar name={row.username} class="size-12 -my-2" />
					<span class="w-48 truncate text-xl" class:opacity-40={row.connected === false}>{row.username}</span>
					<div class="flex-1 h-4 rounded-full bg-gray-200 dark:bg-gray-700 overflow-hidden">
						<div
							class="h-full rounded-full transition-all"
							class:bg-green-500={row.finished}
							class:bg-sky-500={!row.finished}
							style="width: {row.total ? (100 * row.answered) / row.total : 0}%"
						></div>
					</div>
					<span class="w-16 text-right text-sm text-gray-500">{row.answered}/{row.total}</span>
					<span class="w-24 text-right text-xl font-mono font-bold">{row.score}</span>
				</div>
			{/each}
		</div>
	{/if}
</div>
