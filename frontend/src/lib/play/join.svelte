<!--
SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)

SPDX-License-Identifier: MPL-2.0
-->

<script lang="ts">
	import { socket } from '$lib/socket';
	import { onDestroy, onMount } from 'svelte';
	import { browser } from '$app/environment';
	import * as Sentry from '@sentry/browser';
	import { getLocalization } from '$lib/i18n';
	import BrownButton from '$lib/components/buttons/brown.svelte';
	import { hcaptcha_site_key, recaptcha_key, sentry_dsn } from '$lib/config';

	const { t } = getLocalization();

	interface Props {
		game_pin: string;
		game_mode: any;
		username: any;
		avatar?: string;
	}

	let {
		game_pin = $bindable(),
		game_mode = $bindable(),
		username = $bindable(),
		avatar
	}: Props = $props();
	const MIN_NAME = 2;
	let error = $state('');
	let custom_field = $state();
	let custom_field_value = $state();
	let captcha_enabled = $state();

	let hcaptchaSitekey = hcaptcha_site_key;

	let hcaptcha = {
		execute: async (_a, _b) => ({ response: '' }), // eslint-disable-line @typescript-eslint/no-unused-vars
		// eslint-disable-next-line @typescript-eslint/no-empty-function
		render: (_a, _b) => {} // eslint-disable-line @typescript-eslint/no-unused-vars
	};
	let hcaptchaWidgetID;

	onMount(() => {
		if (browser) {
			prefetch_username();
			hcaptcha = window.hcaptcha;
			if (hcaptcha.render) {
				hcaptchaWidgetID = hcaptcha.render('hcaptcha', {
					sitekey: hcaptchaSitekey,
					size: 'invisible',
					theme: 'dark'
				});
			}
		}
	});

	onDestroy(() => {
		if (browser) {
			hcaptcha = {
				execute: async () => ({ response: '' }),
				// eslint-disable-next-line @typescript-eslint/no-empty-function
				render: () => {}
			};
		}
	});

	const prefetch_username = async () => {
		const res = await fetch('/api/v1/users/me');
		if (res.status !== 200) {
			return;
		}
		const json = await res.json();
		username = json.username;
	};

	const set_game_pin = async () => {
		let process_var;
		try {
			process_var = process;
		} catch {
			process_var = { env: { API_URL: undefined } };
		}

		const res = await fetch(
			`${process_var.env.API_URL ?? ''}/api/v1/quiz/play/check_captcha/${game_pin}`
		);
		const json = await res.json();
		game_mode = json.game_mode;
		if (res.status === 200) {
			captcha_enabled = json.enabled;
			custom_field = json.custom_field;
		}
		if (res.status === 404) {
			/*			alertModal.set({
                open: true,
                title: 'Game not found',
                body: 'The game pin you entered seems invalid.'
            });*/
			error = $t('live.game_not_found');
			game_pin = '';
			return;
		}
		if (res.status !== 200) {
			/*			alertModal.set({
                open: true,
                body: `Unknown error with response-code ${res.status}`,
                title: 'Unknown Error'
            });*/
			alert('Unknown error');
			return;
		}
	};

	$effect(() => {
		if (game_pin.length > 5) {
			set_game_pin();
		}
	});

	// Why joining didn't work, shown in the form
	const on_refused = {
		username_already_exists: () => (error = $t('live.name_taken')),
		game_locked: () => (error = $t('live.game_locked')),
		game_already_started: () => (error = $t('live.already_started'))
	};
	for (const [event, handler] of Object.entries(on_refused)) socket.on(event, handler);
	onDestroy(() => {
		for (const [event, handler] of Object.entries(on_refused)) socket.off(event, handler);
	});

	const setUsername = async (e: Event) => {
		e.preventDefault();
		username = username.trim();
		if (username.length < MIN_NAME) {
			error = $t('live.name_too_short');
			return;
		}
		error = '';
		let captcha_resp: string;

		if (captcha_enabled) {
			if (hcaptchaSitekey) {
				try {
					const { response } = await hcaptcha.execute(hcaptchaWidgetID, {
						async: true
					});
					captcha_resp = response;
					socket.emit('join_game', {
						username: username,
						game_pin: game_pin,
						captcha: captcha_resp,
						custom_field: custom_field ? custom_field_value : undefined,
						avatar
					});
				} catch (e) {
					if (sentry_dsn !== null) {
						Sentry.captureException(e);
					}
					/*					alertModal.set({
                        open: true,
                        body: "The captcha failed, which is normal, but most of the time it's fixed by reloading!",
                        title: 'Captcha failed'
                    });*/
					alert('Captcha failed!');
					window.location.reload();
				}
			} else if (recaptcha_key) {
				// eslint-disable-next-line no-undef
				grecaptcha.ready(() => {
					// eslint-disable-next-line no-undef
					grecaptcha.execute(recaptcha_key, { action: 'submit' }).then(function (token) {
						socket.emit('join_game', {
							username: username,
							game_pin: game_pin,
							captcha: token,
							custom_field: custom_field ? custom_field_value : undefined,
							avatar
						});
					});
				});
			}
		} else {
			socket.emit('join_game', {
				username: username,
				game_pin: game_pin,
				captcha: undefined,
				custom_field: custom_field ? custom_field_value : undefined,
				avatar
			});
		}
	};
	socket.on('game_not_found', () => {
		game_pin = '';
		error = $t('live.game_not_found');
	});
	$effect(() => {
		const cleaned = game_pin.replace(/\D/g, '');
		if (game_pin.replace(/\D/g, '') === game_pin) {
			return;
		}
		game_pin = cleaned;
	});
</script>

<svelte:head>
	{#if captcha_enabled && hcaptchaSitekey}
		<script src="https://js.hcaptcha.com/1/api.js" async defer></script>
	{/if}
	{#if recaptcha_key && captcha_enabled}
		<script src="https://www.google.com/recaptcha/api.js?render={recaptcha_key}"></script>
	{/if}
</svelte:head>

{#if game_pin === '' || game_pin.length < 6}
	<div class="flex flex-col justify-center items-center w-screen h-screen px-4">
		<form class="w-full max-w-sm flex flex-col gap-3 rounded-3xl bg-surface dark:bg-surface-dark shadow-xl shadow-brand-500/10 border border-brand-100 dark:border-white/10 p-6">
			<h1 class="text-2xl font-extrabold text-center">{$t('words.game_pin')}</h1>
			<input
				class="w-full text-center text-2xl font-semibold rounded-2xl border-2 border-brand-100 dark:border-white/10 bg-page dark:bg-page-dark text-ink dark:text-ink-dark px-3 py-3 outline-hidden focus:border-brand-500 transition-colors"
				bind:value={game_pin}
				maxlength="6"
				inputmode="numeric"
			/>
			<!--				use:tippy={{content: "Please enter the game pin", sticky: true, placement: 'top'}}-->

			<br />
			{#if error}
				<p class="text-center font-semibold text-red-700 dark:text-red-300" role="alert">{error}</p>
			{/if}
			<div class="mt-2">
				<BrownButton disabled={game_pin.length < 6}>{$t('words.submit')}</BrownButton>
			</div>
		</form>
	</div>
{:else}
	<div class="flex flex-col justify-center items-center w-screen h-screen px-4">
		<form onsubmit={setUsername} class="w-full max-w-sm flex flex-col gap-3 rounded-3xl bg-surface dark:bg-surface-dark shadow-xl shadow-brand-500/10 border border-brand-100 dark:border-white/10 p-6">
			<h1 class="text-2xl font-extrabold text-center">{$t('live.your_name')}</h1>
			<input
				class="w-full text-center text-2xl font-semibold rounded-2xl border-2 border-brand-100 dark:border-white/10 bg-page dark:bg-page-dark text-ink dark:text-ink-dark px-3 py-3 outline-hidden focus:border-brand-500 transition-colors"
				bind:value={username}
				maxlength="17"
			/>
			{#if custom_field}
				<h1 class="text-2xl font-extrabold text-center">{custom_field}</h1>
				<input
					class="w-full text-center text-2xl font-semibold rounded-2xl border-2 border-brand-100 dark:border-white/10 bg-page dark:bg-page-dark text-ink dark:text-ink-dark px-3 py-3 outline-hidden focus:border-brand-500 transition-colors"
					bind:value={custom_field_value}
				/>
			{/if}

			{#if error}
				<p class="text-center font-semibold text-red-700 dark:text-red-300" role="alert">{error}</p>
			{/if}
			<div class="mt-2">
				<BrownButton disabled={username.trim().length < MIN_NAME} onclick={setUsername}
					>{$t('words.submit')}</BrownButton
				>
			</div>
		</form>
	</div>
{/if}
<div
	id="hcaptcha"
	class="h-captcha"
	data-sitekey={hcaptchaSitekey}
	data-size="invisible"
	data-theme="dark"
></div>
