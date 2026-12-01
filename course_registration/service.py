"""In-memory enrollment service for one course offering."""

from __future__ import annotations

from dataclasses import dataclass
from threading import RLock


@dataclass(frozen=True)
class Result:
    status: str
    learner_id: str | None = None
    promoted_learner_id: str | None = None
    message: str = ""

    def as_dict(self) -> dict[str, str | None]:
        return {
            "status": self.status,
            "learner_id": self.learner_id,
            "promoted_learner_id": self.promoted_learner_id,
            "message": self.message,
        }


class CourseOffering:
    """Enrollment, drop, and FIFO eligible-waitlist promotion for one offering.

    A prerequisite is a single course identifier. Eligibility is determined by
    whether that identifier appears in the learner's completed-course set.
    """

    def __init__(self, capacity: int, prerequisite: str | None = None) -> None:
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1:
            raise ValueError("capacity must be a positive integer")
        if prerequisite is not None and (not isinstance(prerequisite, str) or not prerequisite.strip()):
            raise ValueError("prerequisite must be a non-empty string or None")
        self.capacity = capacity
        self.prerequisite = prerequisite
        self._enrolled: list[str] = []
        self._waitlist: list[str] = []
        self._completed: dict[str, frozenset[str]] = {}
        self._lock = RLock()

    def enroll(self, learner_id: str, completed_courses: set[str] | frozenset[str] = frozenset()) -> Result:
        with self._lock:
            if not self._valid_id(learner_id):
                return Result("invalid_request", message="learner_id must be a non-empty string")
            if not isinstance(completed_courses, (set, frozenset)) or any(not self._valid_id(c) for c in completed_courses):
                return Result("invalid_request", learner_id, message="completed_courses must be a set of non-empty strings")
            if learner_id in self._enrolled:
                return Result("already_enrolled", learner_id, message="learner is already enrolled")
            if learner_id in self._waitlist:
                return Result("already_waitlisted", learner_id, message="learner is already waitlisted")
            self._completed[learner_id] = frozenset(completed_courses)
            if not self._eligible(learner_id):
                return Result("ineligible", learner_id, message=f"required prerequisite not completed: {self.prerequisite}")
            if len(self._enrolled) < self.capacity:
                self._enrolled.append(learner_id)
                self._assert_invariants()
                return Result("enrolled", learner_id, message="seat assigned")
            self._waitlist.append(learner_id)
            self._assert_invariants()
            return Result("waitlisted", learner_id, message="course is full; learner added to waitlist")

    def drop(self, learner_id: str) -> Result:
        with self._lock:
            if not self._valid_id(learner_id):
                return Result("invalid_request", message="learner_id must be a non-empty string")
            if learner_id not in self._enrolled:
                return Result("not_enrolled", learner_id, message="learner is not enrolled")
            self._enrolled.remove(learner_id)
            promoted = None
            # Scan in arrival order. Ineligible entries remain in place; the
            # earliest currently eligible learner receives the open seat.
            for candidate in self._waitlist:
                if self._eligible(candidate):
                    promoted = candidate
                    break
            if promoted is not None:
                self._waitlist.remove(promoted)
                self._enrolled.append(promoted)
            self._assert_invariants()
            message = "enrollment dropped"
            if promoted:
                message += f"; promoted {promoted}"
            return Result("dropped", learner_id, promoted, message)

    def update_completed_courses(self, learner_id: str, completed_courses: set[str] | frozenset[str]) -> Result:
        """Update a learner's prerequisite facts for a future promotion decision."""
        with self._lock:
            if not self._valid_id(learner_id):
                return Result("invalid_request", message="learner_id must be a non-empty string")
            if learner_id not in self._enrolled and learner_id not in self._waitlist:
                return Result("not_registered", learner_id, message="learner is neither enrolled nor waitlisted")
            if not isinstance(completed_courses, (set, frozenset)) or any(not self._valid_id(c) for c in completed_courses):
                return Result("invalid_request", learner_id, message="completed_courses must be a set of non-empty strings")
            self._completed[learner_id] = frozenset(completed_courses)
            return Result("updated", learner_id, message="prerequisite facts updated")

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            return {
                "capacity": self.capacity,
                "available_seats": self.capacity - len(self._enrolled),
                "enrolled": list(self._enrolled),
                "waitlist": list(self._waitlist),
            }

    def _eligible(self, learner_id: str) -> bool:
        return self.prerequisite is None or self.prerequisite in self._completed.get(learner_id, frozenset())

    @staticmethod
    def _valid_id(value: object) -> bool:
        return isinstance(value, str) and bool(value.strip())

    def _assert_invariants(self) -> None:
        assert len(self._enrolled) <= self.capacity
        assert len(set(self._enrolled)) == len(self._enrolled)
        assert len(set(self._waitlist)) == len(self._waitlist)
        assert not (set(self._enrolled) & set(self._waitlist))
