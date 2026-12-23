<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	// Buttons every host screen needs: sound, full screen and locking the lobby.
	import { socket } from '$lib/socket';
	import { getLocalization } from '$lib/i18n';
	import { sounds } from './sounds.svelte';

	interface Props {
		locked: boolean;
	}

	let { locked }: Props = $props();
	const { t } = getLocalization();

	const toggle_fullscreen = () => {
		if (document.fullscreenElement) document.exitFullscreen();
		else document.documentElement.requestFullscreen?.();
	};
	const button =
		'px-3 py-1.5 rounded-lg text-base font-medium whitespace-nowrap transition-colors hover:bg-brand-100 dark:hover:bg-white/10';
</script>

<button
	type="button"
	class="{button} {locked ? 'bg-amber-400/25 text-amber-800 dark:text-amber-200' : ''}"
	aria-pressed={locked}
	title={$t('live.lock_hint')}
	onclick={() => socket.emit('lock_game', { locked: !locked })}
	>{locked ? $t('live.locked') : $t('live.lock')}</button
>
<button type="button" class={button} aria-pressed={!sounds.muted} onclick={() => sounds.toggle()}
	>{sounds.muted ? $t('live.sound_off') : $t('live.sound_on')}</button
>
<button
	type="button"
	class={button}
	onclick={toggle_fullscreen}
	aria-label={$t('host.fullscreen')}
	title={$t('host.fullscreen')}
>
	<svg class="size-5" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"
		><path stroke-linecap="round" d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" /></svg
	>
</button>
