import unittest
from worker import assign_roles, spans, SCHEMA


class StructuredDraft(unittest.TestCase):
    def test_distinct_spans_despite_identical_logits(self):
        rows = spans("Review next week. Pain on stairs. Because baseline is incomplete.")
        draft = assign_roles(rows, [[5,0,0,0]] * 3)
        self.assertEqual(list(draft.values()), [rows[1],rows[0],rows[2]])
        self.assertIn("कठिनाई", SCHEMA)

    def test_missing(self):
        rows = spans("Pain on stairs.")
        self.assertEqual(assign_roles(rows,[[1,1,1,1]]),dict(finding=rows[0],plan=None,rationale=None))


class PrivacyAndRoleRegression(unittest.TestCase):
    def test_title_suffix_does_not_hide_normal_words(self):
        from clinical import scrub
        for note in ("The diary records how symptoms affect daily activities.",
                     "Arms feel stiff. Symptoms appeared yesterday.",
                     "An assessment of symptoms and function."):
            self.assertEqual(scrub(note,"ms"),note)
            self.assertEqual(scrub(note,"Ann"),note)
        self.assertEqual(scrub("Joanne arrived." ,"Ann"),"Joanne arrived.")

    def test_actual_identifiers_remain_private(self):
        from clinical import scrub
        for identity in ("Ms Kiran Doe","Dr. Mira Rao","Mrs Asha","Mr John","Dr रीना वर्मा",
                         "Kiran Doe","9876543210","abc@example.org","नाम: रीना"):
            original=identity+"\nSymptoms affect daily activities."
            clean=scrub(original,"Kiran Doe")
            self.assertEqual(len(clean),len(original))
            self.assertNotIn(identity,clean)
            self.assertTrue(clean.endswith("Symptoms affect daily activities."))
            self.assertFalse(any(c.isalnum() for c in clean.splitlines()[0]))

    def test_labelled_roles_override_repeated_model_guesses(self):
        for note in ("Plan: Record pain. Reason: Compare symptoms. Finding: Shoulder discomfort.",
                     "योजना: दर्ज करें। कारण: तुलना। लक्षण: दर्द।",
                     "योजना: लिखत। कारणम्: पूर्वविवरणम्। लक्षणम्: शूलम्।"):
            rows=spans(note)
            d=assign_roles(rows,[[8,0,0,0]]*3)
            self.assertEqual([d[k] for k in ("plan","rationale","finding")],rows)
    def test_metadata_does_not_become_a_role(self):
        rows=spans("Dosha: Vata. Agni: noted. ███ ███.")
        self.assertFalse(any(assign_roles(rows,[[20,5,1,0]]*3).values()))

    def test_sample_rationale(self):
        from clinical import scrub
        rows=spans(scrub("The visit note lists a complaint. Review the symptom diary at the next visit. The diary records how symptoms affect daily activities."))
        self.assertEqual(assign_roles(rows,[[9,1,0,0]]*3)["rationale"]["text"],
                         "The diary records how symptoms affect daily activities.")

    def test_catalogue_provenance_and_new_matches(self):
        import grounding
        rows=grounding.corpus()
        self.assertEqual(len({r["id"] for r in rows}),len(rows))
        register=(grounding.ROOT/"data/SOURCES.md").read_text(encoding="utf8")
        for row in rows:
            self.assertIn(row["id"],register)
            self.assertTrue(row["url"].startswith("https://"))
            self.assertTrue(row["hi"] and row["span"] and row["concept"])
        for query,key in [("Ear ringing","SS-UT-20-3"),("कमर","AH-NI-2-12"),("स्तम्भकम्पौ","SS-NI-1-27"),("Shoulder pressure","AH-NI-2-14")]:
            self.assertIn(key,[r["id"] for r in grounding.retrieve(query)])
