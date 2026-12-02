<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import Question from '$lib/play/question.svelte';
	import type { SpQuestion } from './types';

	interface Props {
		current: SpQuestion;
	}

	let { current }: Props = $props();

	// Created once per question (the parent keys this component by question): the question
	// component edits its question while playing (e.g. reordering), so it gets its own copy.
	// svelte-ignore state_referenced_locally
	let question = $state(structuredClone($state.snapshot(current.question)));
</script>

<div class="text-black dark:text-black">
	<Question
		bind:question
		game_mode="normal"
		question_index={current.question_index}
		solution={undefined}
	/>
</div>
