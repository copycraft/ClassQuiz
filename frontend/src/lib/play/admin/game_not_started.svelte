<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import ControllerCodeDisplay from '$lib/components/controller/code.svelte';
	import { getLocalization } from '$lib/i18n';
	import Avatar from '$lib/play/avatar/avatar.svelte';
	import { fade, scale } from 'svelte/transition';
	import { onDestroy } from 'svelte';
	import HostTools from './host_tools.svelte';
	import { sounds } from './sounds.svelte';
	import { SocketGameControls } from '$lib/play/admin/socket_game_controls.ts';
	import type { GameState } from '$lib/play/admin/game_state';

	interface Props {
		game_pin: string;
		game_state: GameState;
		socket_game_controls: SocketGameControls;
		cqc_code: string;
	}

	let {
		game_pin,
		game_state = $bindable(),
		socket_game_controls,
		cqc_code = $bindable()
	}: Props = $props();

	let fullscreen_open = $state(false);
	const { t } = getLocalization();
	if (cqc_code === 'null') {
		cqc_code = null;
	}

	const join_url =
		window.location.host === 'classquiz.de' ? 'cquiz.de' : `${window.location.host}/play`;
	// "123456" reads better on a projector as "123 456"
	const pretty_pin = $derived(game_pin.length === 6 ? `${game_pin.slice(0, 3)} ${game_pin.slice(3)}` : game_pin);
	const player_count = $derived(game_state.players.length ?? 0);

	sounds.music(true);
	onDestroy(() => sounds.music(false));
	let known_players = 0;
	$effect(() => {
		if (player_count > known_players) sounds.join();
		known_players = player_count;
	});
	const kick = (username: string) => {
		if (confirm($t('live.remove_confirm', { name: username }))) {
			socket_game_controls.kick_player(username, game_state.players);
		}
	};
</script>

<div class="min-h-screen w-full px-6 py-6 flex flex-col items-center gap-8 text-ink dark:text-ink-dark">
	<div class="w-full max-w-5xl flex justify-end gap-1">
		<HostTools locked={game_state.locked} />
	</div>
	<div class="w-full max-w-5xl grid md:grid-cols-[1fr_auto] gap-6">
		<div
			class="rounded-3xl bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10 shadow-xl shadow-brand-500/10 p-8 flex flex-col justify-center"
		>
			<p class="text-2xl text-ink/70 dark:text-ink-dark/70">
				{$t('host.join_at')}
				<span class="font-bold text-ink dark:text-ink-dark">{join_url}</span>
			</p>
			<p class="mt-4 text-sm font-semibold uppercase tracking-widest text-ink/50 dark:text-ink-dark/50">
				{$t('words.pin')}
			</p>
			<p
				class="font-mono font-black text-7xl md:text-8xl tracking-[0.12em] text-brand-600 dark:text-brand-300 select-all"
			>
				{pretty_pin}
			</p>
		</div>
		<button
			type="button"
			onclick={() => (fullscreen_open = true)}
			class="rounded-3xl bg-white p-4 shadow-xl shadow-brand-500/10 border border-brand-100 dark:border-white/10 hover:scale-[1.02] transition-transform justify-self-center"
			aria-label={$t('host.show_qr')}
			title={$t('host.show_qr')}
		>
			<img alt="QR code to join the game" src="/api/v1/utils/qr/{game_pin}" class="size-44 md:size-56" />
		</button>
	</div>

	{#if cqc_code}
		<div class="w-full max-w-5xl rounded-3xl bg-surface dark:bg-surface-dark border border-brand-100 dark:border-white/10 p-6 text-center">
			<p class="text-lg">{$t('play_page.join_by_entering_code')}</p>
			<ControllerCodeDisplay code={cqc_code} />
		</div>
	{/if}

	<div class="w-full max-w-5xl flex flex-wrap items-center justify-between gap-4">
		<p class="text-3xl font-extrabold">
			{player_count === 1
				? $t('play_page.players_waiting', { count: player_count })
				: $t('play_page.players_waiting_plural', { count: player_count })}
		</p>
		<button
			type="button"
			disabled={player_count < 1}
			onclick={() => socket_game_controls.start_game()}
			class="px-10 py-4 rounded-2xl bg-brand-500 hover:bg-brand-600 text-white text-2xl font-bold shadow-lg shadow-brand-500/30 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
			>{$t('admin_page.start_game')}</button
		>
	</div>

	<div class="w-full max-w-5xl flex flex-wrap gap-4">
		{#each game_state.players as player (player.username)}
			<button
				type="button"
				in:scale|global={{ start: 0.6, duration: 250 }}
				onclick={() => kick(player.username)}
				title={player.connected === false ? $t('host.offline') : $t('host.click_to_kick')}
				class="w-36 px-3 pt-3 pb-2 flex flex-col items-center rounded-2xl bg-brand-100 dark:bg-brand-900/60 border-2 border-brand-200 dark:border-brand-800 text-xl font-semibold hover:border-red-400 hover:text-red-600 hover:line-through transition-colors {player.connected ===
				false
					? 'opacity-40 border-dashed'
					: ''}"
				><Avatar name={player.username} class="size-24" /><span class="w-full truncate"
					>{player.username}</span
				></button
			>
		{:else}
			<p class="text-xl text-ink/50 dark:text-ink-dark/50">{$t('host.waiting_for_players')}</p>
		{/each}
	</div>
</div>

{#if fullscreen_open}
	<button
		type="button"
		class="fixed top-0 left-0 z-50 w-screen h-screen bg-black/60 flex p-4"
		transition:fade|global={{ duration: 80 }}
		onclick={() => (fullscreen_open = false)}
		aria-label="Close"
	>
		<img
			alt="QR code to join the game"
			src="/api/v1/utils/qr/{game_pin}"
			class="object-contain rounded-3xl m-auto h-full bg-white p-6"
		/>
	</button>
{/if}
