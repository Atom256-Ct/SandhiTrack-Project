import unittest
from types import SimpleNamespace

from worker import ANSWER_PREFIX, ROLES, draft_inputs


def token_counter(prompt, return_tensors):
    return SimpleNamespace(prompt=prompt, input_ids=SimpleNamespace(shape=(1, len(prompt.split()))))


class NoteOnlyDraft(unittest.TestCase):
    def test_prompt_contains_only_the_note_and_field_question(self):
        note = "1. Pain when bending was recorded.\n2. Review the diary."
        for key, role in ROLES.items():
            with self.subTest(key=key):
                prompt = draft_inputs(token_counter, 2048, note, key).prompt
                self.assertEqual(
                    prompt,
                    f"<context> Note sentences:\n{note}\n<user> Which single sentence records {role}? "
                    f"Reply with its number. Reply 0 when absent. {ANSWER_PREFIX}",
                )

    def test_budget_reserves_one_token_for_the_answer(self):
        note = "1. The patient brought a log."
        inputs = draft_inputs(token_counter, 2048, note, "plan")
        length = inputs.input_ids.shape[1]
        self.assertEqual(draft_inputs(token_counter, length + 1, note, "plan").prompt, inputs.prompt)
        with self.assertRaises(ValueError):
            draft_inputs(token_counter, length, note, "plan")
