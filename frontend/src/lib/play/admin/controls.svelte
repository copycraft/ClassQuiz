<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { QuizQuestionType } from '$lib/quiz_types';
	import { getLocalization } from '$lib/i18n';
	import { SocketGameControls } from '$lib/play/admin/socket_game_controls.ts';
	import type { GameState } from '$lib/play/admin/game_state.ts';
	import HostTools from './host_tools.svelte';
	import PlayersPanel from './players_panel.svelte';

	interface Props {
		bg_color: string;
		socket_game_controls: SocketGameControls;
		game_token: string;
		game_state: GameState;
	}

	let { bg_color, socket_game_controls, game_token, game_state = $bindable() }: Props = $props();

	const { t } = getLocalization();

	const online = $derived(game_state.players.filter((p) => p.connected !== false).length);
	let players_open = $state(false);
	const can_add_time = $derived(
		game_state.selected_question >= 0 &&
			Number(game_state.timer_res) > 0 &&
			game_state.quiz_data.questions[game_state.selected_question].type !== QuizQuestionType.SLIDE
	);
	const end_game = () => {
		if (confirm($t('live.end_confirm'))) socket_game_controls.get_final_results();
	};

	const show_solutions = () => {
		socket_game_controls.show_solutions();
		game_state.timer_res = '0';
	};
</script>

<div
	class="fixed top-0 inset-x-0 h-14 z-20 px-4 flex items-center justify-between gap-4 overflow-x-auto bg-page/85 dark:bg-page-dark/85 backdrop-blur-xl border-b border-brand-100 dark:border-white/10 text-ink dark:text-ink-dark"
	style={bg_color ? `background: ${bg_color}` : undefined}
	class:text-black={bg_color}
>
	<div class="flex items-center gap-2">
		<p class="px-4 py-1.5 rounded-full bg-brand-50 dark:bg-white/10 font-bold tabular-nums whitespace-nowrap">
			{$t('host.question_counter', {
				current: game_state.selected_question === -1 ? 0 : game_state.selected_question + 1,
				total: game_state.quiz_data.questions.length
			})}
		</p>
		<button
			type="button"
			aria-expanded={players_open}
			onclick={() => (players_open = !players_open)}
			class="px-4 py-1.5 rounded-full font-semibold tabular-nums whitespace-nowrap {online < game_state.players.length
				? 'bg-amber-400/20 text-amber-700 dark:text-amber-300'
				: 'bg-brand-50 dark:bg-white/10'}"
			title={$t('host.online_hint')}
		>
			{$t('host.online', { online, total: game_state.players.length })}
		</button>
		<HostTools locked={game_state.locked} />
	</div>
	<div class="flex items-center gap-2">
		<button
			type="button"
			class="px-3 py-1.5 rounded-lg text-red-700 dark:text-red-300 hover:bg-red-500/10 whitespace-nowrap"
			onclick={end_game}>{$t('student_paced.end_game')}</button
		>
		{#if can_add_time}
			<button type="button" class="action-button whitespace-nowrap" onclick={() => socket_game_controls.add_time()}
				>{$t('live.add_time')}</button
			>
		{/if}
		{#if game_state.selected_question + 1 === game_state.quiz_data.questions.length && ((game_state.timer_res === '0' && game_state.question_results !== null) || game_state.quiz_data?.questions?.[game_state.selected_question]?.type === QuizQuestionType.SLIDE)}
			{#if JSON.stringify(game_state.final_results) === JSON.stringify([null])}
				<button
					onclick={() => socket_game_controls.get_final_results()}
					class="admin-button whitespace-nowrap"
					>{$t('admin_page.get_final_results')}
				</button>
			{/if}
		{:else if game_state.timer_res === '0' || game_state.selected_question === -1}
			{#if (game_state.selected_question + 1 !== game_state.quiz_data.questions.length && game_state.question_results !== null) || game_state.selected_question === -1}
				<button
					onclick={() => {
						socket_game_controls.set_question_number(game_state.selected_question + 1);
					}}
					class="admin-button whitespace-nowrap"
					>{$t('admin_page.next_question', {
						question: game_state.selected_question + 2
					})}
				</button>
			{/if}
			{#if game_state.question_results === null && game_state.selected_question !== -1}
				{#if game_state.quiz_data.questions[game_state.selected_question].type === QuizQuestionType.SLIDE}
					<button
						onclick={() => {
							socket_game_controls.set_question_number(
								game_state.selected_question + 1
							);
						}}
						class="admin-button whitespace-nowrap"
						>{$t('admin_page.next_question', {
							question: game_state.selected_question + 2
						})}
					</button>
				{:else if game_state.quiz_data.questions[game_state.selected_question]?.hide_results === true}
					<button
						onclick={() => {
							socket_game_controls.get_question_results(
								game_token,
								game_state.shown_question_now
							);
							setTimeout(() => {
								socket_game_controls.set_question_number(
									game_state.selected_question + 1
								);
							}, 200);
						}}
						class="admin-button whitespace-nowrap"
						>{$t('admin_page.next_question', {
							question: game_state.selected_question + 2
						})}
					</button>
				{:else}
					<button
						onclick={() =>
							socket_game_controls.get_question_results(
								game_token,
								game_state.shown_question_now
							)}
						class="admin-button whitespace-nowrap"
						>{$t('admin_page.show_results')}
					</button>
				{/if}
			{/if}
		{:else if game_state.selected_question !== -1}
			{#if game_state.quiz_data.questions[game_state.selected_question].type === QuizQuestionType.SLIDE}
				<button
					onclick={() => {
						socket_game_controls.set_question_number(game_state.selected_question + 1);
					}}
					class="admin-button whitespace-nowrap"
					>{$t('admin_page.next_question', {
						question: game_state.selected_question + 2
					})}
				</button>
			{:else}
				<button onclick={show_solutions} class="admin-button whitespace-nowrap"
					>{$t('admin_page.stop_time_and_solutions')}
				</button>
			{/if}
		{/if}
	</div>
</div>

{#if players_open}
	<PlayersPanel bind:game_state {socket_game_controls} onclose={() => (players_open = false)} />
{/if}
