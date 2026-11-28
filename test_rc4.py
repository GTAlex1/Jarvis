"""Regressions reported during the physical validation of rc.3."""
import unittest
from unittest.mock import Mock

from command_language import normalize_order
from commands import parse
from dialogue import Dialogue
from jarvis import execute
from permissions import SecurityPolicy
from wake_word import BYTES_PER_SECOND, VoiceActivity


class SafetyRegression(unittest.TestCase):
    def test_written_and_voice_prohibition_never_call_the_desktop(self):
        for phrase, answer in (
            ("No cierres Spotify", "no cerraré"),
            ("Jarvis, no abras Discord", "no abriré"),
            ("No reinicies el ordenador", "no reiniciaré"),
            ("No cierres Spotify y apaga el ordenador", "no cerraré"),
            ("Nunca ejecutes ninguna cosa", "no ejecutaré"),
        ):
            with self.subTest(phrase=phrase):
                desktop = Mock()
                for command in (phrase, normalize_order(phrase)):
                    self.assertIn(answer, execute(desktop, command, policy=SecurityPolicy("Libertad")))
                self.assertEqual(desktop.mock_calls, [])

    def test_negative_clause_cannot_confirm_a_pending_power_action(self):
        dialogue = Dialogue()
        dialogue.verbal = object()
        turn = dialogue.turn("no reinicies el ordenador", 1)
        self.assertEqual(parse(turn.command)[0], "prohibit")
        self.assertEqual(parse("no hagas eso"), ("cancel_order",))

    def test_wake_candidate_in_middle_of_voice_run_is_rejected(self):
        audio = VoiceActivity()
        audio.frames.extend((int(i * .03 * BYTES_PER_SECOND), True) for i in range(40))
        self.assertIsNone(audio.opening(BYTES_PER_SECOND // 2, BYTES_PER_SECOND, False))
        self.assertEqual(audio.opening(BYTES_PER_SECOND // 10, BYTES_PER_SECOND // 2, False), 0)
