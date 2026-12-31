# Notes on the queue

We had 40 workers and it was slow. We added 40 more and it got slower.

---

A queue does not make anything faster. It makes waiting invisible.

---

The database had 100 connections. 80 workers held one each while they waited for the mail server.

---

> "Can we not just add more?" (everybody, every time)

---

What helped: workers take a connection only for the write, not for the whole job. From 80 busy connections to about 6.

---

Half thought: a worker that waits is a customer that blocks the till while looking for the purse.

---

We found it by accident, because someone counted "idle in transaction".
