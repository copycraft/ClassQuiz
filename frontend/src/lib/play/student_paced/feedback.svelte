<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { getLocalization } from '$lib/i18n';
	import { QuizQuestionType } from '$lib/quiz_types';
	import type { SpFeedback } from './types';

	const { t } = getLocalization();
	const AUTO_NEXT_SECONDS = 6;

	interface Props {
		feedback: SpFeedback;
		onnext: () => void;
	}

	let { feedback, onnext }: Props = $props();

	let seconds_left = $state(AUTO_NEXT_SECONDS);
	const interval = setInterval(() => {
		seconds_left -= 1;
		if (seconds_left <= 0) {
			clearInterval(interval);
			onnext();
		}
	}, 1000);
	onDestroy(() => clearInterval(interval));

	const next = () => {
		clearInterval(interval);
		onnext();
	};

	// What to show as the solution, by question type
	const solution = $derived.by((): { label: string; items: string[] } | null => {
		const q = feedback.solution;
		const answers: any = q.answers;
		switch (q.type ?? QuizQuestionType.ABCD) {
			case QuizQuestionType.ABCD:
			case QuizQuestionType.CHECK:
				return {
					label: $t('student_paced.right_answer'),
					items: answers.filter((a) => a.right).map((a) => a.answer)
				};
			case QuizQuestionType.TEXT:
				return {
					label: $t('student_paced.accepted_answers'),
					items: answers.map((a) => a.answer)
				};
			case QuizQuestionType.RANGE:
				return {
					label: $t('student_paced.right_range'),
					items: [`${answers.min_correct} – ${answers.max_correct}`]
				};
			case QuizQuestionType.ORDER:
				return {
					label: $t('student_paced.right_order'),
					items: answers.map((a, i) => `${i + 1}. ${a.answer}`)
				};
			default:
				return null;
		}
	});

	const tone = $derived(
		feedback.vote ? 'vote' : feedback.right ? 'right' : feedback.timed_out ? 'timeout' : 'wrong'
	);
</script>

<div class="min-h-screen flex items-center justify-center p-4">
	<div
		class="w-full max-w-md rounded-lg bg-white dark:bg-gray-800 shadow-lg p-6 flex flex-col gap-4 text-black dark:text-white"
	>
		<p class="text-sm text-gray-500 dark:text-gray-400 text-center">
			{$t('student_paced.question_of', { position: feedback.position, total: feedback.total })}
		</p>
		<div class="text-center">
			<p
				class="text-3xl font-bold"
				class:text-green-600={tone === 'right'}
				class:text-red-600={tone === 'wrong'}
				class:text-amber-600={tone === 'timeout'}
				class:text-gray-700={tone === 'vote'}
				class:dark:text-gray-200={tone === 'vote'}
			>
				{#if tone === 'vote'}{$t('student_paced.vote_recorded')}
				{:else if tone === 'right'}{$t('student_paced.correct')}
				{:else if tone === 'timeout'}{$t('student_paced.time_up')}
				{:else}{$t('student_paced.wrong')}{/if}
			</p>
		</div>

		{#if solution && !feedback.vote}
			<div class="rounded-lg bg-gray-100 dark:bg-gray-700 p-3">
				<p class="text-sm text-gray-500 dark:text-gray-300">{solution.label}</p>
				{#each solution.items as item}
					<p class="text-lg">{item}</p>
				{/each}
			</div>
		{/if}

		<div class="grid grid-cols-2 gap-y-1 text-lg">
			<span class="text-gray-500 dark:text-gray-400">{$t('student_paced.points')}</span>
			<span class="text-right">+{feedback.points}</span>
			<span class="text-gray-500 dark:text-gray-400">{$t('student_paced.total_score')}</span>
			<span class="text-right font-bold">{feedback.total_score}</span>
		</div>

		<button
			type="button"
			class="w-full rounded-lg bg-brand-500 hover:bg-brand-600 text-white text-xl py-3 transition"
			onclick={next}
		>
			{$t('student_paced.next')} ({seconds_left})
		</button>
	</div>
</div>
