<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	// Centered card shared by the log-in and sign-up pages.
	interface Props {
		title: string;
		subtitle?: string;
		children?: import('svelte').Snippet;
		footer?: import('svelte').Snippet;
	}

	let { title, subtitle, children, footer }: Props = $props();
</script>

<main class="relative min-h-[calc(100vh-4rem)] flex flex-col items-center px-4 pt-[10vh] pb-8 overflow-hidden">
	<div
		aria-hidden="true"
		class="pointer-events-none absolute -top-40 -right-40 size-[26rem] rounded-full bg-brand-300/25 dark:bg-brand-700/20 blur-3xl"
	></div>
	<div
		class="relative w-full max-w-sm rounded-3xl bg-surface dark:bg-surface-dark shadow-xl shadow-brand-500/10 border border-brand-100 dark:border-white/10 p-6 sm:p-8"
	>
		<h1 class="text-2xl font-extrabold tracking-tight text-center">{title}</h1>
		{#if subtitle}
			<p class="mt-1 text-center text-ink/60 dark:text-ink-dark/60">{subtitle}</p>
		{/if}
		<div class="mt-6">{@render children?.()}</div>
	</div>
	{#if footer}
		<div class="relative mt-6 text-center text-ink/70 dark:text-ink-dark/70">{@render footer()}</div>
	{/if}
</main>
