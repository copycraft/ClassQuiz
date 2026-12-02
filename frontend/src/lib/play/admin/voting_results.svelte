<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	// How many players picked each answer, as horizontal bars (teacher's screen).
	import { onMount } from 'svelte';
	import type { Question } from '$lib/quiz_types';
	import { QuizQuestionType } from '$lib/quiz_types';
	import { kahoot_icons } from '$lib/play/kahoot_mode_assets/kahoot_icons.js';
	import { getLocalization } from '$lib/i18n';

	interface Props {
		data: Array<{ answer: string }>;
		question: Question;
	}

	let { data, question }: Props = $props();
	const { t } = getLocalization();
	const default_colors = ['#ef476f', '#3a86ff', '#ffb703', '#06c48c'];

	const answers: any[] = $derived(question.answers as any[]);
	const counts = $derived(answers.map((a) => data.filter((d) => d.answer === a.answer).length));
	const most = $derived(Math.max(1, ...counts));
	const marks_right = $derived(question.type !== QuizQuestionType.VOTING);

	// Bars start empty and grow in once the screen appears.
	let grown = $state(false);
	onMount(() => {
		const id = requestAnimationFrame(() => (grown = true));
		return () => cancelAnimationFrame(id);
	});
</script>

<div class="flex flex-col gap-4">
	{#each answers as answer, i}
		{@const color = answer.color ?? default_colors[i]}
		<div class="flex items-center gap-4">
			<span class="grid place-items-center size-12 shrink-0 rounded-xl" style="background-color: {color}">
				<img src={kahoot_icons[i]} alt="" class="size-6 invert" />
			</span>
			<div class="flex-1 min-w-0">
				<div class="flex items-baseline justify-between gap-3 text-xl font-semibold">
					<span class="truncate" class:opacity-60={marks_right && !answer.right}>
						{@html answer.answer}
						{#if marks_right && answer.right}<span
								class="text-green-600"
								aria-label={$t('host.right_answer')}>✓</span
							>{/if}
					</span>
					<span class="tabular-nums">{counts[i]}</span>
				</div>
				<div class="mt-1 h-5 rounded-full bg-brand-50 dark:bg-white/5 overflow-hidden">
					<div
						class="h-full rounded-full transition-[width] duration-700 ease-out"
						style="width: {grown ? (100 * counts[i]) / most : 0}%; background-color: {color}"
					></div>
				</div>
			</div>
		</div>
	{/each}
</div>
