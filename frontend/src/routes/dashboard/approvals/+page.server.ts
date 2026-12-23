// SPDX-FileCopyrightText: 2026 ClassQuiz contributors
//
// SPDX-License-Identifier: MPL-2.0

import { redirect } from '@sveltejs/kit';

// Approving sign-ups is part of the admin page now; keeps old links working.
export const load = () => redirect(302, '/dashboard/admin');
