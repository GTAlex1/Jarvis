"""Regressions reported during the physical validation of rc.3."""
import unittest
from unittest.mock import Mock

from jarvis.commands.language import normalize_order
from jarvis.commands.parser import parse
from jarvis.core.dialogue import Dialogue
from jarvis.windows.desktop import execute
from jarvis.security.permissions import SecurityPolicy
from jarvis.voice.wake_word import BYTES_PER_SECOND, VoiceActivity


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


class GameRegression(unittest.TestCase):
    def test_product_route_uses_only_bound_steam_independent_metadata(self):
        from dataclasses import replace
        from pathlib import Path
        from unittest.mock import patch
        from jarvis.applications.game_providers import riot_entry, riot_games

        client = r"D:\Apps\Riot Client\RiotClientServices.exe"
        path = r"F:\Games\VALORANT\live"
        with (patch("jarvis.applications.game_providers.json_metadata", return_value={"associated_client": {path: client}}),
              patch("jarvis.applications.game_providers.existing_exe", side_effect=lambda value: value),
              patch("jarvis.applications.game_providers.Path.is_dir", return_value=True)):
            app, = riot_games(Path("."), ())
            self.assertEqual(riot_entry(app, Path(".")), (client, "--launch-product=valorant --launch-patchline=live"))
            self.assertIsNone(riot_entry(replace(app, name="League of Legends"), Path(".")))
            self.assertIsNone(riot_entry(replace(app, source="hoyoplay"), Path(".")))

    def test_generic_hoyoplay_shortcut_only_offers_manual_route(self):
        from unittest.mock import patch
        from jarvis.applications.game_providers import classify_shortcuts

        link = {"Name": "Honkai Star Rail", "Path": r"D:\Menu\Honkai Star Rail.lnk",
                "Target": r"F:\Games\HoYoPlay\hyp.exe"}
        with patch("jarvis.applications.game_providers.existing_exe", side_effect=lambda value: value):
            distinct, = classify_shortcuts([dict(link, Arguments="--gamebiz=hkrpg_global")])
            generic, = classify_shortcuts([link])
        self.assertEqual(distinct.route.kind, "shortcut")
        self.assertEqual(generic.route.kind, "provider_client")

    def test_existing_client_is_observed_without_sending_another_request(self):
        from jarvis.applications.catalog import Application, Identity
        from jarvis.applications.launch import LaunchMonitor, Running

        game = Application("A game", "hoyoplay", Identity("provider_client", "file|X"), game=True,
                           note="Selecciona el juego y pulsa Jugar.")
        client = Running(1, r"F:\Games\HoYoPlay\hyp.exe", window=4)
        launch = Mock()
        monitor = LaunchMonitor(lambda: (client,), launch, Mock())
        try:
            self.assertIn("cliente ya está abierto", monitor.submit(game))
            self.assertIn("Ya estoy comprobando", monitor.submit(game))
            launch.assert_not_called()
        finally:
            monitor.close()


class PrivilegesRegression(unittest.TestCase):
    def test_access_denied_reports_elevation_without_retrying(self):
        from unittest.mock import patch
        from jarvis.windows.desktop import Desktop

        desktop = Desktop.__new__(Desktop)
        desktop.api = Mock()
        desktop.api.PostMessageW.return_value = 0
        desktop.select_window = lambda *_: (21, "HoYoPlay", "hyp")
        desktop.window_label = lambda *args: "HoYoPlay"
        desktop.instances = Mock()
        desktop.instances.elevated.return_value = True
        with patch("jarvis.windows.desktop.c.get_last_error", create=True, return_value=5):
            result = desktop.window_action("close", "hoyoplay")
        self.assertEqual(result.reason, "acceso_denegado")
        self.assertIn("permisos elevados", str(result))
        desktop.api.PostMessageW.assert_called_once()


class SpokenTargetRegression(unittest.TestCase):
    def test_colloquial_forms_preserve_the_same_intent(self):
        for phrase in ("Quítame Spotify", "Quítame el Spotify", "Quitames Spotify", "Quitame Spotify"):
            self.assertEqual(parse(normalize_order(phrase)), ("close", "spotify"))

    def test_isolated_audio_uses_target_timestamp_and_never_the_verb(self):
        from jarvis.voice.context import target_audio
        from jarvis.voice.recognition import Transcript

        pcm = b"\x00\x00" * 8000 + b"\xff\xff" * 16000
        utterance = Transcript("abre rocket lic", .80, words=(("abre", .05, .50, .95),
                               ("rocket", .50, .78, .70), ("lic", .79, 1.15, .75)))
        self.assertTrue(target_audio(utterance, "rocket lic", pcm))
        self.assertNotIn(b"\x00", target_audio(utterance, "rocket lic", pcm))
        self.assertEqual(target_audio(utterance, "otra aplicación", pcm), b"")

    def test_acoustic_hint_only_selects_a_candidate_for_confirmation(self):
        from jarvis.applications.catalog import Application, Identity, labels, resolve
        from jarvis.voice.context import ContextTitle

        game = Application("Epic Games", "shortcut", Identity("shortcut", "app"))
        result, approximate = resolve(ContextTitle("epic gueims", ("Epic Games",)), [game], labels)
        self.assertEqual(result, (game,))
        self.assertTrue(approximate)
        self.assertFalse(resolve(ContextTitle("discord", ("Epic Games",)), [game], labels)[0])


class ConversationAudioRegression(unittest.TestCase):
    def test_output_before_intervention_does_not_penalize_a_clear_order(self):
        from jarvis.voice.call_audio import PlaybackActivity

        monitor = PlaybackActivity()
        monitor.recent.extend(((3.7, 0.18), (3.9, .15), (4.2, 0.0), (4.4, .05), (4.6, 0)))
        self.assertTrue(monitor.overlapped(4.8))
        self.assertFalse(monitor.overlapped(4.8, 4.3, 4.7))
        monitor.recent.append((4.7, .2))
        self.assertTrue(monitor.overlapped(4.8, 4.3, 4.7))


class WindowVisibilityRegression(unittest.TestCase):
    def test_filter_uses_window_properties_and_keeps_minimised_documents(self):
        from jarvis.windows.visibility import APP_WINDOW, NO_ACTIVATE, TOOL_WINDOW, manageable

        self.assertTrue(manageable(0, False, False, True, False))
        self.assertTrue(manageable(APP_WINDOW, True, False, False, True))
        for style, owned, cloaked, area in ((0, True, False, True), (0, False, True, True),
                                           (TOOL_WINDOW, False, False, True),
                                           (NO_ACTIVATE, False, False, True), (0, False, False, False)):
            self.assertFalse(manageable(style, owned, cloaked, False, area))


class MonitorRegression(unittest.TestCase):
    def test_monitor_direction_and_window_region_are_distinct(self):
        cases = {
            "mueve Discord al monitor de arriba": ("place", "discord", "monitor", ("relative", "top")),
            "mueve Discord a la parte de arriba del monitor": ("place", "discord", "top", None),
            "mueve Discord al monitor de la derecha": ("place", "discord", "monitor", ("relative", "right")),
            "pon Discord en la mitad derecha del monitor": ("place", "discord", "right", None),
            "mueve Discord al monitor dibujo": ("place", "discord", "monitor", ("alias", "dibujo")),
            "mueve Discord al monitor principal": ("place", "discord", "monitor", 0),
            "mueve Discord al monitor 6": ("place", "discord", "monitor", 6),
            "Discord pantalla completa": ("place", "discord", "full", None),
        }
        for utterance, expected in cases.items():
            self.assertEqual(parse(normalize_order(utterance)), expected, utterance)

    def test_topology_with_nonconsecutive_numbers_and_identical_models(self):
        from jarvis.core.monitors import Display, map_rectangles, select_display

        specs = {2: (0, 0, 1920, 1080), 1: (1920, 0, 4480, 1440), 6: (200, -1200, 2120, 0)}
        displays = {num: Display(num, bounds, bounds, num == 2, str(num), "X-100", dpi=120)
                    for num, bounds in specs.items()}
        self.assertEqual(select_display(displays, ("relative", "top"), 2).number, 6)
        self.assertEqual(select_display(displays, ("relative", "right"), 2).number, 1)
        self.assertIsNone(select_display(displays, ("relative", "top"), 6))
        self.assertIsNone(select_display(displays, 3, 2))
        self.assertEqual(select_display(displays, ("alias", "dibujo"), aliases={"6": "Dibujo"}).number, 6)
        with self.assertRaisesRegex(ValueError, "Varias"):
            select_display(displays, ("alias", "x-100"))
        self.assertLess(map_rectangles(displays, 640, 320)[6][1], map_rectangles(displays, 640, 320)[2][1])

    def test_edid_reads_name_and_rejects_corrupt_bytes(self):
        from jarvis.windows.monitors import read_edid

        raw = bytearray(128)
        raw[:8] = b"\x00\xff\xff\xff\xff\xff\xff\x00"
        raw[8:10] = ((1 << 10) | (3 << 5) | 13).to_bytes(2, "big")
        raw[54:67] = b"\x00\x00\x00\xfc\x00" + b"Panel42\n"
        raw[-1] = -sum(raw) % 256
        self.assertEqual(read_edid(raw), ("ACM", "Panel42"))
        raw[-1] ^= 1
        self.assertEqual(read_edid(raw), ("", ""))


class CompoundRegression(unittest.TestCase):
    def test_no_partial_execution_for_spoken_or_written_compound(self):
        for utterance in ("abre la calculadora y cierra Spotify", "abre Spotify y no cierres Discord",
                          "Cierra Spotify, luego reinicia el PC", "Open Discord and close Spotify",
                          "Abre Discord; apaga el PC"):
            desktop = Mock()
            self.assertEqual(parse(utterance), ("compound",), utterance)
            self.assertEqual(parse(normalize_order(utterance)), ("compound",), utterance)
            self.assertIn("cada una por separado", execute(desktop, utterance, policy=SecurityPolicy("Libertad")))
            self.assertEqual(desktop.mock_calls, [])

    def test_conjunction_in_name_and_launcher_order_are_not_split(self):
        self.assertEqual(parse("abre Ratchet y Clank"), ("open", "ratchet y clank"))
        self.assertEqual(parse("cierra Juego y su launcher"), ("close", "juego", "associated"))
