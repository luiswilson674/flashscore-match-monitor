# Flashscore match monitor

Personal football monitor. No payments, paid runners, caches or workflow artifact storage are configured.
Standard GitHub-hosted runners in a public repository are the intended runtime.
GitHub can delay or drop scheduled executions: seven minutes is a target, not a delivery guarantee.
Public repository schedules can stop after 60 days without repository activity.

## Rule 1
At least 10 minutes played, tied score, one team has exactly zero total shots and zero shots on target,
and the other team has at least two shots on target. Both home/away orientations work.
Missing or inconsistent stats never count as zero. Match-level stats cover the entire match.
One notification per match and rule after a successful Telegram response. Failed delivery remains retryable.
Polling can miss conditions which arise and disappear between checks.

## Rule 2
At least 10 minutes played, tied score. Zero shots by either team are allowed.
The absolute difference is at least three shots on target OR at least six total shots.
Both rules require a draw. Each rule has independent notification history; old rule-1 hashes remain valid.

## Competition scope (both rules)
Only the 20 men's national top divisions from the IFFHS 2025 ranking are accepted,
using exact Flashscore league paths from leagues.json. Unknown competitions fail closed.
Lower divisions, cups, international competitions, friendlies, women and youth leagues are excluded.
All regular/championship/relegation stages sharing the same top-division league path are accepted.
Ranking source: https://www.allfootballapp.com/articles/4293728-iffhs-list-strongest-national-league-2025

## Delivery setup
1. Add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID as repository Actions Secrets. Never commit them.
2. Verify the exact private recipient and a test message before adding TELEGRAM_CHAT_ID.
3. The scheduled workflow runs in dry-run mode while TELEGRAM_CHAT_ID is absent.
4. Manual runs default to dry-run. The target schedule covers seven-minute slots across the UTC week.

The browser in this chat successfully displayed live match shots, on-target shots, score and clock.
Rule unit tests pass. A full GitHub runner scan on 2026-11-28 found 209 live matches,
checked all 79 time/score candidates, read numeric shot statistics for 51, and found one rule match.
The scan completed with zero errors; 28 cards without shot coverage were skipped.
Bot identity and Telegram network access were verified.
Private recipient pairing and Telegram test delivery succeeded. Both Actions Secrets are configured.
A production scan on 2026-11-28 checked 53 candidates from 219 live matches, read shot statistics
for 38, and delivered one matching notification with zero errors. Deduplication state was committed.
The seven-minute target schedule is configured; its first automatic trigger has not yet been observed.

Only match hashes and sent timestamps are stored in state.json. No credentials, chat IDs or
full notification messages are committed. Never log Telegram exception URLs.

Run locally for rule tests: python -m unittest -v
Run a read-only probe: DRY_RUN=true python monitor.py
