// SPDX-FileCopyrightText: 2026 ClassQuiz contributors
//
// SPDX-License-Identifier: MPL-2.0

// Sound on the teacher's screen only. Effects are synthesised, so there's nothing to download.
import { browser } from '$app/environment';
import music_url from '$lib/assets/music/1-128.mp3';

const STORAGE_KEY = 'host_sound';

class HostSounds {
	muted = $state(false);
	#context: AudioContext | undefined;
	#music: HTMLAudioElement | undefined;
	#music_wanted = false;

	constructor() {
		if (!browser) return;
		try {
			this.muted = localStorage.getItem(STORAGE_KEY) === 'off';
		} catch {
			/* storage blocked: sound stays on */
		}
		// Browsers only allow sound after a click or key press; start what was waiting for it.
		const unlock = () => {
			this.#context?.resume();
			this.#sync_music();
		};
		window.addEventListener('pointerdown', unlock);
		window.addEventListener('keydown', unlock);
	}

	toggle() {
		this.muted = !this.muted;
		try {
			localStorage.setItem(STORAGE_KEY, this.muted ? 'off' : 'on');
		} catch {
			/* only means the choice isn't remembered */
		}
		this.#sync_music();
	}

	music(on: boolean) {
		this.#music_wanted = on;
		this.#sync_music();
	}

	#sync_music() {
		if (this.#music_wanted && !this.muted) {
			if (!this.#music) {
				this.#music = new Audio(music_url);
				this.#music.loop = true;
				this.#music.volume = 0.25;
			}
			this.#music.play().catch(() => {}); // not allowed yet: retried on the first click
		} else {
			this.#music?.pause();
		}
	}

	#note(frequency: number, at: number, length: number, volume = 0.2, type: OscillatorType = 'triangle') {
		if (this.muted || !browser) return;
		this.#context ??= new AudioContext();
		if (this.#context.state !== 'running') {
			this.#context.resume();
			return;
		}
		const start = this.#context.currentTime + at;
		const oscillator = this.#context.createOscillator();
		const gain = this.#context.createGain();
		oscillator.type = type;
		oscillator.frequency.value = frequency;
		gain.gain.setValueAtTime(volume, start);
		gain.gain.exponentialRampToValueAtTime(0.001, start + length);
		oscillator.connect(gain).connect(this.#context.destination);
		oscillator.start(start);
		oscillator.stop(start + length);
	}

	join = () => this.#note(660, 0, 0.15, 0.12);
	tick = () => this.#note(880, 0, 0.08, 0.15, 'square');
	countdown = () => this.#note(440, 0, 0.2);
	go = () => this.#note(880, 0, 0.45);
	time_up = () => {
		this.#note(220, 0, 1.4, 0.3);
		this.#note(331, 0, 1.1, 0.15);
	};
	results = () => [523, 659, 784].forEach((f, i) => this.#note(f, i * 0.09, 0.3));
	podium = () => {
		this.#note(392, 0.4, 0.4); // 3rd, 2nd and 1st place, in step with the podium
		this.#note(523, 1.2, 0.4);
		[659, 784, 1047].forEach((f, i) => this.#note(f, 2.2 + i * 0.14, i === 2 ? 1.4 : 0.3, 0.25));
	};
}

export const sounds = new HostSounds();
