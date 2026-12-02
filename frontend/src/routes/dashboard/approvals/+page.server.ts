// SPDX-FileCopyrightText: 2026 ClassQuiz contributors
//
// SPDX-License-Identifier: MPL-2.0

import { redirect } from '@sveltejs/kit';

export const load = async ({ parent }) => {
	const { email } = await parent();
	if (!email) {
		redirect(302, '/account/login?returnTo=/dashboard/approvals');
	}
	return {};
};
