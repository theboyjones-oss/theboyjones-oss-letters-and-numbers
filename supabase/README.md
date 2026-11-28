# Online play backend

Supabase project `letters-and-numbers` (ref `rowwyhltcoaiwyyanxjm`, London).

- `profiles` – one per Google account (first name, games played/won)
- `games` – invite (6-character code) or random; holds both players, the clock and the 7 pre-drawn rounds
- `answers` – one per player per round; only accepted while that round's clock (+ lock-in window) is running
- `queue` – random matchmaking, used only through `find_match`

Functions: `create_invite`, `join_invite`, `find_match`, `cancel_match`, `advance`, `finish`, `leave_game`, `server_time`.
Both phones poll the game once a second and run each round from the server's start time, so their clocks match.
