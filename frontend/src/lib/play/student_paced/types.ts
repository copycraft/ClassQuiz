// SPDX-FileCopyrightText: 2026 ClassQuiz contributors
//
// SPDX-License-Identifier: MPL-2.0

// Payloads of the student-paced Socket.IO events (see classquiz/socket_server/student_paced.py).

import type { Question } from '$lib/quiz_types';

export interface SpQuestion {
	question_index: number;
	position: number;
	total: number;
	time_limit: number;
	question: Question;
}

export interface SpFeedback {
	question_index: number;
	right: boolean;
	vote: boolean;
	timed_out: boolean;
	points: number;
	total_score: number;
	solution: Question;
	position: number;
	total: number;
}

export interface SpFinished {
	score: number;
	rank: number;
	player_count: number;
	right: number;
	total: number;
}

export interface LeaderboardEntry {
	username: string;
	score: number;
}

export interface SpPlayerRow {
	username: string;
	connected?: boolean;
	current: number | null;
	results: Record<string, boolean | null>;
	score: number;
	answered: number;
	total: number;
	finished: boolean;
}
