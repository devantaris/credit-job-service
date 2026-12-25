\# Design Notes



\## Concurrency

Credits are checked and deducted in one query:

`UPDATE tenants SET credits = credits - 1 WHERE id = ? AND credits > 0`.

Postgres locks the row, so simultaneous requests wait their turn and recheck

the condition. If no row is updated, the API returns 402. A check constraint

(`credits >= 0`) is a backup. The deduction and the job commit together.



\## Idempotency race

A unique constraint on (tenant\_id, idempotency\_key) allows only one job.

If two requests both try to insert, one gets an IntegrityError. Its rollback

also undoes its deduction, and it returns the original job (409 if the payload

differs). If the loser finds no credits left, it looks up the key again before

returning 402.



\## Crash recovery

If the worker dies mid-job, the job stays PROCESSING and the credit stays

charged. This is not handled yet. In production I would run a periodic task

that finds jobs with an old `started\_at`, marks them FAILED only if still

PROCESSING, and refunds in the same transaction.



A related gap: if Redis is down right after the commit, the job stays PENDING.

The same periodic task could queue old PENDING jobs again.

