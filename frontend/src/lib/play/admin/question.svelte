<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	// The question as shown on the teacher's screen / projector during a teacher-paced game.
	import { QuizQuestionType } from '$lib/quiz_types';
	import type { QuizData } from '$lib/quiz_types';
	import { get_foreground_color } from '$lib/helpers.js';
	import { kahoot_icons } from '$lib/play/kahoot_mode_assets/kahoot_icons.js';
	import MediaComponent from '$lib/editor/MediaComponent.svelte';
	import TimerRing from './timer_ring.svelte';
	import { getLocalization } from '$lib/i18n';

	interface Props {
		quiz_data: QuizData;
		selected_question: number;
		timer_res: string;
		answer_count: number;
		waiting_for?: string[]; // connected players who haven't answered yet
		default_colors: string[];
	}

	let {
		quiz_data,
		selected_question,
		timer_res = $bindable(),
		answer_count,
		waiting_for = [],
		default_colors
	}: Props = $props();
	const WAITING_SHOWN = 12;

	const { t } = getLocalization();

	const question = $derived(quiz_data.questions[selected_question]);
	const revealed = $derived(timer_res === '0');
	const answers: any = $derived(question.answers);
	const is_choice = $derived(
		[QuizQuestionType.ABCD, QuizQuestionType.VOTING, QuizQuestionType.CHECK].includes(question.type)
	);
	// Votes have no right answer; only real questions highlight it when time is up.
	const marks_right = $derived([QuizQuestionType.ABCD, QuizQuestionType.CHECK].includes(question.type));
	// Order questions: the stored order is the solution, so it's hidden until the reveal.
	const order_items = $derived(
		question.type === QuizQuestionType.ORDER
			? revealed
				? answers
				: [...answers].sort((a, b) => a.answer.localeCompare(b.answer))
			: []
	);
</script>

<div class="w-full max-w-7xl mx-auto px-6 pb-8 flex flex-col gap-6 text-ink dark:text-ink-dark">
	<div
		class="rounded-3xl bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10 shadow-xl shadow-brand-500/10 px-8 py-6"
	>
		<h1 class="text-center text-4xl md:text-5xl font-extrabold leading-tight">
			{@html question.question}
		</h1>
	</div>

	<div class="grid grid-cols-[auto_1fr_auto] items-center gap-6">
		<TimerRing seconds_left={parseInt(timer_res) || 0} total_seconds={parseInt(question.time) || 0} />
		<div class="flex justify-center min-h-0">
			{#if question.image}
				<MediaComponent
					src={question.image}
					muted={false}
					css_classes="max-h-[34vh] w-auto rounded-3xl shadow-xl object-contain"
				/>
			{/if}
		</div>
		<div class="text-center min-w-32">
			<p class="text-6xl font-black tabular-nums">{answer_count}</p>
			<p class="text-lg text-ink/60 dark:text-ink-dark/60">{$t('host.answers')}</p>
		</div>
	</div>

	{#if !revealed && waiting_for.length > 0}
		<div class="flex flex-wrap items-center gap-2 text-lg">
			<span class="text-ink/60 dark:text-ink-dark/60">{$t('host.still_answering')}</span>
			{#each waiting_for.slice(0, WAITING_SHOWN) as name (name)}
				<span class="px-3 py-1 rounded-full bg-brand-50 dark:bg-white/10 font-semibold">{name}</span>
			{/each}
			{#if waiting_for.length > WAITING_SHOWN}
				<span class="text-ink/60 dark:text-ink-dark/60">+{waiting_for.length - WAITING_SHOWN}</span>
			{/if}
		</div>
	{/if}

	{#if is_choice}
		<div class="grid md:grid-cols-2 gap-4">
			{#each answers as answer, i}
				{@const color = answer.color ?? default_colors[i]}
				{@const dimmed = revealed && marks_right && !answer.right}
				<div
					class="relative rounded-2xl min-h-24 flex items-center gap-5 px-5 py-4 shadow-lg transition-all duration-500 {dimmed
						? 'opacity-30 scale-[0.97]'
						: ''}"
					style="background-color: {color}; color: {get_foreground_color(color)}"
				>
					<span class="grid place-items-center size-14 shrink-0 rounded-xl bg-white/90 shadow-sm">
						<img src={kahoot_icons[i]} alt="" class="size-8" />
					</span>
					<span class="text-2xl md:text-3xl font-bold leading-snug">{answer.answer}</span>
					{#if revealed && marks_right && answer.right}
						<span
							class="ml-auto grid place-items-center size-12 shrink-0 rounded-full bg-white text-green-600 text-3xl font-black shadow"
							aria-label={$t('host.right_answer')}>✓</span
						>
					{/if}
				</div>
			{/each}
		</div>
	{:else if question.type === QuizQuestionType.TEXT}
		<div
			class="rounded-3xl bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10 p-8 text-center"
		>
			{#if revealed}
				<p class="text-lg text-ink/60 dark:text-ink-dark/60">{$t('host.accepted_answers')}</p>
				<div class="mt-3 flex flex-wrap justify-center gap-3">
					{#each answers as answer}
						<span class="px-6 py-3 rounded-2xl bg-brand-500 text-white text-3xl font-bold">{answer.answer}</span>
					{/each}
				</div>
			{:else}
				<p class="text-3xl font-semibold">{$t('host.students_typing')}</p>
			{/if}
		</div>
	{:else if question.type === QuizQuestionType.RANGE}
		<div
			class="rounded-3xl bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10 p-8 text-center"
		>
			<p class="text-3xl font-semibold">
				{$t('host.pick_a_number', { min: answers.min, max: answers.max })}
			</p>
			{#if revealed}
				<p class="mt-4 text-4xl font-black text-green-600">
					{$t('host.right_range', { min: answers.min_correct, max: answers.max_correct })}
				</p>
			{/if}
		</div>
	{:else if question.type === QuizQuestionType.ORDER}
		<ol class="grid gap-3">
			{#each order_items as item, i}
				<li
					class="rounded-2xl px-6 py-4 text-2xl font-bold flex items-center gap-4 bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10"
				>
					{#if revealed}
						<span class="grid place-items-center size-10 rounded-full bg-green-600 text-white">{i + 1}</span>
					{/if}
					{item.answer}
				</li>
			{/each}
		</ol>
	{/if}
</div>
