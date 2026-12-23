<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { socket } from '$lib/socket';
	import { getLocalization } from '$lib/i18n';
	import { navbarVisible } from '$lib/stores.svelte.ts';
	import SomeAdminScreen from '$lib/admin.svelte';
	import StudentPacedDashboard from '$lib/play/admin/student_paced_dashboard.svelte';
	import GameNotStarted from '$lib/play/admin/game_not_started.svelte';
	import { browser } from '$app/environment';
	import { onMount } from 'svelte';
	import FinalResults from '$lib/play/admin/final_results.svelte';
	import { page } from '$app/state';
	import { SocketGameControls } from '$lib/play/admin/socket_game_controls.ts';
	import type { IGameState } from '$lib/play/admin/game_state.ts';
	import { QuizQuestionType, type QuizData } from '$lib/quiz_types';
	import type { Player, PlayerAnswer } from '$lib/admin';
	import { tinykeys } from '$lib/tinykeys';
	import { sounds } from '$lib/play/admin/sounds.svelte';

	navbarVisible.visible = false;

	const { t } = getLocalization();

	// let gameData = {
	// 	game_id: 'a7ddb6af-79ab-45e0-b996-6254c1ad9818',
	// 	game_pin: '66190765'

	interface Props {
		// };
		data: any;
	}

	class GameState implements IGameState {
		public game_id: string;
		public players: Player[];
		public player_scores: Record<string, number>;
		public selected_question: number;
		public timer_res: string;
		public question_results: any;
		public answer_count: number;
		public answered: string[];
		public shown_question_now: number;
		public final_results: Array<null> | Array<Array<PlayerAnswer>>;
		public game_started: boolean;
		public quiz_data: QuizData;
		public control_visible: boolean;
		public locked: boolean;

		constructor(game_id: string) {
			this.game_id = game_id;
			this.players = $state([]);
			this.player_scores = $state({});
			this.selected_question = $state(-1);
			this.timer_res = $state(undefined);
			this.quiz_data = $state(null);
			this.control_visible = $state(true);
			this.locked = $state(false);
			this.shown_question_now = $state(-1);
			this.final_results = $state([null]);
			this.game_started = $state(false);
			this.question_results = $state(null);
			this.answer_count = $state(0);
			this.answered = $state([]);
		}

		is_game_ready_to_start(): boolean {
			return !this.game_started && this.players.length > 0;
		}

		is_game_starting(): boolean {
			return this.game_started && this.selected_question === -1;
		}

		is_active_question_last_question(): boolean {
			return this.selected_question + 1 === this.quiz_data.questions.length;
		}

		is_question_results_visible(): boolean {
			return this.timer_res === '0' && this.question_results !== null;
		}

		is_active_question_slide(): boolean {
			return (
				this.quiz_data?.questions?.[this.selected_question]?.type === QuizQuestionType.SLIDE
			);
		}

		is_question_ended(): boolean {
			return (
				this.timer_res === '0' &&
				this.question_results === null &&
				this.selected_question !== -1
			);
		}

		is_question_still_ongoing(): boolean {
			return this.timer_res !== '0' && this.selected_question !== -1;
		}
	}

	let { data }: Props = $props();
	let game_mode = $state();
	let { auto_connect, game_token } = $state(data);
	const game_pin = data.game_pin;
	let errorMessage = $state('');
	let success = $state(false);
	let dataexport_download_a = $state();
	let warnToLeave = true;
	let export_token = $state(undefined);

	const socket_game_controls: SocketGameControls = new SocketGameControls(socket);
	let game_state: GameState = $state(new GameState(game_token));

	const connect = async () => {
		socket.emit('register_as_admin', {
			game_pin: game_pin,
			game_id: game_token
		});
		const res = await fetch(`/api/v1/quiz/play/check_captcha/${game_pin}`);
		const json = await res.json();
		game_mode = json.game_mode;
	};
	onMount(() => {
		if (auto_connect) {
			connect();
		}
		tinykeys(window, {
			Enter: next_action,
			Space: next_action
		});
	});
	socket.on('session_id', (d) => {
		const session_id = d.session_id;
	});

	// After a reload or a dropped connection the server sends where the game stands.
	const apply_state = (s) => {
		game_state.players = s.players;
		game_state.player_scores = s.player_scores;
		game_state.game_started = s.started;
		game_state.locked = s.locked;
		if (!s.started || s.pacing === 'student') return;
		game_state.answered = s.answered;
		game_state.answer_count = s.answered.length;
		if (s.current_question < 0) return;
		game_state.selected_question = s.current_question;
		game_state.shown_question_now = s.current_question;
		if (s.final_results) {
			game_state.timer_res = '0';
			game_state.final_results = s.final_results;
		} else if (s.question_results) {
			game_state.timer_res = '0';
			game_state.question_results = s.question_results;
		} else {
			game_state.question_results = null;
			game_state.timer_res = String(s.seconds_left);
		}
	};

	socket.on('registered_as_admin', (data) => {
		game_state.quiz_data = JSON.parse(data['game']);
		if (data.state) apply_state(data.state);
		success = true;
	});
	let connection_lost = $state(false);
	socket.on('disconnect', () => (connection_lost = true));
	// The connection came back (Wi-Fi blip, server restart): register again, the server restores the game.
	socket.on('connect', () => {
		connection_lost = false;
		if (success) connect();
	});
	socket.on('player_joined', (int_data) => {
		game_state.players = [
			...game_state.players.filter((p) => p.username !== int_data.username),
			{ ...int_data, connected: true }
		];
	});
	socket.on('lock_changed', (d) => (game_state.locked = d.locked));
	socket.on('player_connection', (d) => {
		const player = game_state.players.find((p) => p.username === d.username);
		if (player) player.connected = d.connected;
	});
	socket.on('final_scores', (d) => {
		game_state.player_scores = d.player_scores;
	});
	socket.on('game_not_found', () => (errorMessage = $t('live.game_over')));
	socket.on('already_registered_as_admin', () => {
		// eslint-disable-next-line @typescript-eslint/ban-ts-comment
		// @ts-ignore
		errorMessage = $t('admin_page.already_registered_as_admin');
	});

	socket.on('start_game', (_) => {
		game_state.game_started = true;
	});

	socket.on('control_visibility', (data) => {
		game_state.control_visible = data.visible;
	});

	/*	socket.on('question_results', (int_data) => {
        try {
            int_data = JSON.parse(int_data);
        } catch (e) {
            console.error('Failed to parse question results');
            return;
        }
        question_results = int_data;
    });*/
	socket.on('export_token', (int_data) => {
		warnToLeave = false;
		export_token = int_data;

		setTimeout(() => {
			warnToLeave = true;
		}, 200);
	});

	socket.on('results_saved_successfully', (_) => {
		results_saved = true;
		warnToLeave = false; // the report is safe, leaving loses nothing
	});

	// Same quiz, same settings, new PIN
	let restarting = $state(false);
	const play_again = async () => {
		restarting = true;
		const quiz = game_state.quiz_data;
		const params = new URLSearchParams({
			captcha_enabled: quiz.captcha_enabled ? 'True' : 'False',
			game_mode: quiz.game_mode ?? 'kahoot',
			custom_field: quiz.custom_field ?? '',
			accuracy_only: quiz.options?.accuracy_only ? 'True' : 'False',
			pacing: quiz.options?.pacing ?? 'host'
		});
		const res = await fetch(`/api/v1/quiz/start/${quiz.quiz_id}?${params}`, { method: 'POST' });
		restarting = false;
		if (!res.ok) return alert($t('live.start_failed'));
		const game = await res.json();
		warnToLeave = false;
		window.location.assign(`/admin?token=${game.game_id}&pin=${game.game_pin}&connect=1&cqc_code=null`);
	};
	$effect(() => {
		if (show_final_results) sounds.podium();
	});

	const confirmUnload = () => {
		if (warnToLeave) {
			event.preventDefault();
			// eslint-disable-next-line @typescript-eslint/ban-ts-comment
			// @ts-ignore
			event.returnValue = '';
		}
	};

	const request_answer_export = (e: Event) => {
		e.preventDefault();
		socket.emit('get_export_token');
	};
	const save_quiz = () => {
		socket.emit('save_quiz');
	};

	let darkMode = false;
	if (browser) {
		darkMode =
			localStorage.theme === 'dark' ||
			(!('theme' in localStorage) &&
				window.matchMedia('(prefers-color-scheme: dark)').matches);
	}

	let bg_color = $derived(
		game_state.quiz_data ? game_state.quiz_data.background_color : undefined
	);
	let bg_image = $derived(
		game_state.quiz_data ? game_state.quiz_data.background_image : undefined
	);
	let results_saved = $state(false);

	let show_final_results = $derived(
		JSON.stringify(game_state.final_results) !== JSON.stringify([null])
	);

	let student_paced = $derived(game_state.quiz_data?.options?.pacing === 'student');

	// This function in called in every keyboard event in this page
	const next_action = (event?: KeyboardEvent) => {
		// Enter/Space on a focused button already presses that button
		if ((event?.target as HTMLElement | null)?.closest?.('button, a, input, select')) {
			return;
		}
		if (student_paced) {
			return; // players move on by themselves
		}
		if (
			game_state.is_active_question_last_question() &&
			(game_state.is_question_results_visible() || game_state.is_active_question_slide())
		) {
			socket_game_controls.get_final_results();
		} else if (
			game_state.is_game_starting() ||
			game_state.is_question_results_visible() ||
			game_state.is_active_question_slide()
		) {
			socket_game_controls.set_question_number(game_state.selected_question + 1);
		} else if (game_state.is_question_still_ongoing()) {
			socket_game_controls.show_solutions();
			game_state.timer_res = '0';
		} else if (game_state.is_question_ended()) {
			socket_game_controls.get_question_results(game_token, game_state.shown_question_now);
		} else {
			console.warn('No action available for this event');
		}
	};
</script>

<svelte:window onbeforeunload={confirmUnload} />
{#if connection_lost}
	<div class="fixed bottom-4 inset-x-0 z-50 flex justify-center pointer-events-none">
		<p class="rounded-full bg-amber-500 text-black font-semibold px-5 py-2 shadow-lg">
			{$t('host.reconnecting')}
		</p>
	</div>
{/if}
<svelte:head>
	<title>ClassQuiz - Host</title>
</svelte:head>
<div
	class="min-h-screen min-w-full"
	style="background-repeat: no-repeat;background-size: 100% 100%;background-image: {bg_image
		? `url('${bg_image}')`
		: `unset`}; background-color: {bg_color ? bg_color : 'transparent'}"
	class:text-black={bg_color}
>
	{#if JSON.stringify(game_state.final_results) !== JSON.stringify([null])}
		{#if game_state.control_visible}
			<div class="flex flex-wrap items-center justify-center gap-3 pt-6 px-4">
				<a href="/dashboard" class="action-button">{$t('words.dashboard')}</a>
				<button type="button" class="admin-button" disabled={restarting} onclick={play_again}
					>{$t('live.play_again')}</button
				>
				{#if results_saved}
					<a href="/results/{game_token}" class="action-button">{$t('live.open_report')}</a>
				{:else}
					<button type="button" class="action-button" onclick={save_quiz}>{$t('admin_page.save_results')}</button>
				{/if}
				{#if export_token === undefined}
					<button type="button" class="action-button" onclick={request_answer_export}
						>{$t('admin_page.request_export_results')}</button
					>
				{:else}
					<a
						class="action-button"
						target="_blank"
						href="/api/v1/quiz/export_data/{export_token}?ts={new Date().getTime()}&game_pin={game_pin}"
						>{$t('admin_page.download_export_results')}</a
					>
				{/if}
			</div>
		{/if}
		<FinalResults bind:data={game_state.player_scores} {show_final_results} />
	{/if}
	{#if !success}
		{#if errorMessage !== ''}
			<p class="p-10 text-center text-xl font-semibold text-red-700 dark:text-red-300">{errorMessage}</p>
		{/if}
	{:else if !game_state.game_started}
		<GameNotStarted
			{game_pin}
			bind:game_state
			{socket_game_controls}
			cqc_code={page.url.searchParams.get('cqc_code')}
		/>
	{:else if student_paced}
		{#if !show_final_results}
			<StudentPacedDashboard {game_pin} bind:game_state />
		{/if}
	{:else if !show_final_results}
		<SomeAdminScreen {game_token} {bg_color} bind:game_state />
	{/if}
</div>
<a
	onclick={request_answer_export}
	href="#"
	target="_blank"
	bind:this={dataexport_download_a}
	download=""
	class="absolute size-px overflow-hidden whitespace-nowrap opacity-0">Download</a
>
