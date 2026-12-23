<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	// Students dress up their character while they wait in the lobby.
	import { getLocalization } from '$lib/i18n';
	import Avatar from './avatar.svelte';
	import { avatars, change_my_avatar } from './avatars.svelte';
	import {
		avatar_from_name,
		COSTUME_COLORS,
		COUNTS,
		decode,
		encode,
		HAIR_COLORS,
		random_avatar,
		SKINS,
		type Part
	} from './draw';

	interface Props {
		username: string;
	}
	let { username }: Props = $props();
	const { t } = getLocalization();

	const TABS: { id: string; parts: Part[] }[] = [
		{ id: 'hair', parts: ['hair_color', 'hair'] },
		{ id: 'costume', parts: ['color', 'costume'] },
		{ id: 'hat', parts: ['color', 'hat'] },
		{ id: 'face', parts: ['skin', 'face'] },
		{ id: 'glasses', parts: ['glasses'] }
	];
	const SWATCHES: Partial<Record<Part, string[]>> = {
		skin: SKINS,
		hair_color: HAIR_COLORS,
		color: COSTUME_COLORS
	};

	let tab = $state(TABS[0]);
	const code = $derived(avatars[username] ?? avatar_from_name(username));
	const mine = $derived(decode(code));
	const choose = (part: Part, option: number) =>
		change_my_avatar(username, encode({ ...mine, [part]: option }));
	const options = (part: Part) => Array.from({ length: COUNTS[part] }, (_, i) => i);
</script>

<div class="flex flex-col items-center gap-3 w-full max-w-2xl">
	<Avatar {code} class="size-40" />
	<button
		type="button"
		class="rounded-xl bg-white text-brand-700 font-bold px-5 py-2"
		onclick={() => change_my_avatar(username, random_avatar())}>{$t('avatar.surprise')}</button
	>

	<div class="w-full rounded-2xl bg-black/20 p-3">
		<div class="flex flex-wrap justify-center gap-1">
			{#each TABS as choice (choice.id)}
				<button
					type="button"
					aria-pressed={tab.id === choice.id}
					class="rounded-xl px-4 py-2 font-bold {tab.id === choice.id ? 'bg-white text-brand-700' : ''}"
					onclick={() => (tab = choice)}>{$t(`avatar.${choice.id}`)}</button
				>
			{/each}
		</div>
		{#each tab.parts as part (part)}
			<div class="mt-3 flex flex-wrap justify-center gap-2">
				{#each options(part) as option (option)}
					{#if SWATCHES[part]}
						<button
							type="button"
							class="size-11 rounded-full border-4 {mine[part] === option ? 'border-white' : 'border-black/20'}"
							style="background: {SWATCHES[part][option]}"
							aria-label="{$t(`avatar.${part}`)} {option + 1}"
							aria-pressed={mine[part] === option}
							onclick={() => choose(part, option)}
						></button>
					{:else}
						<button
							type="button"
							class="rounded-xl border-4 bg-brand-100 {mine[part] === option
								? 'border-white'
								: 'border-transparent'}"
							aria-label="{$t(`avatar.${part}`)} {option + 1}"
							aria-pressed={mine[part] === option}
							onclick={() => choose(part, option)}
						>
							<!-- without the hat, or it would hide the hairstyles -->
							<Avatar
								code={encode({ ...mine, ...(part === 'hair' && { hat: 0 }), [part]: option })}
								class="size-16"
							/>
						</button>
					{/if}
				{/each}
			</div>
		{/each}
	</div>
</div>
