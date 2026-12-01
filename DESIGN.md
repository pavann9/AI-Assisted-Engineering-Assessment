# Design specification

## Boundary and data

`CourseOffering` represents exactly one offering. Its constructor takes a
positive integer capacity and an optional prerequisite course ID. Each learner
is identified by a non-empty string. The service keeps an ordered enrolled
list, an ordered waitlist, and each registered learner's completed-course set.
The API returns explicit result statuses rather than raising for routine
request errors. Invalid offering configuration raises `ValueError`.

The API operations are `enroll(learner_id, completed_courses)`,
`drop(learner_id)`, `update_completed_courses(learner_id, completed_courses)`,
and `snapshot()`. The CLI in `course_registration.__main__` exposes the first
three operations plus `status` through JSON lines.

## Rules and invariants

- A learner must satisfy the single configured prerequisite before enrollment
  or waitlist entry. If no prerequisite is configured, every valid learner is
  eligible.
- A learner can appear at most once across enrolled and waitlisted records.
  Repeated enrollment reports `already_enrolled` or `already_waitlisted`.
- Enrolled count never exceeds capacity. A drop succeeds only for an enrolled
  learner; repeated or unknown drops report `not_enrolled` and change nothing.
- A full offering puts an eligible learner at the end of the FIFO waitlist.
- On a successful drop, scan waitlist order and promote the first learner who
  satisfies the prerequisite at that moment. An ineligible waitlisted learner
  remains in place; later eligible learners may pass them for that seat. The
  retained learner is checked again on a future opening and can be promoted if
  they become eligible. The scan does not discard or reorder skipped entries.
- Completed-course facts may be refreshed for registered learners. An enrolled
  learner is not automatically removed if their facts later change; the
  prerequisite rule is applied at entry and when promotion is considered.
- Each state-changing operation uses a reentrant lock, making the capacity
  check plus enrollment/waitlist mutation and the drop plus promotion atomic
  within this process.

## Persistence and tradeoffs

State is in memory and scoped to one process. This avoids adding a database
that the assessment explicitly says not to add, but loses data on restart and
does not coordinate multiple processes. A production implementation would need
durable records and a transaction or row-level lock spanning capacity checking,
drop, and promotion. It would also need an authoritative prerequisite source.

## Verification

`python3 -m unittest discover -s tests -v` covers available capacity, full
capacity, duplicate requests, FIFO promotion, prerequisite failure, retained
ineligible entries, invalid/repeated drops, capacity validation, and concurrent
enrollment calls. The concurrency test checks that only the configured number
of callers obtain seats and that all unique learners are represented exactly
once across enrollment and waitlist.
