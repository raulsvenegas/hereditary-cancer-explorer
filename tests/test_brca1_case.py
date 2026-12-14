import unittest
from unittest.mock import patch

from app import app


class GuidedBrca1CaseTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_both_public_references_keep_the_allele(self):
        for reference, protein_change, protein in (
            ("mane", "p.Cys61Gly", "NP_009225.1"),
            ("alternative", "p.Cys14Gly", "NP_001395395.1"),
        ):
            with self.subTest(reference=reference):
                response = self.client.get(
                    "/cases/brca1", query_string={"reference": reference}
                )
                self.assertEqual(response.status_code, 200)
                page = response.get_data(as_text=True)
                self.assertIn("VCV000017661.167", page)
                self.assertIn("NC_000017.11:g.43106487A&gt;C", page)
                self.assertIn("Reference residue matches", page)
                self.assertIn(protein_change, page)
                self.assertIn(f"<code>{protein}</code>", page)
                self.assertIn("position=61", page)
                self.assertIn("https://www.rcsb.org/structure/1JM7", page)

    def test_crossed_reference_reports_alanine_and_preserves_the_control_link(self):
        response = self.client.get(
            "/cases/brca1?version=1&reference=alternative&position=61"
        )
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn("Reference residue mismatch", page)
        self.assertIn("<strong>alanine (A)</strong>", page)
        self.assertIn("Check position 14 on this reference", page)
        self.assertIn(
            'id="brca-case-link" href="/cases/brca1?version=1&amp;reference=alternative&amp;position=61"',
            page,
        )
        self.assertNotIn("Open canonical residue 61 in 3D", page)

    def test_mane_protein_has_valine_at_the_alternative_position(self):
        page = self.client.get(
            "/cases/brca1?reference=mane&position=14"
        ).get_data(as_text=True)
        self.assertIn("<strong>valine (V)</strong>", page)

    def test_unknown_case_inputs_return_not_found(self):
        for query in (
            "version=2", "reference=unsupported", "position=999", "position=abc"
        ):
            with self.subTest(query=query):
                self.assertEqual(
                    self.client.get(f"/cases/brca1?{query}").status_code, 404
                )

    def test_public_case_works_without_database_configuration(self):
        with patch("db.get_connection", side_effect=AssertionError("Database accessed")):
            response = self.client.get("/cases/brca1")
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
