# AI-Assisted-Engineering-Assessment

Course registration slice

This repository contains a minimal, in-memory implementation of enrollment,
drop, and waitlist promotion for one course offering. It uses only the Python
standard library and targets Python 3.10 or newer.

## Run the tests

From the repository root:

```sh
python3 -m unittest discover -s tests -v
```

## Run the CLI

The CLI reads one JSON object per input line. State lasts for the lifetime of
the process. For example:

```sh
python3 -m course_registration --capacity 1 --prerequisite INTRO <<'JSON'
{"action":"enroll","learner_id":"ada","completed_courses":["INTRO"]}
{"action":"enroll","learner_id":"lin","completed_courses":["INTRO"]}
{"action":"drop","learner_id":"ada"}
{"action":"status"}
JSON
```

Supported actions are `enroll`, `drop`, `update_completed_courses`, and
`status`. Enroll/drop/update responses are JSON objects with a clear `status`
and message. Enrollment accepts a `completed_courses` JSON array; it may be
omitted when there is no prerequisite. The service API is also available as
`CourseOffering` from `course_registration`.

## Assumptions and limitations

See [DESIGN.md](DESIGN.md) for the boundary, invariants, and eligibility rule,
and [AI_USE.md](AI_USE.md) for the prompt/use record and verification evidence.
This prototype has no persistence, authentication, course catalog, or external
identity source. A process restart clears its state.
