<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { socket } from '$lib/socket';
	import { getLocalization } from '$lib/i18n';
	import { QuizQuestionType } from '$lib/quiz_types';
	import Spinner from '$lib/Spinner.svelte';
	import Slide from '$lib/play/admin/slide.svelte';
	import QuestionHost from './question_host.svelte';
	import Feedback from './feedback.svelte';
	import Finished from './finished.svelte';
	import type { LeaderboardEntry, SpFeedback, SpFinished, SpQuestion } from './types';

	const { t } = getLocalization();

	interface Props {
		current: SpQuestion | undefined;
		feedback: SpFeedback | undefined;
		finished: SpFinished | undefined;
		leaderboard: LeaderboardEntry[];
		username: string;
	}

	let { current, feedback, finished, leaderboard, username }: Props = $props();

	const next = () => socket.emit('sp_next');

	const is_slide = $derived(current?.question.type === QuizQuestionType.SLIDE);
	// After a reload the server re-sends only the feedback, so there may be no current question.
	const answered = $derived(
		feedback !== undefined && (current === undefined || feedback.question_index === current.question_index)
	);

	// When time runs out without an answer, tell the server so the player can move on.
	let timeout: ReturnType<typeof setTimeout> | undefined;
	$effect(() => {
		clearTimeout(timeout);
		if (!current || is_slide || answered) {
			return;
		}
		const question_index = current.question_index;
		timeout = setTimeout(
			() => socket.emit('submit_answer', { question_index, answer: '' }),
			current.time_limit * 1000 + 500
		);
	});
	onDestroy(() => clearTimeout(timeout));
</script>

{#if finished}
	<Finished {finished} {leaderboard} {username} />
{:else if answered}
	{#key feedback.question_index}
		<Feedback {feedback} onnext={next} />
	{/key}
{:else if current}
	{#key current.question_index}
		{#if is_slide}
			<div class="min-h-screen flex flex-col">
				<div class="flex-1"><Slide question={current.question} /></div>
				<div class="p-4 flex justify-center">
					<button
						type="button"
						class="w-full max-w-md rounded-lg bg-brand-500 hover:bg-brand-600 text-white text-xl py-3 transition"
						onclick={next}>{$t('student_paced.continue')}</button
					>
				</div>
			</div>
		{:else}
			<QuestionHost {current} />
		{/if}
	{/key}
	<span
		class="fixed bottom-2 left-2 rounded-full bg-white/80 dark:bg-gray-800/80 px-3 py-1 text-sm text-black dark:text-white shadow"
	>
		{$t('student_paced.question_of', { position: current.position, total: current.total })}
	</span>
{:else}
	<Spinner />
{/if}
