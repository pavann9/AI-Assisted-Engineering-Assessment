"""JSON-lines-friendly CLI: feed one JSON object per operation on stdin."""

import argparse
import json
import sys

from .service import CourseOffering


def _course_set(value: object) -> set[str]:
    if not isinstance(value, list) or any(not isinstance(course, str) for course in value):
        raise ValueError("completed_courses must be a JSON array of course ID strings")
    return set(value)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run enrollment operations for one course offering")
    parser.add_argument("--capacity", type=int, required=True)
    parser.add_argument("--prerequisite", help="required course ID; omit when there is no prerequisite")
    args = parser.parse_args()
    try:
        offering = CourseOffering(args.capacity, args.prerequisite)
    except ValueError as error:
        parser.error(str(error))
    for line_number, line in enumerate(sys.stdin, 1):
        if not line.strip():
            continue
        try:
            request = json.loads(line)
            if not isinstance(request, dict):
                raise ValueError("each input line must be a JSON object")
            action = request.get("action")
            if action == "enroll":
                completed = _course_set(request.get("completed_courses", []))
                result = offering.enroll(request.get("learner_id"), completed)
            elif action == "update_completed_courses":
                completed = _course_set(request.get("completed_courses", []))
                result = offering.update_completed_courses(request.get("learner_id"), completed)
            elif action == "drop":
                result = offering.drop(request.get("learner_id"))
            elif action == "status":
                print(json.dumps({"status": "ok", **offering.snapshot()}))
                continue
            else:
                result = None
            if result is None:
                print(json.dumps({"status": "invalid_request", "message": "action must be enroll, drop, update_completed_courses, or status"}))
            else:
                print(json.dumps(result.as_dict()))
        except (json.JSONDecodeError, ValueError) as error:
            print(json.dumps({"status": "invalid_request", "line": line_number, "message": str(error)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
