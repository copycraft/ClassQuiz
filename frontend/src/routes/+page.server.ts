// SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
// SPDX-FileCopyrightText: 2026 ClassQuiz contributors
//
// SPDX-License-Identifier: MPL-2.0

import type { PageServerLoad } from './$types';

// The homepage is the "join a game" screen for everyone; signed-in teachers reach the dashboard from the navbar.
export const load: PageServerLoad = async ({ parent }) => {
	const { email } = await parent();
	return {
		email
	};
};
