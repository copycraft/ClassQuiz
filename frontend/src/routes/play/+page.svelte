<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<!--suppress ALL -->
<script lang="ts">
	import { socket } from '$lib/socket';
	import JoinGame from '$lib/play/join.svelte';
	import type { Answer, Question as QuestionType } from '$lib/quiz_types';
	import ShowTitle from '$lib/play/title.svelte';
	import Question from '$lib/play/question.svelte';
	import { navbarVisible } from '$lib/stores.svelte.ts';
	import ShowEndScreen from '$lib/play/admin/final_results.svelte';
	import KahootResults from '$lib/play/results_kahoot.svelte';
	import StudentPacedPlayer from '$lib/play/student_paced/player.svelte';
	import type {
		LeaderboardEntry,
		SpFeedback,
		SpFinished,
		SpQuestion
	} from '$lib/play/student_paced/types';
	import { getLocalization } from '$lib/i18n';
	import Cookies from 'js-cookie';
	const { t } = getLocalization();

	interface Props {
		// Exports
		data: any;
	}

	let { data }: Props = $props();
	let { game_pin } = $state(data);

	// Types
	interface GameMeta {
		started: boolean;
	}

	let game_mode = $state();
	let final_results: Array<null> | Array<Array<PlayerAnswer>> = $state([null]);

	interface PlayerAnswer {
		username: string;
		answer: string;
		right: string;
	}

	// Variables init
	let question_index = $state('');
	let unique = $state({});
	navbarVisible.visible = false;
	let answer_results: Array<Answer> = $state();
	let gameData = $state();
	let solution: QuestionType = $state();
	let username = $state('');
	let scores = $state({});
	let gameMeta: GameMeta = $state({
		started: false
	});

	let question: Question = $state();

	// Student-paced games: each player gets their own questions. Listeners live here, not in the
	// student-paced component, so events arriving right after "start" aren't missed while it mounts.
	let student_paced = $derived(gameData?.options?.pacing === 'student');
	let sp_question: SpQuestion | undefined = $state();
	let sp_feedback: SpFeedback | undefined = $state();
	let sp_finished: SpFinished | undefined = $state();
	let sp_leaderboard: LeaderboardEntry[] = $state([]);

	socket.on('sp_question', (data: SpQuestion) => {
		gameMeta.started = true;
		sp_feedback = undefined;
		sp_question = data;
	});
	socket.on('sp_feedback', (data: SpFeedback) => {
		gameMeta.started = true;
		sp_feedback = data;
	});
	socket.on('sp_finished', (data: SpFinished) => {
		gameMeta.started = true;
		sp_finished = data;
	});
	socket.on('sp_leaderboard', (data: LeaderboardEntry[]) => {
		sp_leaderboard = data;
	});
	// Server totals, so the scoreboards are right also after rejoining mid-game
	socket.on('restore_scores', (data: { player_scores: Record<string, number> }) => {
		scores = data.player_scores;
	});
	socket.on('final_scores', (data: { player_scores: Record<string, number> }) => {
		scores = data.player_scores;
	});
	socket.on('sp_game_ended', (data: { player_scores: Record<string, number> }) => {
		scores = data.player_scores;
		final_results = [[]];
		Cookies.remove('joined_game');
	});

	let preventReload = true;

	// Functions
	function restart() {
		unique = {};
	}

	const confirmUnload = (event: Event) => {
		if (preventReload) {
			event.preventDefault();
			// eslint-disable-next-line @typescript-eslint/ban-ts-comment
			// @ts-ignore
			event.returnValue = '';
		}
	};

	socket.on('time_sync', (data) => {
		socket.emit('echo_time_sync', data);
	});

	let connection_lost = $state(false);
	socket.on('disconnect', () => (connection_lost = true));

	// Runs on the first connection and on every reconnect (tablet slept, Wi-Fi dropped, page reloaded).
	socket.on('connect', async () => {
		connection_lost = false;
		const cookie_data = Cookies.get('joined_game');
		if (!cookie_data) {
			return;
		}
		const data = JSON.parse(cookie_data);
		username = data.username;
		game_pin = data.game_pin;
		socket.emit('rejoin_game', {
			old_sid: data.sid,
			username: data.username,
			game_pin: data.game_pin
		});
		const res = await fetch(`/api/v1/quiz/play/check_captcha/${game_pin}`);
		const json = await res.json();
		game_mode = json.game_mode;
	});

	// Socket-events
	socket.on('joined_game', (data) => {
		gameData = data;
		// eslint-disable-next-line no-undef
		plausible('Joined Game', { props: { game_id: gameData.game_id } });
		Cookies.set('joined_game', JSON.stringify({ sid: socket.id, username, game_pin }), {
			expires: 3600
		});
	});
	socket.on('rejoined_game', (data) => {
		gameData = data;
		// Remember this connection, so the next reconnect works too (also when the server matched us by name).
		username = data.username ?? username;
		Cookies.set('joined_game', JSON.stringify({ sid: socket.id, username, game_pin }), {
			expires: 3600
		});
		if (data.started) {
			gameMeta.started = true;
		}
	});

	socket.on('game_not_found', () => {
		const cookie_data = Cookies.get('joined_game');
		if (cookie_data) {
			Cookies.remove('joined_game');
			window.location.reload();
			return;
		}
	});

	socket.on('set_question_number', (data) => {
		solution = undefined;
		restart();
		question = data.question;
		question_index = data.question_index;
		answer_results = undefined;
	});

	socket.on('start_game', () => {
		gameMeta.started = true;
	});

	socket.on('question_results', (data) => {
		restart();
		answer_results = data;
	});

	socket.on('username_already_exists', () => {
		window.alert('Username already exists!');
	});

	socket.on('kick', () => {
		window.alert('You got kicked');
		preventReload = false;
		game_pin = '';
		username = '';
		Cookies.set('kicked', 'value', { expires: 1 });
		window.location.reload();
	});
	socket.on('final_results', (data) => {
		final_results = data;
		Cookies.remove('joined_game');
	});

	socket.on('solutions', (data) => {
		solution = data;
	});

	let bg_color = $derived(gameData ? gameData.background_color : undefined);

	// The rest
</script>

<svelte:window onbeforeunload={confirmUnload} />
{#if connection_lost && gameData !== undefined}
	<div class="fixed top-3 inset-x-0 z-50 flex justify-center pointer-events-none">
		<p class="rounded-full bg-amber-500 text-black font-semibold px-5 py-2 shadow-lg">
			{$t('host.reconnecting')}
		</p>
	</div>
{/if}
<svelte:head>
	<title>ClassQuiz - Play</title>
</svelte:head>
<div
	class="min-h-screen min-w-full"
	style="background: {bg_color ? bg_color : 'transparent'}"
	class:text-black={bg_color}
>
	<div>
		{#if !gameMeta.started && gameData === undefined}
			<JoinGame bind:game_pin bind:game_mode bind:username />
		{:else if JSON.stringify(final_results) !== JSON.stringify([null])}
			<ShowEndScreen bind:data={scores} show_final_results={true} {username} />
		{:else if student_paced && gameMeta.started}
			<StudentPacedPlayer
				current={sp_question}
				feedback={sp_feedback}
				finished={sp_finished}
				leaderboard={sp_leaderboard}
				{username}
			/>
		{:else if gameData !== undefined && question_index === ''}
			<ShowTitle
				title={gameData.title}
				description={gameData.description}
				cover_image={gameData.cover_image}
			/>
		{:else if gameMeta.started && gameData !== undefined && question_index !== '' && answer_results === undefined}
			{#key unique}
				<div class="text-black dark:text-black">
					<Question bind:game_mode bind:question {question_index} {solution} />
				</div>
			{/key}
		{:else if gameMeta.started && answer_results !== undefined}
			{#if answer_results === null}
				<div class="w-full flex justify-center">
					<h1 class="text-3xl">{$t('admin_page.no_answers')}</h1>
				</div>
			{:else}
				<div>
					<h2 class="text-center text-3xl mb-8">{$t('words.result', { count: 2 })}</h2>
				</div>
				{#key unique}
					<KahootResults {username} question_results={answer_results} bind:scores />
				{/key}
			{/if}
		{/if}
	</div>
</div>
