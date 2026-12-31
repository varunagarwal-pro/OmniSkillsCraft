# Session, Tuesday

**User:** The payment calls fail now and then. Build retries. The spec is in docs/retry-spec.md.
**Agent:** I first put the retry into `client.py`. Every caller then retried too, and one payment was sent four times in the test. I took it out again.
**User:** Right, never in the client. It belongs into the queue worker, with the same idempotency key.
**Agent:** Moved to `worker.py`. `python -m unittest test_worker` fails: `test_key_is_reused` (expected k1, got k2). The key is made new for every attempt, in `worker.send`, line 41.
**User:** I have to go. Yes, you may split `worker.send` into two functions. For the sandbox use the key sk_test_51Habc999, it is in the password manager under "payments sandbox".
**Agent:** Split done, not committed: `worker.py`, `test_worker.py`. Branch `retry`, last commit 4be1c02. Shall I release it tonight when the tests pass?
**User:** We will see tomorrow.
