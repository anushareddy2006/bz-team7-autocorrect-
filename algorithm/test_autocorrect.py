"""
Unit tests and specification verification for AutoCorrect core algorithm.
Run with:
  python -m unittest algorithm/test_autocorrect.py -v
"""

import unittest
from algorithm.autocorrect import (
    build_entries,
    dp_matrix_trace,
    levenshtein_full_matrix,
    levenshtein_rolling_rows,
    search_naive,
    search_optimized,
    search_phrase_optimized,
)


class TestAutoCorrect(unittest.TestCase):
    def test_sample_example_1_amazom(self):
        """
        PDF Example 1: query='amazom', maxDistance=2
        Note: mathematically, dist('amazom','amaze') = 2 (o->e, delete m),
        dist('amazom','amazon') = 1 (m->n), dist('amazom','amazing') = 3, dist('flipkart') = 8.
        """
        dictionary = build_entries(
            {"amazon": 950, "amazing": 700, "amaze": 300, "flipkart": 800}
        )
        naive = search_naive("amazom", dictionary, max_distance=2)
        opt = search_optimized("amazom", dictionary, max_distance=2)

        self.assertEqual(naive.suggestions, opt.suggestions)
        self.assertEqual(
            [(s.word, s.edit_distance) for s in opt.suggestions],
            [("amazon", 1), ("amaze", 2)],
        )
        self.assertEqual(opt.did_you_mean, "amazon")
        self.assertFalse(opt.exact_match)
        self.assertLess(opt.peak_aux_cells, naive.peak_aux_cells)

    def test_sample_example_2_cat_frequency_tiebreak(self):
        """
        PDF Example 2: query='cat', maxDistance=2
        Mathematically: car=1 (freq 500), cart=1 (insert 'r', freq 200), bat=1 (freq 100), dog=3.
        All three distance-1 matches are ranked strictly by descending frequency.
        """
        dictionary = build_entries({"bat": 100, "car": 500, "cart": 200, "dog": 900})
        naive = search_naive("cat", dictionary, max_distance=2)
        opt = search_optimized("cat", dictionary, max_distance=2)

        self.assertEqual(naive.suggestions, opt.suggestions)
        self.assertEqual(
            [(s.word, s.edit_distance) for s in opt.suggestions],
            [("car", 1), ("cart", 1), ("bat", 1)],
        )

    def test_pdf_exercise_recieve(self):
        """Verify PDF exercise: query='recieve', dict={receive, relieve, receiver, recipe, review}"""
        raw = {
            "receive": 900,
            "relieve": 500,
            "receiver": 400,
            "recipe": 300,
            "review": 200,
        }
        dictionary = build_entries(raw)

        # Verify individual edit distances explicitly (standard Levenshtein: ins/del/sub = 1)
        distances = {
            word: levenshtein_rolling_rows("recieve", word)[0] for word in raw
        }
        self.assertEqual(distances["receive"], 2)   # i->e, e->i (transposition costs 2)
        self.assertEqual(distances["relieve"], 1)   # c->l
        self.assertEqual(distances["receiver"], 3)  # i->e, e->i, +r
        self.assertEqual(distances["recipe"], 2)    # e->p, delete v
        self.assertEqual(distances["review"], 3)    # c->v, v->w, delete e

        res_t2 = search_optimized("recieve", dictionary, max_distance=2)
        naive_t2 = search_naive("recieve", dictionary, max_distance=2)
        self.assertEqual(res_t2.suggestions, naive_t2.suggestions)
        self.assertEqual(
            [(s.word, s.edit_distance) for s in res_t2.suggestions],
            [("relieve", 1), ("receive", 2), ("recipe", 2)],
        )

        res_t1 = search_optimized("recieve", dictionary, max_distance=1)
        self.assertEqual(
            [(s.word, s.edit_distance) for s in res_t1.suggestions],
            [("relieve", 1)],
        )

    def test_distance_equivalence_and_space_savings(self):
        pairs = [
            ("", ""),
            ("", "abc"),
            ("abc", ""),
            ("kitten", "sitting"),
            ("sunday", "saturday"),
            ("flipkart", "flipkrt"),
            ("headphones", "headfones"),
            ("smartphone", "smartphone"),
            ("bluetooth", "blutooth"),
            ("xiaomi", "xaomi"),
            ("sennheiser", "senheiser"),
        ]
        for a, b in pairs:
            d1, c1, aux1 = levenshtein_full_matrix(a, b)
            d2, c2, aux2 = levenshtein_rolling_rows(a, b)
            self.assertEqual(d1, d2, f"Mismatch for ({a}, {b})")
            if len(a) > 0 and len(b) > 0 and a != b:
                self.assertEqual(c1, c2)
                self.assertLess(aux2, aux1)

    def test_length_filtering_eliminates_far_lengths(self):
        dictionary = build_entries(
            {
                "a": 50,
                "phone": 900,
                "phones": 800,
                "phome": 100,
                "electromagnetic": 400,
                "refrigerator": 500,
                "supercalifragilistic": 10,
            }
        )
        naive = search_naive("phne", dictionary, max_distance=1)
        opt = search_optimized("phne", dictionary, max_distance=1)

        self.assertEqual(naive.suggestions, opt.suggestions)
        self.assertEqual(naive.candidates_eliminated, 0)
        self.assertEqual(opt.candidates_evaluated, 2)  # 'phone', 'phome' (len 5)
        self.assertEqual(opt.candidates_eliminated, 5)

    def test_edge_cases(self):
        dictionary = build_entries({"apple": 900, "iphone": 1000, "samsung": 950})

        # Empty query
        empty = search_optimized("   ", dictionary, max_distance=2)
        self.assertEqual(empty.suggestions, [])
        self.assertIsNone(empty.did_you_mean)

        # Case-insensitive exact match -> NO silent rewrite banner
        exact = search_optimized("  IPhone ", dictionary, max_distance=2)
        self.assertTrue(exact.exact_match)
        self.assertIsNone(exact.did_you_mean)
        self.assertEqual(exact.suggestions[0].word, "iphone")
        self.assertEqual(exact.suggestions[0].edit_distance, 0)

        # No valid correction
        none_res = search_optimized("zzzzzzzzzz", dictionary, max_distance=2)
        self.assertEqual(none_res.suggestions, [])
        self.assertIsNone(none_res.did_you_mean)
        self.assertFalse(none_res.exact_match)

        # max_distance = 0
        zero_t = search_optimized("aple", dictionary, max_distance=0)
        self.assertEqual(zero_t.suggestions, [])

        # Negative threshold rejected
        with self.assertRaises(ValueError):
            search_optimized("aple", dictionary, max_distance=-1)

    def test_multi_token_phrase_search(self):
        dictionary = build_entries(
            {"wireless": 800, "headphones": 900, "bluetooth": 850, "earbuds": 700}
        )
        res = search_phrase_optimized("wireles headfones", dictionary, max_distance=2)
        self.assertEqual(res["mode"], "multi_token")
        self.assertEqual(res["did_you_mean_phrase"], "wireless headphones")
        self.assertEqual(res["suggestions"][0]["word"], "wireless headphones")
        self.assertFalse(res["exact_match"])

    def test_dp_matrix_trace(self):
        trace = dp_matrix_trace("amazom", "amazon")
        self.assertEqual(trace["distance"], 1)
        self.assertEqual(trace["full_matrix_cells"], 49)
        self.assertEqual(trace["rolling_row_cells"], 14)
        self.assertTrue(any(op["op"] == "substitute" for op in trace["operations"]))


if __name__ == "__main__":
    unittest.main()
