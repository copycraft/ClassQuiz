// SPDX-FileCopyrightText: 2026 ClassQuiz contributors
//
// SPDX-License-Identifier: MPL-2.0

import { socket } from '$lib/socket';
import { decode, encode, random_avatar } from './draw';

/** The character of each player in this game, by name. The server sends them as they join or change. */
export const avatars: Record<string, string> = $state({});
socket.on('avatars', (data: Record<string, string>) => Object.assign(avatars, data));

const STORAGE_KEY = 'avatar';

/** This device's character from last time, or a random one. */
export const load_my_avatar = (): string => {
	try {
		const saved = localStorage.getItem(STORAGE_KEY);
		if (saved) return encode(decode(saved));
	} catch {
		// storage is blocked: a new character each time
	}
	return random_avatar();
};

let send_timer: ReturnType<typeof setTimeout> | undefined;
export const change_my_avatar = (username: string, code: string) => {
	avatars[username] = code;
	try {
		localStorage.setItem(STORAGE_KEY, code);
	} catch {
		// see above
	}
	// Someone tapping through all the hats sends only the one they stop at
	clearTimeout(send_timer);
	send_timer = setTimeout(() => socket.emit('set_avatar', { avatar: code }), 300);
};
