import unittest
from concurrent.futures import ThreadPoolExecutor

from course_registration import CourseOffering


class CourseOfferingTests(unittest.TestCase):
    def test_available_capacity_enrolls_eligible_learner(self):
        offering = CourseOffering(2, "INTRO")
        result = offering.enroll("ada", {"INTRO"})
        self.assertEqual(result.status, "enrolled")
        self.assertEqual(offering.snapshot()["enrolled"], ["ada"])

    def test_full_capacity_adds_eligible_learner_once(self):
        offering = CourseOffering(1)
        offering.enroll("ada")
        self.assertEqual(offering.enroll("lin").status, "waitlisted")
        self.assertEqual(offering.enroll("lin").status, "already_waitlisted")
        self.assertEqual(offering.snapshot()["waitlist"], ["lin"])

    def test_duplicate_enrollment_and_invalid_request_do_not_mutate_state(self):
        offering = CourseOffering(2)
        offering.enroll("ada")
        before = offering.snapshot()
        self.assertEqual(offering.enroll("ada").status, "already_enrolled")
        self.assertEqual(offering.enroll(" ").status, "invalid_request")
        self.assertEqual(offering.snapshot(), before)

    def test_drop_promotes_fifo_eligible_learner(self):
        offering = CourseOffering(1)
        offering.enroll("first")
        offering.enroll("second")
        offering.enroll("third")
        result = offering.drop("first")
        self.assertEqual(result.promoted_learner_id, "second")
        self.assertEqual(offering.snapshot()["enrolled"], ["second"])
        self.assertEqual(offering.snapshot()["waitlist"], ["third"])

    def test_prerequisite_failure_is_not_enrolled_or_waitlisted(self):
        offering = CourseOffering(1, "INTRO")
        self.assertEqual(offering.enroll("ada").status, "ineligible")
        self.assertEqual(offering.snapshot()["enrolled"], [])
        self.assertEqual(offering.snapshot()["waitlist"], [])

    def test_ineligible_front_remains_waiting_and_eligible_learner_is_promoted(self):
        offering = CourseOffering(1, "INTRO")
        offering.enroll("incumbent", {"INTRO"})
        offering.enroll("first", {"INTRO"})
        # Eligibility can change after waitlisting; reevaluation occurs at promotion.
        offering.update_completed_courses("first", set())
        offering.enroll("second", {"INTRO"})
        result = offering.drop("incumbent")
        self.assertEqual(result.promoted_learner_id, "second")
        self.assertEqual(offering.snapshot()["waitlist"], ["first"])

    def test_invalid_and_repeated_drops_preserve_state(self):
        offering = CourseOffering(1)
        offering.enroll("ada")
        before = offering.snapshot()
        self.assertEqual(offering.drop("missing").status, "not_enrolled")
        self.assertEqual(offering.drop("").status, "invalid_request")
        self.assertEqual(offering.snapshot(), before)
        self.assertEqual(offering.drop("ada").status, "dropped")
        after = offering.snapshot()
        self.assertEqual(offering.drop("ada").status, "not_enrolled")
        self.assertEqual(offering.snapshot(), after)

    def test_capacity_is_preserved_under_concurrent_enrollments(self):
        offering = CourseOffering(7)
        with ThreadPoolExecutor(max_workers=16) as pool:
            results = list(pool.map(lambda n: offering.enroll(f"learner-{n}"), range(50)))
        state = offering.snapshot()
        self.assertEqual(len(state["enrolled"]), 7)
        self.assertEqual(len(state["waitlist"]), 43)
        self.assertEqual(sum(r.status == "enrolled" for r in results), 7)
        self.assertEqual(len(set(state["enrolled"] + state["waitlist"])), 50)

    def test_capacity_validation(self):
        for value in (0, -1, True, 1.5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                CourseOffering(value)


if __name__ == "__main__":
    unittest.main()
