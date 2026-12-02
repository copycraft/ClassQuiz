<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	interface Props {
		id: string;
		label: string;
		value: string;
		type?: 'text' | 'password';
		autocomplete?: AutoFill;
		hint?: string;
		oninput?: () => void;
	}

	let { id, label, value = $bindable(), type = 'text', autocomplete, hint, oninput }: Props = $props();
</script>

<div class="flex flex-col gap-1">
	<label for={id} class="text-sm font-medium text-ink/80 dark:text-ink-dark/80">{label}</label>
	<input
		{id}
		{type}
		{autocomplete}
		bind:value
		{oninput}
		aria-describedby={hint ? `${id}-hint` : undefined}
		class="w-full rounded-xl border-2 border-brand-100 dark:border-white/10 bg-page dark:bg-page-dark text-ink dark:text-ink-dark px-3 py-2.5 outline-hidden focus:border-brand-500 transition-colors"
	/>
	{#if hint}
		<p id="{id}-hint" class="text-xs text-ink/50 dark:text-ink-dark/50">{hint}</p>
	{/if}
</div>
