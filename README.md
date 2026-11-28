# Flashscore match monitor — prepared, not deployed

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

## Before enabling production
1. Approve public publication of program and generic project description.
2. Create a public repository and upload these files. Never upload credentials or a chat ID.
3. Run Actions manually with dry_run=true and verify successful extraction from the GitHub runner.
4. Add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID as repository Actions Secrets.
5. Send and verify one test Telegram message, then enable scheduled delivery.

The browser in this chat successfully displayed live match shots, on-target shots, score and clock.
The prepared Python program has unit tests but has NOT been run against Flashscore from GitHub.
Until runner extraction and Telegram delivery pass, deployment is incomplete.

Only match hashes and sent timestamps are stored in state.json. No credentials, chat IDs or
full notification messages are committed. Never log Telegram exception URLs.

Run locally for rule tests: python -m unittest -v
Run a read-only probe: DRY_RUN=true python monitor.py
