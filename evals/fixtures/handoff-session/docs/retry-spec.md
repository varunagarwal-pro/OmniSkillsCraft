# Retry spec
At most 5 attempts, waiting 1, 2, 4, 8 seconds. All attempts of one payment carry the same idempotency key. After the fifth: status `failed`, and a message to support.
