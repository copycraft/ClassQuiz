<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	// import { alertModal } from '$lib/stores';
	import { captcha_enabled } from '$lib/config';
	import { fade } from 'svelte/transition';
	import Spinner from '$lib/Spinner.svelte';
	import { onMount } from 'svelte';
	import { createTippy } from 'svelte-tippy';
	import { getLocalization } from '$lib/i18n';

	const { t } = getLocalization();
	let { quiz_id = $bindable() } = $props();
	let captcha_selected = $state(false);
	let selected_game_mode = $state('kahoot');
	let loading = $state(false);
	let custom_field = $state('');
	let cqcs_enabled = $state(false);
	let randomized_answers = $state(false);
	let accuracy_only = $state(false);
	let pacing: 'host' | 'student' = $state('host');

	const tippy = createTippy({
		arrow: true,
		animation: 'perspective-subtle',
		placement: 'top-start',
		allowHTML: true
	});

	onMount(() => {
		const ls_data = localStorage.getItem('custom_field');
		custom_field = ls_data ? ls_data : '';
	});

	const flag = (value: boolean) => (value ? 'True' : 'False');

	const start_game = async (id: string) => {
		loading = true;
		localStorage.setItem('custom_field', custom_field);
		const params = new URLSearchParams({
			captcha_enabled: flag(captcha_enabled && captcha_selected),
			// Student-paced: there's no shared screen, so phones always show the full question.
			game_mode: pacing === 'student' ? 'normal' : selected_game_mode,
			custom_field,
			cqcs_enabled: flag(cqcs_enabled && pacing === 'host'),
			randomize_answers: flag(randomized_answers),
			accuracy_only: flag(accuracy_only),
			pacing
		});
		const res = await fetch(`/api/v1/quiz/start/${id}?${params}`, {
			method: 'POST'
		});
		if (res.status !== 200) {
			/*			alertModal.set({
				open: true,
				title: 'Start failed',
				body: `Failed to start game, ${await res.text()}`
			});*/
			/*alertModal.subscribe((_) => {
				window.location.assign('/account/login?returnTo=/dashboard');
			});*/
			alert('Starting game failed');
			window.location.assign('/account/login?returnTo=/dashboard');
		} else {
			const data = await res.json();
			// eslint-disable-next-line no-undef
			plausible('Started Game', { props: { quiz_id: id, game_id: data.game_id } });
			window.location.assign(
				`/admin?token=${data.game_id}&pin=${data.game_pin}&connect=1&cqc_code=${data.cqc_code}`
			);
		}
	};

	const on_parent_click = (e: Event) => {
		if (e.target !== e.currentTarget) {
			return;
		}
		quiz_id = null;
	};
	const close_start_game_if_esc_is_pressed = (key: KeyboardEvent) => {
		if (key.code === 'Escape') {
			quiz_id = null;
		}
	};
	onMount(() => {
		document.body.addEventListener('keydown', close_start_game_if_esc_is_pressed);
	});
</script>

<div
	class="fixed top-0 left-0 flex justify-center w-screen h-screen bg-black/60 z-50 px-4"
	transition:fade|global={{ duration: 100 }}
	onclick={on_parent_click}
>
	<div
		class="w-full max-w-3xl max-h-[90vh] overflow-y-auto m-auto rounded-3xl shadow-2xl p-6 flex flex-col gap-5 bg-surface dark:bg-surface-dark text-ink dark:text-ink-dark border border-brand-100 dark:border-white/10"
	>
		<div class="flex justify-center w-full">
			<label
				for="large-toggle"
				class="inline-flex relative items-center cursor-pointer"
				class:pointer-events-none={!captcha_enabled}
				class:opacity-50={!captcha_enabled}
			>
				<input
					type="checkbox"
					bind:checked={captcha_selected}
					id="large-toggle"
					class="sr-only peer"
				/>
				<span
					class="w-14 h-7 bg-gray-200 rounded-full
					peer-focus:outline-hidden peer-focus:ring-4 peer-focus:ring-brand-300
					dark:peer-focus:ring-brand-700 dark:bg-gray-700
					peer-checked:bg-brand-500
					relative
					after:content-['']
					after:absolute after:top-0.5 after:start-[4px]
					after:bg-white after:border-gray-300 after:border
					after:rounded-full after:h-6 after:w-6
					after:transition-all
					peer-checked:after:translate-x-full
					rtl:peer-checked:after:-translate-x-full"
				></span>
				<span class="ms-3 text-sm font-medium"
					>Captcha {captcha_selected ? 'enabled' : 'disabled'}</span
				>
			</label>
		</div>
		{#if captcha_selected}
			<div class="flex justify-center mt-2" in:fade|global>
				<p class="w-1/3">
					{$t('start_game.captcha_message')}
				</p>
				<!-- Todo: Add translation  -->
			</div>
		{/if}

		<div class="grid grid-cols-2 gap-8 mt-4" role="radiogroup">
			{#each [['host', $t('start_game.teacher_paced'), $t('start_game.teacher_paced_description')], ['student', $t('start_game.student_paced'), $t('start_game.student_paced_description')]] as [value, title, description]}
				<button
					type="button"
					role="radio"
					aria-checked={pacing === value}
					class="rounded-2xl border-2 p-4 text-left transition-colors {pacing === value
						? 'border-brand-500 bg-brand-50 dark:bg-brand-500/10'
						: 'border-brand-100 dark:border-white/10 hover:border-brand-300'}"
					onclick={() => (pacing = value === 'student' ? 'student' : 'host')}
				>
					<h2 class="text-center text-xl">{title}</h2>
					<p class="text-sm">{description}</p>
				</button>
			{/each}
		</div>

		<!-- What students' devices show. 'lite' (Fast): question as text, no pictures or animations. -->
		<div class="grid sm:grid-cols-3 gap-4 my-auto" class:hidden={pacing === 'student'} role="radiogroup">
			{#each [['kahoot', $t('words.normal'), $t('start_game.normal_mode_description')], ['lite', $t('start_game.fast_mode'), $t('start_game.fast_mode_description')], ['normal', $t('start_game.old_school_mode'), $t('start_game.old_school_mode_description')]] as [value, title, description]}
				<button
					type="button"
					role="radio"
					aria-checked={selected_game_mode === value}
					class="rounded-2xl border-2 p-4 text-left transition-colors {selected_game_mode === value
						? 'border-brand-500 bg-brand-50 dark:bg-brand-500/10'
						: 'border-brand-100 dark:border-white/10 hover:border-brand-300'}"
					onclick={() => (selected_game_mode = value)}
				>
					<h2 class="text-center text-xl font-semibold">{title}</h2>
					<p class="text-sm mt-1">{description}</p>
				</button>
			{/each}
		</div>
		<div class="flex justify-center items-center my-auto">
			<label class="mr-4">{$t('result_page.custom_field')}</label>
			<input
				bind:value={custom_field}
				class="rounded-xl border-2 border-brand-100 dark:border-white/10 bg-page dark:bg-page-dark px-3 py-2 outline-hidden focus:border-brand-500 placeholder:italic"
				placeholder="Phone Number or Email"
			/>
		</div>
		<div class="flex justify-center w-full my-auto" class:hidden={pacing === 'student'}>
			<label for="cqc-toggle" class="inline-flex relative items-center cursor-pointer">
				<input
					type="checkbox"
					bind:checked={cqcs_enabled}
					id="cqc-toggle"
					class="sr-only peer"
				/>
				<span
					class="w-14 h-7 bg-gray-200 rounded-full
					peer-focus:outline-hidden peer-focus:ring-4 peer-focus:ring-brand-300
					dark:peer-focus:ring-brand-700 dark:bg-gray-700
					peer-checked:bg-brand-500
					relative
					after:content-['']
					after:absolute after:top-0.5 after:start-[4px]
					after:bg-white after:border-gray-300 after:border
					after:rounded-full after:h-6 after:w-6
					after:transition-all
					peer-checked:after:translate-x-full
					rtl:peer-checked:after:-translate-x-full"
				></span>
				<span class="ms-3 text-sm font-medium"
					><a
						href="/controller"
						target="_blank"
						use:tippy={{
							content:
								'ClassQuizControllers are small physical devices to play ClassQuiz. Click to learn more.'
						}}
						class="decoration-dashed underline cursor-help">ClassQuizControllers</a
					>
					are {cqcs_enabled ? 'enabled' : 'disabled'}</span
				>
			</label>
		</div>
		<div class="flex justify-center w-full my-auto">
			<label
				for="randomized-answers-toggle"
				class="inline-flex relative items-center cursor-pointer"
			>
				<input
					type="checkbox"
					bind:checked={randomized_answers}
					id="randomized-answers-toggle"
					class="sr-only peer"
				/>
				<span
					class="w-14 h-7 bg-gray-200 rounded-full
					peer-focus:outline-hidden peer-focus:ring-4 peer-focus:ring-brand-300
					dark:peer-focus:ring-brand-700 dark:bg-gray-700
					peer-checked:bg-brand-500
					relative
					after:content-['']
					after:absolute after:top-0.5 after:start-[4px]
					after:bg-white after:border-gray-300 after:border
					after:rounded-full after:h-6 after:w-6
					after:transition-all
					peer-checked:after:translate-x-full
					rtl:peer-checked:after:-translate-x-full"
				></span>
				<span class="ms-3 text-sm font-medium"> Randomize answers</span>
			</label>
		</div>
		<div class="flex justify-center w-full my-auto">
			<label for="accuracy-only-toggle" class="inline-flex relative items-center cursor-pointer">
				<input
					type="checkbox"
					bind:checked={accuracy_only}
					id="accuracy-only-toggle"
					class="sr-only peer"
				/>
				<span
					class="w-14 h-7 bg-gray-200 rounded-full
					peer-focus:outline-hidden peer-focus:ring-4 peer-focus:ring-brand-300
					dark:peer-focus:ring-brand-700 dark:bg-gray-700
					peer-checked:bg-brand-500
					relative
					after:content-['']
					after:absolute after:top-0.5 after:start-[4px]
					after:bg-white after:border-gray-300 after:border
					after:rounded-full after:h-6 after:w-6
					after:transition-all
					peer-checked:after:translate-x-full
					rtl:peer-checked:after:-translate-x-full"
				></span>
				<span
					class="ms-3 text-sm font-medium decoration-dashed underline cursor-help"
					use:tippy={{ content: $t('start_game.accuracy_only_description') }}
					>{$t('start_game.accuracy_only')}</span
				>
			</label>
		</div>

		<button
			class="mt-2 mx-auto px-10 py-3 rounded-2xl bg-brand-500 hover:bg-brand-600 text-white text-xl font-bold shadow-md transition-colors"
			onclick={() => {
				start_game(quiz_id);
			}}
		>
			{#if loading}
				<Spinner my_20={false} />
			{:else}
				{$t('start_game.start_game')}
			{/if}
		</button>
	</div>
</div>
