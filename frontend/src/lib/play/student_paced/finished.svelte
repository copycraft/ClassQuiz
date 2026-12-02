<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { getLocalization } from '$lib/i18n';
	import type { LeaderboardEntry, SpFinished } from './types';

	const { t } = getLocalization();

	interface Props {
		finished: SpFinished;
		leaderboard: LeaderboardEntry[];
		username: string;
	}

	let { finished, leaderboard, username }: Props = $props();

	// The leaderboard keeps updating while others play; prefer the live position when it's in the top list.
	const my_score = $derived(leaderboard.find((e) => e.username === username)?.score ?? finished.score);
	const live_rank = $derived.by(() => {
		const index = leaderboard.findIndex((e) => e.username === username);
		return index === -1 ? finished.rank : index + 1;
	});
</script>

<div class="min-h-screen flex items-center justify-center p-4">
	<div
		class="w-full max-w-md rounded-lg bg-white dark:bg-gray-800 shadow-lg p-6 flex flex-col gap-4 text-black dark:text-white"
	>
		<h1 class="text-3xl font-bold text-center">{$t('student_paced.finished')}</h1>
		<div class="text-center">
			<p class="text-sm text-gray-500 dark:text-gray-400">{$t('student_paced.your_score')}</p>
			<p class="text-5xl font-bold">{my_score}</p>
			<p class="mt-2">
				{$t('student_paced.your_rank', { rank: live_rank, count: finished.player_count })}
			</p>
			<p class="text-gray-500 dark:text-gray-400">
				{$t('student_paced.right_count', { right: finished.right, total: finished.total })}
			</p>
		</div>

		{#if leaderboard.length > 0}
			<div>
				<h2 class="text-lg font-semibold mb-1">{$t('student_paced.leaderboard')}</h2>
				<ol class="divide-y divide-gray-200 dark:divide-gray-700">
					{#each leaderboard as entry, i (entry.username)}
						<li
							class="flex justify-between py-1 px-2 rounded"
							class:bg-blue-100={entry.username === username}
							class:dark:bg-blue-900={entry.username === username}
						>
							<span>{i + 1}. {entry.username}</span>
							<span class="font-mono">{entry.score}</span>
						</li>
					{/each}
				</ol>
			</div>
		{/if}

		<p class="text-center text-sm text-gray-500 dark:text-gray-400">
			{$t('student_paced.waiting_for_end')}
		</p>
	</div>
</div>
