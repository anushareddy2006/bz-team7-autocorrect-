import unittest

from data.catalog_generator import build_product_vocabulary


class ProductVocabularyTests(unittest.TestCase):
    def test_suggestions_vocabulary_only_contains_catalog_terms(self):
        catalog = [
            {
                "name": "Prestige Electric Kettle",
                "brand": "Prestige",
                "category": "Appliances",
                "tags": ["prestige", "kettle", "kitchen"],
            }
        ]
        vocabulary = [
            ("prestige", 7100, "brand"),
            ("electric", 7500, "tech"),
            ("kettle", 7300, "product"),
            ("appliances", 4000, "product"),
            ("kitchen", 8100, "english"),
            ("prostage", 100, "product"),
            ("the", 500, "english"),
        ]

        result = build_product_vocabulary(catalog, vocabulary)

        self.assertEqual(
            [word for word, _, _ in result],
            ["prestige", "electric", "kettle", "appliances", "kitchen"],
        )


if __name__ == "__main__":
    unittest.main()
