<!--
SPDX-FileCopyrightText: 2026 ClassQuiz contributors

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	// A player's character. Decorative: the name always stands next to it.
	import { avatars } from './avatars.svelte';
	import { avatar_from_name, draw, type Mood } from './draw';

	interface Props {
		name?: string;
		code?: string; // shows this look instead of the player's own
		mood?: Mood;
		class?: string;
	}

	let { name = '', code, mood, class: classes = 'size-12' }: Props = $props();
	// draw() only builds shapes from its own constants, so this is safe to insert as markup
	const shapes = $derived(draw(code ?? avatars[name] ?? avatar_from_name(name), mood));
</script>

<svg viewBox="0 -8 120 128" class="shrink-0 {classes}" aria-hidden="true">{@html shapes}</svg>
