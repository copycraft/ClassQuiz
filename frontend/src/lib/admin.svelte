<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { getLocalization } from '$lib/i18n';
	import { socket } from './socket';
	import { onMount } from 'svelte';
	import { QuizQuestionType } from '$lib/quiz_types';
	import Spinner from '$lib/Spinner.svelte';
	import Controls from '$lib/play/admin/controls.svelte';
	import Question from '$lib/play/admin/question.svelte';
	import QuestionIntro from '$lib/play/admin/question_intro.svelte';
	import { sounds } from '$lib/play/admin/sounds.svelte';
	import { SocketGameControls } from '$lib/play/admin/socket_game_controls.ts';
	import type { IGameState } from '$lib/play/admin/game_state.ts';

	const { t } = getLocalization();
	const default_colors = ['#ef476f', '#3a86ff', '#ffb703', '#06c48c'];

	let final_results_clicked = $state(false);
	let timer_interval: NodeJS.Timeout;

	interface Props {
		game_token: string;
		bg_color: string;
		game_state: IGameState;
	}

	let { game_token, bg_color, game_state = $bindable() }: Props = $props();

	socket.on('get_question_results', () => {
		console.log('get_question_results');
	});
	socket.on('set_question_number', (data) => {
		game_state.timer_res = '0';
		game_state.question_results = null;
		game_state.shown_question_now = data.question_index;
		game_state.timer_res = game_state.quiz_data.questions[data.question_index].time;
		game_state.selected_question = data.question_index;
		intro = undefined;
		game_state.answer_count = 0;
		game_state.answered = [];

		clearInterval(timer_interval);
		timer(game_state.timer_res);
		if (is_slide()) return;
		sounds.go();
		sounds.music(true);
	});

	let intro: { question_index: number; total: number; seconds: number } | undefined = $state();
	socket.on('question_intro', (data) => (intro = data));

	const is_slide = () =>
		game_state.quiz_data.questions[game_state.selected_question]?.type === QuizQuestionType.SLIDE;

	socket.on('time_added', (data) => {
		if (data.question_index !== game_state.selected_question || game_state.timer_res === '0') return;
		seconds += data.seconds;
		const question = game_state.quiz_data.questions[data.question_index];
		question.time = String(Number(question.time) + data.seconds);
		game_state.timer_res = seconds.toString();
	});

	// Time is up, everyone answered or the teacher stopped it: one sound for all of them.
	let was_running = false;
	$effect(() => {
		const left = Number(game_state.timer_res);
		const running = game_state.selected_question >= 0 && left > 0 && !is_slide();
		if (running && left <= 5) sounds.tick();
		if (was_running && !running && !intro) {
			sounds.music(false);
			sounds.time_up();
		}
		was_running = running;
	});

	socket.on('solutions', (_) => {
		game_state.timer_res = '0';
		clearInterval(timer_interval);
	});

	socket.on('final_results', (data) => {
		final_results_clicked = true;
		game_state.timer_res = '0';
		game_state.final_results = data;
		intro = undefined;
		sounds.music(false);
	});

	socket.on('everyone_answered', (_) => {
		game_state.timer_res = '0';
	});

	socket.on('question_results', (data) => {
		game_state.question_results = data;
		game_state.timer_res = '0';
		sounds.results();
	});

	socket.on('player_answer', (d) => {
		game_state.answer_count += 1;
		if (d?.username) game_state.answered = [...game_state.answered, d.username];
	});

	// A reloaded teacher tab comes back mid-question: keep counting down from where the game is.
	onMount(() => {
		if (JSON.stringify(game_state.final_results) !== JSON.stringify([null])) {
			final_results_clicked = true;
		} else if (game_state.selected_question >= 0 && game_state.timer_res && game_state.timer_res !== '0') {
			timer(game_state.timer_res);
		}
	});

	// Connected players who haven't answered the current question yet
	const waiting_for = $derived(
		game_state.players
			.filter((p) => p.connected !== false && !game_state.answered.includes(p.username))
			.map((p) => p.username)
	);

	let seconds = 0;
	const timer = (time: string) => {
		seconds = Number(time);
		timer_interval = setInterval(() => {
			if (game_state.timer_res === '0') {
				clearInterval(timer_interval);
				return;
			} else {
				seconds--;
			}

			game_state.timer_res = seconds.toString();
		}, 1000);
	};

	const socket_game_controls: SocketGameControls = new SocketGameControls(socket);
</script>

{#if intro}
	{#key intro.question_index}
		<QuestionIntro
			question={game_state.quiz_data.questions[intro.question_index].question}
			number={intro.question_index + 1}
			total={intro.total}
			seconds={intro.seconds}
		/>
	{/key}
{/if}
{#if game_state.control_visible}
	<Controls {bg_color} {socket_game_controls} {game_token} bind:game_state />
{/if}
{#if game_state.timer_res !== '0' && game_state.selected_question >= 0}
	<!-- Time left, as a slim bar under the controls -->
	<span
		class="fixed left-0 z-20 h-1.5 rounded-r-full bg-brand-500 transition-[width] duration-1000 ease-linear"
		class:top-14={game_state.control_visible}
		class:top-0={!game_state.control_visible}
		style="width: {(100 /
			parseInt(game_state.quiz_data.questions[game_state.selected_question].time)) *
			parseInt(game_state.timer_res)}vw"
	></span>
{/if}

<div
	class="w-full h-full text-ink dark:text-ink-dark"
	class:pt-20={game_state.control_visible}
	class:pt-8={!game_state.control_visible}
>
	{#if game_state.timer_res !== undefined && !final_results_clicked && !game_state.question_results}
		<!-- Question is shown -->
		{#if game_state.quiz_data.questions[game_state.selected_question].type === QuizQuestionType.SLIDE}
			{#await import('$lib/play/admin/slide.svelte')}
				<Spinner my_20={false} />
			{:then c}
				<c.default
					question={game_state.quiz_data.questions[game_state.selected_question]}
				/>
			{/await}
		{:else}
			<Question
				quiz_data={game_state.quiz_data}
				selected_question={game_state.selected_question}
				timer_res={game_state.timer_res}
				answer_count={game_state.answer_count}
				{waiting_for}
				{default_colors}
			/>
		{/if}
	{/if}
	<br />
	{#if game_state.timer_res === '0' && JSON.stringify(game_state.final_results) === JSON.stringify( [null] ) && game_state.quiz_data.questions[game_state.selected_question].type !== QuizQuestionType.SLIDE && game_state.question_results !== null && game_state.quiz_data.questions[game_state.selected_question]?.hide_results !== true}
		{#if game_state.question_results === undefined}
			{#if !final_results_clicked}
				<div class="w-full flex justify-center px-6">
					<p
						class="rounded-3xl bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10 px-10 py-8 text-3xl font-bold"
					>
						{$t('admin_page.no_answers')}
					</p>
				</div>
			{/if}
		{:else if game_state.quiz_data.questions[game_state.selected_question].type === QuizQuestionType.VOTING}
			{#await import('$lib/play/admin/voting_results.svelte')}
				<Spinner />
			{:then c}
				<div class="w-full max-w-4xl mx-auto px-6 pb-10">
					<section
						class="rounded-3xl bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10 shadow-xl shadow-brand-500/10 p-6"
					>
						<h2 class="text-2xl font-extrabold mb-5">{$t('host.answers_chart')}</h2>
						<c.default
							data={game_state.question_results}
							question={game_state.quiz_data.questions[game_state.selected_question]}
						/>
					</section>
				</div>
			{/await}
		{:else}
			{#await import('$lib/play/admin/results.svelte')}
				<Spinner />
			{:then c}
				<c.default
					bind:data={game_state.player_scores}
					question={game_state.quiz_data.questions[game_state.selected_question]}
					new_data={game_state.question_results}
				/>
			{/await}
		{/if}
	{/if}
	<br />
	{#if game_state.selected_question === -1}
		<div class="flex flex-col items-center justify-center text-center px-6 min-h-[70vh] gap-6">
			<h1 class="text-6xl md:text-7xl font-black tracking-tight">{@html game_state.quiz_data.title}</h1>
			<p class="text-2xl md:text-3xl text-ink/70 dark:text-ink-dark/70 max-w-4xl">
				{@html game_state.quiz_data.description}
			</p>
			{#if game_state.quiz_data.cover_image}
				<img
					class="max-h-[35vh] w-auto rounded-3xl shadow-xl"
					src="/api/v1/storage/download/{game_state.quiz_data.cover_image}"
					alt=""
				/>
			{/if}
		</div>
	{/if}
</div>
