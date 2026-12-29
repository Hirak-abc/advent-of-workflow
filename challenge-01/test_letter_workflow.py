"""Rule checks for the activities. No Dapr needed: python -m unittest"""

import unittest

from letter_workflow import assign_gift, check_nice_list, extract_wishes


def process(letter):
    return assign_gift(None, check_nice_list(None, extract_wishes(None, letter)))


class LetterRules(unittest.TestCase):
    def test_challenge_input(self):
        letter = {
            "letterId": "L-0042",
            "child": "Ada",
            "text": "Dear Santa, I would like a Bicycle, a Chemistry Set and a puppy. Love, Ada",
        }
        self.assertEqual(
            process(letter),
            {
                "child": "Ada",
                "wishes": ["BIK", "CHM", "PUP"],
                "niceScore": 92,
                "giftCode": "GIFT-BIK-0042",
            },
        )

    def test_wishes_use_catalogue_order(self):
        letter = {"letterId": "L-1", "child": "Ada", "text": "PUPPY, kite, bicycle"}
        self.assertEqual(extract_wishes(None, letter)["wishes"], ["BIK", "KIT", "PUP"])

    def test_low_score_gets_coal(self):
        letter = {"letterId": "L-0007", "child": "Bo", "text": "a kite"}
        self.assertEqual(process(letter)["giftCode"], "COAL-0007")

    def test_threshold_is_inclusive(self):
        checked = {"letterId": "L-1", "child": "X", "wishes": ["KIT"], "niceScore": 70}
        self.assertEqual(assign_gift(None, checked)["giftCode"], "GIFT-KIT-1")
        checked["niceScore"] = 69
        self.assertEqual(assign_gift(None, checked)["giftCode"], "COAL-1")


if __name__ == "__main__":
    unittest.main()
