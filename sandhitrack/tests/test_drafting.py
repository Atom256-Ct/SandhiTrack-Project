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
