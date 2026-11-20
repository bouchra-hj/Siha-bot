import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bot
import config
from storage import Storage
from tokens import KEYWORDS, KEYWORD_ADVICE, STRINGS


def make_storage() -> Storage:
    return Storage(os.path.join(tempfile.mkdtemp(), "store.json"))


class TestStorage(unittest.TestCase):
    def test_lang_roundtrip(self):
        storage = make_storage()
        self.assertIsNone(storage.get_lang(1))
        storage.set_lang(1, "fr")
        self.assertEqual(storage.get_lang(1), "fr")

    def test_symptom_history(self):
        storage = make_storage()
        storage.add_symptom(7, "sghir")
        storage.add_symptom(7, "tani")
        self.assertEqual(storage.get_symptoms(7), ["sghir", "tani"])


class TestCommands(unittest.TestCase):
    def test_start_fr(self):
        storage = make_storage()
        storage.set_lang(1, "fr")
        replies = bot.handle_command(storage, 1, "/start")
        self.assertEqual(replies[0], STRINGS["fr"]["welcome"])

    def test_lang_switch(self):
        storage = make_storage()
        self.assertEqual(bot.handle_command(storage, 2, "/lang darija")[0], STRINGS["darija"]["lang_set"])
        self.assertEqual(storage.get_lang(2), "darija")

    def test_lang_invalid_shows_prompt(self):
        storage = make_storage()
        self.assertEqual(bot.handle_command(storage, 2, "/lang es")[0], STRINGS["ar"]["lang_prompt"])

    def test_unknown_command(self):
        storage = make_storage()
        replies = bot.process_message(storage, {"chat": {"id": 3}, "text": "/blabla"})
        self.assertEqual(replies, [STRINGS["ar"]["unknown"]])


class TestAnalysis(unittest.TestCase):
    def test_fever_french(self):
        storage = make_storage()
        storage.set_lang(5, "fr")
        reply = bot.process_message(storage, {"chat": {"id": 5}, "text": "j'ai une fièvre depuis hier"})
        self.assertIn("Fièvre", reply[0])

    def test_fever_arabic(self):
        storage = make_storage()
        reply = bot.process_message(storage, {"chat": {"id": 6}, "text": "عندي سخانة"})
        self.assertIn("حمى", reply[0])

    def test_unknown_symptom(self):
        storage = make_storage()
        reply = bot.process_message(storage, {"chat": {"id": 7}, "text": "zzzz"})
        self.assertIn(STRINGS["ar"]["kb_none"], reply[0])

    def test_symptom_saved(self):
        storage = make_storage()
        bot.process_message(storage, {"chat": {"id": 8}, "text": "كحة"})
        self.assertEqual(storage.get_symptoms(8), ["كحة"])

    def test_keywords_complete(self):
        for lang, table in KEYWORDS.items():
            for keyword in table:
                self.assertIn(keyword, KEYWORD_ADVICE)
                for lang2 in config.SUPPORTED_LANGUAGES:
                    self.assertIn(lang2, KEYWORD_ADVICE[keyword])


if __name__ == "__main__":
    unittest.main()
