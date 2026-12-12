import unittest

from app.utils.content_hash import CONTENT_KINDS, canonical_values, content_hash


class ContentHashTest(unittest.TestCase):
    SAMPLE = {
        "name": "Website redesign",
        "scope": "Build landing page",
        "acceptance": "Matches mockups",
        "links": "https://example.com/brief",
    }

    def test_stable_abi_hash_matches_cross_end_fixture(self):
        digest = content_hash("milestone_terms", self.SAMPLE)
        self.assertEqual(
            digest,
            "0x9c24b8b626af9e497c83c23728bcba0ebc4d063c4e93a06fcaa52a46b7b5a229",
        )
        self.assertEqual(
            canonical_values("milestone_terms", self.SAMPLE),
            [
                "milestone_terms",
                "Website redesign",
                "Build landing page",
                "Matches mockups",
                "https://example.com/brief",
            ],
        )

    def test_normalizes_whitespace_and_rejects_unknown_kinds(self):
        padded = {key: f"  {value}  " for key, value in self.SAMPLE.items()}
        self.assertEqual(
            content_hash("milestone_terms", padded),
            content_hash("milestone_terms", self.SAMPLE),
        )
        with self.assertRaises(ValueError):
            content_hash("unknown", self.SAMPLE)

    def test_every_kind_has_field_order(self):
        self.assertEqual(
            set(CONTENT_KINDS),
            {
                "milestone_terms",
                "delivery",
                "change_order",
                "evidence",
                "rework",
                "approval",
                "ruling",
            },
        )
        delivery = content_hash(
            "delivery",
            {"summary": "v1 zip", "links": "https://cdn.example/file.zip", "notes": ""},
        )
        self.assertTrue(delivery.startswith("0x"))
        self.assertEqual(len(delivery), 66)
