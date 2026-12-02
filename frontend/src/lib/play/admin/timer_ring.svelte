<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	// Countdown ring for the teacher's screen. Runs on the teacher's computer, not the tablets.
	interface Props {
		seconds_left: number;
		total_seconds: number;
	}

	let { seconds_left, total_seconds }: Props = $props();

	const RADIUS = 52;
	const CIRCUMFERENCE = 2 * Math.PI * RADIUS;
	const fraction_left = $derived(total_seconds > 0 ? Math.max(0, seconds_left / total_seconds) : 0);
	const urgent = $derived(seconds_left <= 5);
</script>

<div class="relative size-32 shrink-0" role="timer" aria-live="off" aria-label="{seconds_left} s">
	<svg class="size-full -rotate-90" viewBox="0 0 120 120" aria-hidden="true">
		<circle cx="60" cy="60" r={RADIUS} fill="none" stroke-width="10" class="stroke-brand-100 dark:stroke-white/10" />
		<circle
			cx="60"
			cy="60"
			r={RADIUS}
			fill="none"
			stroke-width="10"
			stroke-linecap="round"
			stroke-dasharray={CIRCUMFERENCE}
			stroke-dashoffset={CIRCUMFERENCE * (1 - fraction_left)}
			class="transition-[stroke-dashoffset] duration-1000 ease-linear {urgent
				? 'stroke-red-500'
				: 'stroke-brand-500'}"
		/>
	</svg>
	<span
		class="absolute inset-0 grid place-items-center text-4xl font-black tabular-nums {urgent
			? 'text-red-500'
			: ''}">{seconds_left}</span
	>
</div>
