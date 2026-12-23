<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	// Side panel for the teacher during a game: who's here, their score, and removing someone.
	import { getLocalization } from '$lib/i18n';
	import Avatar from '$lib/play/avatar/avatar.svelte';
	import type { SocketGameControls } from './socket_game_controls.ts';
	import type { IGameState } from './game_state.ts';

	interface Props {
		game_state: IGameState;
		socket_game_controls: SocketGameControls;
		onclose: () => void;
	}

	let { game_state = $bindable(), socket_game_controls, onclose }: Props = $props();
	const { t } = getLocalization();

	const score = (name: string) => Number(game_state.player_scores[name] ?? 0);
	const players = $derived(
		[...game_state.players].sort(
			(a, b) => score(b.username) - score(a.username) || a.username.localeCompare(b.username)
		)
	);
	const kick = (username: string) => {
		if (confirm($t('live.remove_confirm', { name: username }))) {
			socket_game_controls.kick_player(username, game_state.players);
		}
	};
</script>

<svelte:window onkeydown={(e) => e.key === 'Escape' && onclose()} />
<aside
	class="fixed right-0 top-14 bottom-0 z-30 w-80 max-w-full overflow-y-auto bg-surface dark:bg-surface-dark border-l border-brand-100 dark:border-white/10 shadow-2xl p-4"
	aria-label={$t('student_paced.players')}
>
	<div class="flex items-center justify-between mb-3">
		<h2 class="text-xl font-extrabold">{$t('student_paced.players')}</h2>
		<button type="button" class="btn-nav" onclick={onclose}>{$t('live.close')}</button>
	</div>
	<ul class="divide-y divide-brand-100 dark:divide-white/10">
		{#each players as player (player.username)}
			<li class="flex items-center gap-3 py-2">
				<Avatar name={player.username} class="size-11" />
				<div class="flex-1 min-w-0">
					<p class="truncate font-semibold">{player.username}</p>
					{#if player.connected === false}
						<p class="text-sm text-amber-700 dark:text-amber-300">{$t('live.offline')}</p>
					{/if}
				</div>
				<span class="tabular-nums">{score(player.username)}</span>
				<button
					type="button"
					class="px-2 py-1 rounded-lg text-sm text-red-700 dark:text-red-300 hover:bg-red-500/10"
					onclick={() => kick(player.username)}>{$t('live.remove')}</button
				>
			</li>
		{/each}
	</ul>
</aside>
