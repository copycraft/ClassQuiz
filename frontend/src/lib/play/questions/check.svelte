<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import type { Question } from '$lib/quiz_types';
	import { get_foreground_color } from '$lib/helpers';
	import { kahoot_icons } from '$lib/play/kahoot_mode_assets/kahoot_icons';
	import CircularTimer from '$lib/play/circular_progress.svelte';
	// import CircularTimer from '$lib/play/circular_progress.svelte';
	const default_colors = ['#ef476f', '#3a86ff', '#ffb703', '#06c48c'];

	interface Props {
		question: Question;
		selected_answer?: string;
		game_mode: any;
		timer_res: any;
		circular_progress: any;
	}

	let {
		question,
		selected_answer = $bindable(),
		game_mode,
		timer_res,
		circular_progress
	}: Props = $props();
	let _selected_answers = $state([false, false, false, false]);

	const selectAnswer = (i: number) => {
		_selected_answers[i] = !_selected_answers[i];
		selected_answer = '';
		for (let i = 0; i < _selected_answers.length; i++) {
			if (_selected_answers[i]) {
				selected_answer += String(i);
			}
		}
		selected_answer = selected_answer;
		console.log(_selected_answers, selected_answer);
	};
</script>

<div class="w-full h-[95%]">
	<!--
        <div
            class="absolute top-0 bottom-0 left-0 right-0 m-auto rounded-full h-fit w-fit border-2 border-black shadow-2xl z-50"
        >
            <CircularTimer
                bind:text={timer_res}
                bind:progress={circular_prgoress}
                color="#ef4444"
            />
        </div>
    -->
	<div
		class="absolute top-0 bottom-0 left-0 right-0 m-auto rounded-full h-fit w-fit border-2 border-black shadow-2xl z-40"
	>
		{#if game_mode === 'lite'}
			<span class="grid place-items-center size-20 rounded-full bg-white text-black text-3xl font-bold"
				>{timer_res}</span
			>
		{:else}
			<CircularTimer text={timer_res} progress={circular_progress} color="#ef4444" />
		{/if}
	</div>

	<div class="grid grid-cols-2 auto-rows-fr gap-2 w-full p-2 sm:p-4 h-full">
		{#each question.answers as answer, i}
			<button
				class="rounded-lg h-full flex align-middle justify-center disabled:opacity-60 p-3 border-2 border-black transition-all"
				style="background-color: {answer.color ??
					default_colors[i]}; color: {get_foreground_color(
					answer.color ?? default_colors[i]
				)}"
				onclick={() => selectAnswer(i)}
				class:opacity-100={_selected_answers[i]}
				class:opacity-50={!_selected_answers[i]}
			>
				{#if game_mode === 'kahoot'}
					<img class="h-2/3 inline-block m-auto" alt="Icon" src={kahoot_icons[i]} />
				{:else if game_mode === 'lite'}
					<span class="m-auto flex flex-col items-center gap-2">
						<img class="h-14 max-h-[40%]" alt="" src={kahoot_icons[i]} />
						<span class="text-2xl lg:text-3xl font-bold">{answer.answer}</span>
					</span>
				{:else}
					<p class="m-auto">{answer.answer}</p>
				{/if}
			</button>
		{/each}
	</div>
</div>
