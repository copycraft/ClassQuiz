<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	// Full-screen messages on students' devices between questions. Plain colours and text only:
	// old tablets have to keep up, the show happens on the teacher's screen.
	import { getLocalization } from '$lib/i18n';
	import type { RoundResult } from './round_types';
	import Avatar from './avatar/avatar.svelte';
	import AvatarPicker from './avatar/picker.svelte';

	interface Props {
		view: 'lobby' | 'ready' | 'sent' | 'time_up' | 'look_up' | 'result';
		username?: string;
		title?: string;
		intro?: { question_index: number; total: number; question: string | null };
		seconds?: number;
		result?: RoundResult;
	}

	let { view, username = '', title = '', intro, seconds = 0, result }: Props = $props();
	const { t } = getLocalization();

	const background = $derived(
		view !== 'result' || !result || result.vote
			? 'bg-brand-700'
			: result.right
				? 'bg-green-700'
				: result.answered
					? 'bg-red-700'
					: 'bg-slate-700'
	);
	const headline = $derived(
		!result
			? ''
			: !result.answered
				? $t('live.no_answer')
				: result.vote
					? $t('live.vote_counted')
					: result.right
						? $t('live.right')
						: $t('live.wrong')
	);
</script>

<div
	class="min-h-screen w-full flex flex-col items-center justify-center gap-5 px-6 py-10 text-center text-white {background}"
	aria-live="polite"
>
	{#if view === 'lobby'}
		<div>
			<p class="text-4xl font-black break-all">{username}</p>
			<p class="mt-1 text-lg">{$t('live.you_are_in')} {$t('avatar.while_waiting')}</p>
		</div>
		<AvatarPicker {username} />
		<p class="text-white/80">{@html title}</p>
	{:else if view === 'ready' && intro}
		<p class="text-xl font-bold">
			{$t('host.question_counter', { current: intro.question_index + 1, total: intro.total })}
		</p>
		{#if intro.question}
			<p class="text-3xl font-extrabold max-w-3xl">{@html intro.question}</p>
		{:else}
			<p class="text-3xl font-extrabold">{$t('live.get_ready')}</p>
		{/if}
		<p class="text-7xl font-black tabular-nums">{seconds}</p>
	{:else if view === 'sent'}
		<p class="text-4xl font-black">{$t('live.answer_sent')}</p>
		<p class="text-xl">{$t('live.wait_for_others')}</p>
	{:else if view === 'time_up'}
		<p class="text-4xl font-black">{$t('student_paced.time_up')}</p>
		<p class="text-xl">{$t('live.look_up')}</p>
	{:else if view === 'look_up'}
		<p class="text-4xl font-black">{$t('live.look_up')}</p>
	{:else if result}
		<Avatar
			name={username}
			mood={result.vote ? undefined : result.right ? 'happy' : 'sad'}
			class="size-36"
		/>
		<p class="text-5xl font-black">{headline}</p>
		{#if !result.vote}
			<p class="text-3xl font-bold tabular-nums">+{result.points}</p>
		{/if}
		{#if result.streak >= 2}
			<p class="rounded-full bg-black/25 px-5 py-2 text-xl font-bold">
				{$t('live.streak', { count: result.streak })}
			</p>
		{/if}
		<div class="mt-4 rounded-2xl bg-black/25 px-8 py-5">
			{#if result.total > 0}
				<p class="text-2xl font-bold">
					{$t('live.place', { rank: result.rank, count: result.player_count })}
				</p>
			{/if}
			<p class="text-lg tabular-nums">{$t('live.total', { score: result.total })}</p>
			{#if result.next_player}
				<p class="mt-2">
					{$t('live.behind', { gap: result.next_player.gap, name: result.next_player.username })}
				</p>
			{/if}
		</div>
	{/if}
</div>
