"""Regressions from the owner's rc.4 validation."""
import unittest
from unittest.mock import Mock, patch

from jarvis.commands.parser import parse
from jarvis.core.dialogue import Dialogue
from jarvis.windows.desktop import execute
from jarvis.core.preferences import VoiceSettings
from jarvis.voice.recognition import Transcript
from jarvis.voice.service import VoiceService


class SemanticReliability(unittest.TestCase):
    def test_compound_written_and_decoded_are_never_executed(self):
        desktop = Mock()
        orders = ("Abre la calculadora y cierre Spotify", "Ábreme Chrome y ciérrame Firefox",
                  "Cierra Spotify y abre", "Abre Spotify o cierra Discord", "Por favor, abre calculadora y cierre Spotify")
        for order in orders:
            self.assertEqual(parse(order), ("compound",), order)
            self.assertIn("cada una por separado", execute(desktop, order))
        self.assertEqual(desktop.mock_calls, [])
        self.assertEqual(parse("abre Ratchet y Clank"), ("open", "ratchet y clank"))
        self.assertEqual(parse("silencia o activa el sonido"), ("system", "mute"))

    def test_shared_variants_and_negation_keep_the_operator(self):
        for word in ("cierra", "cierre", "cerrar", "cerrá", "ciérrame", "quítame"):
            self.assertEqual(parse(f"{word} Spotify"), ("close", "spotify"))
        for word in ("abre", "ábreme", "abrir"):
            self.assertEqual(parse(f"{word} Spotify"), ("open", "spotify"))
        self.assertEqual(parse("No cierre se Spotify"), ("prohibit", "cerraré", "spotify"))
        self.assertEqual(parse("Déjalo"), ("cancel_order",))

    def test_strong_target_cannot_override_weak_or_contradictory_verb(self):
        service = VoiceService(Mock(), Mock(), Mock())
        for score, alternative in ((0.55, "abre spotify"), (0.90, "cierra spotify"),
                                   (0.90, "no abras spotify")):
            transcript = Transcript("abre spotify", 0.91, words=(("abre", 0, 0.4, score),
                                                                ("spotify", 0.4, 1.2, 1.0)))
            with patch("jarvis.voice.service.alternative_transcripts", return_value=(alternative,)), patch.object(service, "command_model"):
                turn = service.interpret(transcript, Dialogue(), VoiceSettings(), 0, "owner", b"pcm")
            self.assertIn("abrir o cerrar", turn.speech)
            service.submit.assert_not_called()


class VoiceLabTest(unittest.TestCase):
    def test_accuracy_and_opposite_action_are_reported_independently(self):
        from jarvis.voice.lab import measure, summary

        result = measure("Abre Spotify", b"same PCM", lambda clip: "Cierra Spotify")
        self.assertEqual((result.errors, result.words, result.intent_hit, result.target_hit, result.opposite),
                         (1, 2, False, True, True))
        self.assertIn("verbos opuestos 1", summary([result]))


class ContextualNameTest(unittest.TestCase):
    def test_observed_mixed_language_names_are_never_automatically_selected(self):
        from jarvis.applications.catalog import resolve
        from jarvis.voice.context import ContextTitle

        names = ("VALORANT", "Honkai Star Rail", "Genshin Impact", "Rocket League", "Fortnite", "Epic Games", "Discord")
        for text, desired in (("valorando", "VALORANT"), ("john caí estar redil", "Honkai Star Rail"),
                              ("sin impacto", "Genshin Impact"), ("jengibre impacto", "Genshin Impact"),
                              ("rocket lic", "Rocket League"), ("fortuna", "Fortnite"), ("epic ellos", "Epic Games")):
            found, confirm = resolve(ContextTitle(text), names, lambda name: (name,))
            self.assertIn(desired, found, text)
            self.assertTrue(confirm, text)

    def test_weak_exact_name_requires_confirmation_and_secondary_cannot_pick_unrelated_app(self):
        from jarvis.applications.catalog import resolve
        from jarvis.voice.context import ContextTitle

        lookup = lambda name: (name,)
        self.assertEqual(resolve(ContextTitle("Spotify", target_uncertain=True), ("Spotify",), lookup),
                         (("Spotify",), True))
        self.assertEqual(resolve(ContextTitle("taza", secondary="Spotify"), ("Spotify",), lookup), ((), False))


class PlaybackSecurityTest(unittest.TestCase):
    def test_clear_playback_cannot_authorize_desktop_action_with_biometrics_off(self):
        from jarvis.voice.call_audio import needs_clean_turn
        from jarvis.security.permissions import BUTTON, SecurityPolicy

        words = Transcript("abre Spotify", 0.99, words=(("abre", 0, 1, .99), ("spotify", 1, 2, .99)))
        self.assertTrue(needs_clean_turn(words, True, False, True))
        self.assertTrue(needs_clean_turn(words, True, False, False, choosing=True))
        self.assertFalse(needs_clean_turn(words, True, True, True))
        self.assertFalse(needs_clean_turn(words, False, False, True))
        self.assertEqual(SecurityPolicy("Libertad", False).method("power"), BUTTON)


class MonitorFrameTest(unittest.TestCase):
    def test_relative_to_primary_and_region_of_current_display(self):
        from jarvis.core.monitors import Display, reference_screen, select_display

        positions = {2: (0, 0, 1920, 1080), 1: (1920, 0, 3840, 1080), 6: (0, -1080, 1920, 0)}
        displays = {n: Display(n, bounds, bounds, n == 2) for n, bounds in positions.items()}
        for text in ("Mueve Discord al monitor de arriba", "Mueve Discord al monitor físicamente situado encima"):
            intent = parse(text)
            self.assertEqual(intent, ("place", "discord", "monitor", ("relative", "top")))
            selector = intent[-1]
            self.assertEqual(select_display(displays, selector, reference_screen(selector, 1)).number, 6)
        top = parse("Coloca Discord en la mitad superior del monitor actual")
        self.assertEqual(top, ("place", "discord", "top", ("current", "")))
        self.assertEqual(select_display(displays, top[-1], 1).number, 1)
        explicit = parse("Mueve Discord al monitor de arriba del monitor actual")[-1]
        self.assertEqual(explicit, ("relative_current", "top"))
        self.assertIsNone(select_display(displays, explicit, reference_screen(explicit, 1)))


class GameRouteTest(unittest.TestCase):
    def test_product_shortcut_changed_to_generic_is_rejected(self):
        from jarvis.applications.game_providers import classify_shortcuts
        from jarvis.windows.catalog import verify_product_link

        client = r"D:\Games\HoYoPlay\hyp.exe"
        row = {"Name": "Honkai Star Rail", "Path": r"D:\Inicio\Honkai Star Rail.lnk",
               "Target": client, "Arguments": "--gamebiz=hkrpg_global"}
        with patch("jarvis.applications.game_providers.existing_exe", return_value=client):
            game, = classify_shortcuts([row])
        with patch("jarvis.windows.catalog.existing_exe", return_value=client):
            verify_product_link(game, lambda path: (client, row["Arguments"]))
            with self.assertRaisesRegex(OSError, "cambió"):
                verify_product_link(game, lambda path: (client, ""))


class HistoryTest(unittest.TestCase):
    def test_compound_history_describes_both_intents_and_incomplete_action(self):
        from jarvis.commands.parser import intent_labels

        self.assertEqual(intent_labels("Abre la calculadora y cierre Spotify"), ("abrir", "cerrar"))
        self.assertEqual(intent_labels("Cierra Spotify y abre"), ("cerrar", "acción incompleta"))

    def test_rejected_ambiguous_verb_is_reported_in_local_history(self):
        audit = Mock()
        service = VoiceService(Mock(), Mock(), Mock(), on_history=audit)
        transcript = Transcript("abre Spotify", .88, words=(("abre", 0, .4, .55), ("spotify", .4, .9, .99)))
        service.interpret(transcript, Dialogue(), VoiceSettings(), 1, "owner")
        audit.assert_any_call("VOZ · abre Spotify", "you")
        self.assertIn("Rechazo", audit.call_args.args[0])
        service.submit.assert_not_called()
