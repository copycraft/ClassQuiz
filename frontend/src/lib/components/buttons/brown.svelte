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
		type?: 'button' | 'submit' | 'reset';
		children?: import('svelte').Snippet;
		onclick?: (event: MouseEvent) => void;
	}

	let {
		disabled = false,
		flex = false,
		href = undefined,
		target = '_self',
		type = 'button',
		children,
		onclick
	}: Props = $props();
</script>

{#if href}
	<a
		{href}
		{target}
		{disabled}
		class:opacity-50={disabled}
		class:cursor-not-allowed={disabled}
		class:pointer-events-none={disabled}
		class="w-full px-4 py-2.5 leading-5 font-semibold text-white bg-brand-500 hover:bg-brand-600 rounded-xl text-center shadow-sm transition-colors duration-200 outline-hidden focus-visible:ring-2 focus-visible:ring-brand-300 hover:cursor-pointer disabled:cursor-not-allowed disabled:opacity-50"
		{onclick}
		class:flex
		class:justify-center={flex}
	>
		{@render children?.()}
	</a>
{:else}
	<button
		{disabled}
		{type}
		class="w-full px-4 py-2.5 leading-5 font-semibold text-white bg-brand-500 hover:bg-brand-600 rounded-xl text-center shadow-sm transition-colors duration-200 outline-hidden focus-visible:ring-2 focus-visible:ring-brand-300 hover:cursor-pointer disabled:cursor-not-allowed disabled:opacity-50"
		{onclick}
		class:flex
		class:justify-center={flex}
	>
		{@render children?.()}
	</button>
{/if}
