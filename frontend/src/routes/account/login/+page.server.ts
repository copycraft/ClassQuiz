// SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
// SPDX-FileCopyrightText: 2026 ClassQuiz contributors
//
// SPDX-License-Identifier: MPL-2.0

import { redirect } from '@sveltejs/kit';

// Only same-site paths: never send someone to another site after logging in.
const safe_return_to = (value: string | null): string =>
	value && value.startsWith('/') && !value.startsWith('//') ? value : '/dashboard';

export async function load({ parent, url }) {
	const return_to = safe_return_to(url.searchParams.get('returnTo'));
	const { email } = await parent();
	if (email) {
		redirect(302, return_to);
	}
	return { return_to };
}
