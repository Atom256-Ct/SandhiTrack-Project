import unittest
from types import SimpleNamespace

from grounding import DraftIndex
from worker import draft_inputs, retrieval_bias


def token_counter(prompt, return_tensors):
    return SimpleNamespace(prompt=prompt, input_ids=SimpleNamespace(shape=(1,len(prompt.split()))))


class RetrievalAssistedDraft(unittest.TestCase):
    def test_sources_only_in_finding_prompt(self):
        note = "1. Pain when bending was recorded."
        examples, passages = DraftIndex().context(note)
        self.assertEqual(passages[0]["id"], "CS-CI-28-37")
        for key in ("finding","plan","rationale"):
            prompt = draft_inputs(token_counter,2048,note,key,examples,passages).prompt
            self.assertEqual(passages[0]["span"] in prompt, key=="finding")
            self.assertIn("Note sentences:\n"+note,prompt)

    def test_no_match_and_context_budget(self):
        self.assertEqual(DraftIndex().context("xyzzy"), ({}, []))
        note = "1. The patient brought a log."
        plain = draft_inputs(token_counter,2048,note,"plan",{},[])
        limit = plain.input_ids.shape[1]+1
        fitted = draft_inputs(token_counter,limit,note,"plan",{"plan":"Arrange another appointment."},[])
        self.assertEqual(fitted.prompt,plain.prompt)
        with self.assertRaises(ValueError):
            draft_inputs(token_counter,limit-1,note,"plan",{},[])

    def test_advice_question_cannot_supply_classical_context(self):
        self.assertEqual(DraftIndex().context("What dose should I take for a swollen knee?")[1], [])

    def test_span_evidence_and_abstention(self):
        self.assertEqual(retrieval_bias("plan",[{},{}]), [0,0,0])
        self.assertEqual(retrieval_bias("plan",[{"finding":3},{"rationale":2}]), [2,-3,-2])
        self.assertEqual(retrieval_bias("plan",[{"plan":3,"finding":3}]), [0,0])
