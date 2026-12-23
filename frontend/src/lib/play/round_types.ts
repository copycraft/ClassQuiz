// SPDX-FileCopyrightText: 2026 ClassQuiz contributors
//
// SPDX-License-Identifier: MPL-2.0

/** A player's own result after a question (see round_results in classquiz/socket_server/host_state.py). */
export interface RoundResult {
	question_index: number;
	answered: boolean;
	right: boolean;
	vote: boolean;
	points: number;
	total: number;
	rank: number;
	player_count: number;
	streak: number;
	next_player: { username: string; gap: number } | null;
}

/** Sent before each question, for the "get ready" countdown. */
export interface QuestionIntro {
	question_index: number;
	total: number;
	seconds: number;
	question: string | null; // null in shapes-only mode: it's on the teacher's screen
}
