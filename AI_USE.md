# AI-assisted engineering record

## Activity and prompt

AI was used during requirement decomposition and implementation review. The
user's instruction was “implement a complete solution,” with the attached PDF
providing the requirements. The following is a concise record of the working
prompt derived from those inputs, not a verbatim separate prompt sent by the
user:

> Implement the bounded course-offering enrollment, drop, and FIFO waitlist
> promotion slice from the assessment. Inspect the supplied workspace first;
> if there is no starter, use a small in-memory service or CLI. State the
> prerequisite and skipped-ineligible waitlist policy. Include focused tests,
> a proportionate design spec, run instructions, and a candid AI-use record.

## Relevant AI contribution and review

The assistant identified that the workspace had no runnable starter and
proposed a Python in-memory service, a lock around state mutations, focused
`unittest` coverage, and an explicit policy to retain ineligible waitlisted
learners while scanning forward for the earliest eligible learner. That policy
was accepted and documented in `DESIGN.md`. The implementation was reviewed
against the assessment's six behavioral acceptance criteria. The CLI was
edited to translate its JSON array into the service's set representation.

The assistant also surfaced the need to test the policy when prerequisite facts
change while a learner waits. The service was extended with
`update_completed_courses`, and the test exercises an ineligible queue entry
being skipped without removal. No suggestion to add a database, frontend, or
deployment was followed because those are outside the assessment scope.

## Verification evidence

The focused suite is run with:

```sh
python3 -m unittest discover -s tests -v
```

It verifies the key state invariants through public snapshots and result
statuses, including 50 concurrent enrollment calls against capacity 7. The
result must contain exactly 7 enrolled learners and 43 waitlisted learners,
with every learner represented once. This records the concrete verification
approach; the final run result is reported with the submission.

## Scorecard availability

The assessment references `Course-Registration-Rubric-Score.md`, but that file
was not present in the supplied workspace. I did not fabricate its rubric or
ratings. The tests and design notes above provide evidence against the
acceptance criteria in the supplied assessment; add the referenced scorecard
when its official contents are available.
