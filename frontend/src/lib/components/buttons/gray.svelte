<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	interface Props {
		disabled?: boolean;
		flex?: boolean;
		href?: undefined | string;
		target?: undefined | string;
		children?: import('svelte').Snippet;
		onclick?: (event: MouseEvent) => void;
	}

	let {
		disabled = false,
		flex = false,
		href = undefined,
		target = '_self',
		children,
		onclick
	}: Props = $props();
</script>

{#if href}
	<a
		{href}
		{target}
		class="w-full px-4 py-2.5 leading-5 font-medium text-ink dark:text-ink-dark transition-colors duration-200 bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10 rounded-xl text-center hover:bg-brand-50 dark:hover:bg-white/5 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-brand-400 disabled:cursor-not-allowed disabled:opacity-50"
		{onclick}
		class:flex
		class:block={!flex}
		class:justify-center={flex}
	>
		{@render children?.()}
	</a>
{:else}
	<button
		{disabled}
		class="w-full px-4 py-2.5 leading-5 font-medium text-ink dark:text-ink-dark transition-colors duration-200 bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10 rounded-xl text-center hover:bg-brand-50 dark:hover:bg-white/5 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-brand-400 disabled:cursor-not-allowed disabled:opacity-50"
		{onclick}
		class:flex
		class:justify-center={flex}
	>
		{@render children?.()}
	</button>
{/if}
