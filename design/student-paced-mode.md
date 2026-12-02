# Design: student-paced mode and new game options

Status: steps 1-2 built (see build order). Student-paced games always use the classic display on phones (no shared screen to show the question). `GameOptions` has only the fields built so far; each later step adds its own.

## Goals

Features covered (numbers from the idea list):

| # | Feature | Teacher-paced games | Student-paced games |
|---|---|---|---|
| 1 | Student-paced mode | - | the mode itself |
| 3 | Second chance (toggle) | - | yes |
| 4 | Accuracy-only scoring (toggle) | yes | yes |
| 5 | Shuffled question order + random subset (toggles) | - | yes |
| 6 | Better practice mode | separate page, solo | separate page, solo |
| 7 | Streaks and power-ups (toggle) | - | yes |
| 8 | Teams (toggle) | yes | yes |
| 9 | Teacher reports | yes | yes |

Teacher-paced games behave exactly as today unless the teacher turns on accuracy-only scoring or teams.

## How it works today (relevant parts)

- Starting a game (`POST /api/v1/quiz/start/{quiz_id}`) stores a `PlayGame` in Redis under `game:{pin}`. Options arrive as query parameters: `game_mode` (Kahoot shapes or classic), `captcha_enabled`, `custom_field`, `cqcs_enabled`, `randomize_answers`.
- Everything live runs over Socket.IO (`classquiz/socket_server/__init__.py`). The host sends `set_question_number` and every player gets the same question at the same moment. One shared start time (`game:{pin}:current_time`) is used to score speed.
- `submit_answer` checks the answer, scores it with `calculate_score`, then appends an `AnswerData` to `game_session:{pin}:{question_index}` and adds to `game_session:{pin}:player_scores`.
- Results, export and "save results" (`GameResults` table) all read those same Redis keys.
- Players can't join once a game has started.

The key change is that student-paced mode keeps a **position per player** instead of one shared `current_question`. It still writes answers to the **same Redis keys in the same format**, so results, export and saving keep working with no changes.

## 1. Game options

Add to `PlayGame`:

```python
class GameOptions(BaseModel):
    pacing: Literal["host", "student"] = "host"
    accuracy_only: bool = False         # #4
    teams: int | None = None            # #8, 2-6 teams; None = off
    # student-paced only:
    shuffle_questions: bool = False     # #5
    question_limit: int | None = None   # #5, random subset of N questions
    show_correct_answer: bool = True    # reveal the right answer after each question
    second_chance: bool = False         # #3
    power_ups: bool = False             # #7, streak bonus + power-ups
```

`PlayGame.options: GameOptions = GameOptions()`. Games already in Redis have no `options` field and default to today's behavior.

The start route takes the new options as query parameters, like the existing ones. The server ignores student-only options when `pacing == "host"`.

**Start dialog** (`frontend/src/lib/dashboard/start_game.svelte`):
- A new "Pacing" choice with two cards: *Teacher-paced* / *Student-paced*. It sits next to the existing Kahoot/classic display choice, which still applies in both pacings.
- An "Options" section of toggles. Student-only toggles are hidden when teacher-paced is selected.
- Hardware buzzers (CQCS) and the phone remote are hidden for student-paced, since both depend on a shared current question.

## 2. Student-paced engine (#1)

### Per-player state

One JSON value per player at `game_session:{pin}:sp:{username}`, expiring after 2h like the other game keys:

```json
{
  "order": [3, 0, 5, 1, 4, 2],
  "position": 2,
  "question_sent_at": "2026-11-19T10:31:02.120",
  "time_limit": 30,
  "answered_current": false,
  "phase": "main",
  "retry_queue": [0],
  "streak": 2,
  "power_ups": {"double": 1, "fifty_fifty": 0, "extra_time": 0},
  "double_active": false,
  "team": 1
}
```

Only that player's socket changes their state, one event at a time, so no locking is needed. Double submissions are rejected by checking `answered_current` and that the submitted index equals `order[position]`.

### Flow

1. **Lobby:** the teacher starts the game and players join with PIN and name, as today. When teams are on, each player is put into the smallest team.
2. **Start:** the teacher presses Start. For each player the server builds `order` (shuffled and/or a random subset if those options are on) and sends the first question.
3. **Late joiners are allowed** in student-paced games. Their `order` is built when they join and they start straight away.
4. **Question:** the server sends `sp_question` with the question **without the solutions** (the existing `ReturnQuestion` model), the position ("4 of 20"), the time limit and the power-ups held. It records `question_sent_at`.
5. **Answer:** the player sends `submit_answer`, which is the existing event. The handler branches on `options.pacing`.
   - Time taken is measured from the player's own `question_sent_at` minus their measured ping.
   - Submissions later than the time limit plus 2 seconds count as wrong.
   - The answer is checked with the existing `check_answer` and scored as described in section 3.
   - The `AnswerData` goes to `game_session:{pin}:{question_index}` exactly as today, with two new optional fields: `attempt` (1, or 2 for second chance) and `team`.
6. **Feedback:** the server sends that player only `sp_feedback`, containing:
   - right or wrong
   - the correct answer, if `show_correct_answer` is on
   - points gained, total score and streak
   - any power-up earned
7. **Next:** the player taps Next, or it advances on its own after 3 seconds. The client sends `sp_next` and the server sends the next question. Questions are released one at a time by the server, so the answer key never reaches the device early.
8. **Time runs out:** the client sends `submit_answer` with an empty answer, which is recorded as wrong with 0 points.
9. **End of the player's list:** the server moves to the second chance round if that option is on (section 4). Otherwise it sends `sp_finished` with score, rank and accuracy. A finished player sees a live leaderboard.
10. **End:** the teacher presses *End game*, or the server tells the teacher "All 24 players finished". The server sends the existing `final_results` and the teacher can save results as today.

**Rejoining** (refresh or lost connection) uses the existing `rejoin_game`. In a student-paced game it re-sends the current question with the **remaining** time, so refreshing can't be used to reset the timer.

**Question types:**
- *Slides* appear on the player's device with a Continue button.
- *Votes* are recorded and give 0 points; the feedback says "Answer recorded".
- *Order* answers are shuffled per player, as today.
- *Range*, *Text* and *Check* questions work through the existing `check_answer`.

### Teacher screens

- **Teacher view** (the laptop):
  - A grid with one row per player and one column per question (Q1…Qn in quiz order). Each cell is green for right, red for wrong, a yellow outline for the question they're on now, and grey for not reached yet.
  - Second chance results show as a small badge in the cell.
  - Each row also shows progress (answered/total), accuracy % and score.
  - The grid can be sorted by score, name or progress, and the teacher can kick a player.
- **Projector view:** a progress bar per player and the leaderboard (or team leaderboard), **without** per-player red/green cells, so students' mistakes aren't shown to the class. One button switches between the two views.
- Updates come from a new `sp_progress` event sent to the `admin:{pin}` room after every answer.

### New socket events

| Event | Direction | Payload |
|---|---|---|
| `sp_question` | server → player | `question_index`, `position`, `total`, `question` (no solutions), `time_limit`, `phase`, `power_ups`, `hidden_answers` |
| `submit_answer` | player → server | unchanged |
| `sp_feedback` | server → player | `right`, `solution?`, `points`, `total_score`, `streak`, `streak_bonus`, `earned_power_up?` |
| `sp_next` | player → server | - |
| `sp_use_power_up` | player → server | `type` |
| `sp_power_up_applied` | server → player | `type`, `hidden_answers?`, `time_limit?` |
| `sp_finished` | server → player | `score`, `rank`, `accuracy` |
| `sp_leaderboard` | server → room | top 10 (and team totals); at most every 3 seconds while scores change |
| `sp_progress` | server → `admin:{pin}` | `username`, `team`, `question_index`, `right`, `attempt`, `score`, `answered`, `total`, `finished` |
| `end_game` | host → server | - |

## 3. Scoring

| Situation | Points |
|---|---|
| Right, normal | today's speed formula, 0-1000 |
| Right, accuracy-only (#4) | 1000 flat |
| Right, second chance (#3) | 500 flat |
| Double points active (#7) | ×2 (applied before the streak bonus) |
| Streak bonus (#7) | +100 per correct answer in a row from the 3rd onward, at most +500 |
| Wrong, timed out or vote | 0 |

Accuracy-only applies in teacher-paced games too: in `submit_answer`, `score = 1000 if right else 0`.

## 4. Second chance (#3, toggle, student-paced)

- Wrong or timed-out questions go into `retry_queue`. After the player's last question, they see a "Second chance!" screen, then each missed question once more with its answers reshuffled.
- Scoring is 500 flat for right and 0 for wrong. Streaks and power-ups are paused during this round.
- Answers are stored with `attempt: 2`. Reports count first-attempt accuracy for "% correct" and show second-chance results separately.
- If `show_correct_answer` is on, the first feedback has already shown the right answer, which makes the retry trivial. **With second chance on, the correct answer is shown only after the retry, or for questions answered right first time.**

## 5. Shuffle and random subset (#5, toggles, student-paced)

- **Shuffle:** each player gets their own random order, so neighbours aren't on the same question. A slide stays attached to the question that follows it and moves with it as a block.
- **Random subset:** "Use N random questions" picks N per player. Players may get different questions, and per-question stats then have different numbers of answers, which reports show.

## 6. Streaks and power-ups (#7, toggle, student-paced)

- Every **3 right answers in a row** earns one random power-up. A player holds at most 3.
- **Double points:** the next question scores ×2. It's used before answering and applies to the current question.
- **50/50:** removes half of the wrong choices on a multiple-choice question that has 3 or more choices. The server picks which ones and sends only `hidden_answers`, never the right one.
- **Extra time:** adds 50% to the current question's time. The server extends its own deadline as well.
- Everything is checked on the server: the player must actually hold the power-up, and it must suit the question type.

## 7. Teams (#8, toggle, both pacings)

- The teacher picks 2-6 teams. Each joining player is put in the smallest team. In the lobby, the teacher can click a player to move them to another team.
- Teams are named by colour (Red, Blue, Green, Yellow, Purple, Orange), with matching colours on screen.
- A team's score is the **average** of its members' scores, so a team of 3 isn't punished against a team of 5.
- Team standings appear on the between-question results (teacher-paced), the projector view (student-paced) and the final results, next to individual scores.
- Stored in Redis as `game_session:{pin}:teams` (username → team). When results are saved, they go into new `GameResults.teams` and `GameResults.options` JSON columns, which needs **one Alembic migration**.

## 8. Teacher reports (#9)

ClassQuiz already shows average score, the number correct per question, the number correct per player, and an Excel export. Additions to `/results/[result_id]`:
- **Questions:** % correct on the first try, sorted hardest first. Also shows how often each answer was picked, which reveals the popular wrong answer, plus average time.
- **Players:** click a player to see each question with their answer, right or wrong, the time taken, and their second chance result. Accuracy % is shown next to the score.
- **Teams tab:** shown when teams were on.
- **Quiz history:** on a quiz's results list, the class accuracy for each time it was played, as a small chart (uses the existing `GET /results/list/{quiz_id}`).
- **Export:** adds team and attempt columns.

Most of this is frontend work on data that is already saved.

## 9. Better practice mode (#6, separate, solo)

This builds on the existing `/practice` page, which runs entirely in the browser with no server changes:
- right/wrong feedback after each answer, a score (100 per right answer plus a streak bonus) and a streak counter
- a summary at the end: accuracy, best streak and time taken
- a "Practice the ones I got wrong" button, a shuffle switch, and a personal best saved on that device
- the option to practise your own private quizzes too, not only public ones

## Security notes

- Solutions are never sent before the player answers. Feedback reveals only the question just answered.
- Timing is measured on the server for each player, and late submissions are rejected.
- Power-ups and team changes are checked on the server.
- In any student-paced game, a fast student can tell slower classmates the answers. Shuffle and the random subset reduce this.

## Existing bugs to fix along the way

- `submit_answer` calls `sio.emit("player_answer", {})` without a `room`, so it goes to every client connected to the server, across all games. It should go to `admin:{pin}`.
- The Kahoot importer deletes and recreates the whole search index on every import (`classquiz/kahoot_importer/import_quiz.py`).

## Build order

Each step ships on its own and is tested before the next.

| Step | Contents | Size |
|---|---|---|
| 1 ✅ | Game options plumbing, start dialog, accuracy-only scoring (#4), the `player_answer` / `everyone_answered` fix | Small |
| 2 ✅ | Student-paced engine, player screens, teacher and projector views, late join, rejoin, end game (#1) | Large |
| 3 | Shuffle and subset (#5), show-correct-answer switch, second chance (#3) | Medium |
| 4 | Streaks and power-ups (#7) | Medium |
| 5 | Teams in both pacings, plus the migration (#8) | Medium |
| 6 | Reports (#9) | Medium |
| 7 | Practice mode (#6): independent of the rest, can be built at any point | Small-medium |
