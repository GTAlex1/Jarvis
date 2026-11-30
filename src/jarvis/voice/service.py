"""Run the voice loop independently of the Tk event loop and command worker."""
from collections import deque
from contextlib import ExitStack
from dataclasses import replace
import sys
from concurrent.futures import TimeoutError
from queue import Empty, SimpleQueue
from threading import Event, Lock, Thread
from time import monotonic

from jarvis.core.preferences import VoiceSettings
from jarvis.commands.parser import CANCEL_ORDERS, POWER_PROHIBITIONS, WAKE_WORD, clean, parse
from jarvis.commands.language import normalize_order
from jarvis.security.permissions import CATEGORIES, classify
from jarvis.voice.adaptation import Adaptation
from jarvis.voice.intent import OPPOSITES, alternative_transcripts, contradictory, verb_evidence
from jarvis.voice.context import ContextOrder, TARGET_ACTIONS, foreign_name_hypotheses, hypotheses, target_audio, target_words
import jarvis.voice.english_voice as english_voice
from jarvis.voice.call_audio import PlaybackActivity, needs_clean_turn
from jarvis.windows.audio import playback_meter
from jarvis.core.dialogue import STOP, Dialogue, SelectedCommand, Turn, split_speech
from jarvis.voice.speech_cancel import SpeechCancellation
from jarvis.voice.wake_word import BYTES_PER_SECOND
from jarvis.voice.audio_input import CaptureError, DefaultInputChanged, capture_input, input_devices, reject_recognition
from jarvis.voice.audio import installed_voices, speak
from jarvis.voice.diagnostics import LOG, configure as configure_log
from jarvis.security.biometric_audio import MESSAGES, Reason, extract, verify
from jarvis.security.speakers import ENROLLMENT_FRAMES
from jarvis.security.authorization import ApprovalAnswer, UNVERIFIED
from jarvis.voice.recognition import (Conversation, RecognitionProbe, SpanishRecognizer, WakeDetector,
                               local_speaker_model, spanish_model, corroborate_wake, safe_redecode)

STATE_LABELS = {
    "disabled": "Escucha permanente desactivada",
    "muted": "Micrófono desactivado",
    "starting": "Preparando micrófono",
    "waiting": f"En espera · di «{WAKE_WORD}»",
    "profiles": "Registra un perfil de voz para escuchar",
    "voice_rejected": "Voz sin autorización",
    "voice_short": "Muestra de voz insuficiente",
    "voice_quality": "Audio insuficiente para verificar",
    "voice_error": "Error de verificación de voz",
    "profile_damaged": "Perfil de voz incompatible o dañado",
    "listening": "Escuchando la orden",
    "followup": "Escuchando tu respuesta",
    "processing": "Procesando voz",
    "executing": "Validando la orden",
    "speaking": "Respondiendo",
    "unavailable": "Micrófono o voz no disponible",
}
ERRORS = (ImportError, OSError, RuntimeError, ValueError)
RETRY_SECONDS = 3
MODEL_IDLE_SECONDS = 30
PLAYBACK_GUARD_SECONDS = 0.45
TEST_SECONDS = 5
RECOGNITION_FAILURES = 2


class RecognitionError(OSError):
    pass


class RecognitionRouteError(RecognitionError):
    pass


class VoiceService:
    def __init__(self, submit, on_state, on_catalog, on_test=None, on_cancel=None, on_history=None):
        self.submit = submit
        self.on_state = on_state
        self.on_catalog = on_catalog
        self.on_test = on_test
        self.on_cancel = on_cancel
        self.on_history = on_history or (lambda _text, _tag: None)
        self.meter = (0, "")
        self.test_progress = None
        self.preferred_routes = {}
        self.test_lock = Lock()
        self.test_request = None
        self.testing = False
        self.profiles = ()
        self.profile_error = False
        self.biometrics = True
        self.last_biometrics = {}
        self.adaptation = Adaptation()
        self.recent_stages = deque(maxlen=40)
        self.stage_session = 0
        self.current_route = None
        self.speaker_model = None
        self.enrollment_request = None
        self.enrolling = False
        self.changed = Event()
        self.stopped = Event()
        self.speech_stop = Event()
        self.catalog = SimpleQueue()
        self.config = VoiceSettings(), True
        self.thread = None
        self.last_state = None
        self.english = None
        self.context_names = lambda: ()
        self.model = None
        self.model_used = 0.0

    def start(self):
        if self.thread is None:
            self.thread = Thread(target=self.run, name="jarvis-voice", daemon=True)
            self.thread.start()

    def configure(self, settings, microphone):
        config = (settings, microphone)
        if config != self.config:
            self.config = config
            self.changed.set()
        if settings.enabled and microphone:
            self.start()
        elif self.thread is None:
            self.notify("disabled" if microphone else "muted")

    def set_profiles(self, profiles, error=False):
        self.profiles = tuple(profiles)
        self.profile_error = bool(error)
        self.changed.set()

    def set_adaptation(self, options):
        self.adaptation = options
        self.changed.set()

    def trace(self, stage, outcome):
        # Never put names, transcript fragments, audio or signatures here.
        entry = {"turno": self.stage_session, "fase": stage, "resultado": outcome}
        self.recent_stages.append(entry)
        LOG.info("voz turno=%s fase=%s resultado=%s", self.stage_session, stage, outcome)

    def set_security(self, biometrics):
        self.biometrics = biometrics
        self.changed.set()

    def record_speaker(self, on_progress, on_done, minimum=ENROLLMENT_FRAMES):
        with self.test_lock:
            self.enrollment_request = (on_progress, on_done, minimum)
            self.changed.set()
        self.start()

    def cancel_enrollment(self):
        with self.test_lock:
            if self.enrollment_request is not None or self.enrolling:
                self.enrollment_request = None
                self.changed.set()

    def refresh_catalog(self):
        self.catalog.put(None)
        self.changed.set()
        self.start()

    def test_microphone(self, selection, interface=""):
        with self.test_lock:
            self.test_progress = None
            self.test_request = (selection, interface)
            self.changed.set()
        self.start()

    def cancel_test(self):
        with self.test_lock:
            if self.test_request is not None or self.testing:
                self.test_request = None
                self.changed.set()

    def stop_speech(self):
        self.speech_stop.set()

    def close(self):
        self.stopped.set()
        self.changed.set()
        if self.thread is not None:
            self.thread.join(timeout=4)

    def notify(self, state, detail=""):
        event = (state, detail)
        if not self.stopped.is_set() and event != self.last_state:
            self.last_state = event
            self.on_state(*event)

    def speech_model(self):
        if self.model is None:
            self.model = spanish_model()
        self.model_used = monotonic()
        return self.model

    def command_model(self):
        if self.config[0].language == "en":
            if self.english is None:
                self.english = english_voice.load()
            self.model_used = monotonic()
            return self.english
        return self.speech_model()

    def foreign_names(self, clip, query, names):
        if not clip or not english_voice.installed():
            return (), ""
        if self.english is None:
            self.english = english_voice.load()
        self.model_used = monotonic()
        from jarvis.voice.recognition import decode_buffer

        segments = decode_buffer(self.english, clip, ())
        independent = (" ".join(result.text for result in segments)
                       if segments and all(result.confidence >= 0.82 for result in segments) else "")
        return foreign_name_hypotheses(self.english, clip, query, names), independent

    def recognize(self):
        return SpanishRecognizer(self.command_model())

    def list_options(self):
        try:
            self.catalog.get_nowait()
        except Empty:
            return
        while True:
            try:
                self.catalog.get_nowait()
            except Empty:
                break
        devices, voices, errors = None, [], []
        try:
            devices = input_devices(refresh=True)
        except ERRORS as error:
            errors.append(f"Micrófonos: {error}")
        try:
            voices = installed_voices(self.changed)
        except ERRORS as error:
            errors.append(f"Voces: {error}")
        self.on_catalog(devices, voices, "\n".join(errors))

    def run(self):
        configure_log()
        try:
            self.run_loop()
        finally:
            self.model = self.speaker_model = self.english = None
            self.meter = (0, "")

    def run_loop(self):
        while not self.stopped.is_set():
            with self.test_lock:
                self.changed.clear()
                request, self.test_request = self.test_request, None
                self.testing = request is not None
                enrollment, self.enrollment_request = self.enrollment_request, None
                self.enrolling = enrollment is not None
            if self.stopped.is_set():
                break
            settings, microphone = self.config
            self.list_options()
            if enrollment is not None:
                try:
                    self.run_enrollment(settings, microphone, *enrollment)
                finally:
                    with self.test_lock:
                        self.enrolling = False
                    self.meter = (0, "")
                if request is not None and self.on_test is not None:
                    self.on_test("Prueba cancelada durante el registro de voz.")
                continue
            if request is not None:
                try:
                    self.run_test(*request, microphone)
                finally:
                    with self.test_lock:
                        self.testing = False
                    self.meter = (0, "")
                    if self.changed.is_set() and self.on_test is not None and not self.stopped.is_set():
                        self.on_test("Prueba cancelada.")
                continue
            if not settings.enabled or not microphone:
                self.model = self.speaker_model = self.english = None
                self.notify("disabled" if microphone else "muted")
                self.changed.wait()
                continue
            if self.biometrics and (self.profile_error or not self.profiles):
                self.model = self.speaker_model = self.english = None
                self.notify("profile_damaged" if self.profile_error else "profiles",
                            MESSAGES[Reason.DAMAGED if self.profile_error else Reason.MISSING])
                self.changed.wait()
                continue
            if self.changed.is_set():
                continue
            try:
                self.notify("starting")
                self.run_capture(settings)
            except DefaultInputChanged as error:
                LOG.info("captura: %s", error)
            except ERRORS as error:
                self.model = None
                stage = "reconocimiento" if isinstance(error, RecognitionError) else "captura"
                LOG.error("%s: %s", stage, error)
                detail = ("Instala las dependencias de voz indicadas en el README."
                          if isinstance(error, ImportError) else str(error))
                self.notify("unavailable", detail)
                self.changed.wait(RETRY_SECONDS)

    def sample(self, pcm, minimum=None):
        if self.model is None:
            self.model = spanish_model()
        if self.speaker_model is None:
            self.speaker_model = local_speaker_model()
        self.model_used = monotonic()
        reading = (extract(self.model, self.speaker_model, pcm) if minimum is None
                   else extract(self.model, self.speaker_model, pcm, minimum))
        self.last_biometrics = {
            "calidad": reading.reason.value if reading.reason else "adecuada",
            "voz_ms": reading.voiced_ms, "pico_porcentaje": reading.peak_percent,
            "fotogramas": reading.sample.frames if reading.sample else 0,
        }
        return reading

    def set_capture_diagnostics(self, capture):
        self.current_route = {
            "interfaz": capture.route.api, "frecuencia": capture.format.rate,
            "canales": capture.format.channels, "formato": capture.format.dtype,
        }

    def run_enrollment(self, settings, microphone, progress, done, minimum):
        if not microphone:
            done(None, "Activa el micrófono en la bandeja antes de grabar.")
            return
        try:
            devices = input_devices(refresh=True)
            selection, interface = devices.migrate(settings.device, settings.interface)
            preferred = self.preferred_routes.get(selection, "")
            with capture_input(devices, selection, self.changed, interface=interface,
                               preferred=preferred, recover_interface=True) as capture:
                if capture is None:
                    done(None, "Grabación cancelada.")
                    return
                self.set_capture_diagnostics(capture)
                progress("Habla ahora. Usa una frase de varios segundos.")
                audio = bytearray()
                deadline = monotonic() + 5
                while not self.changed.is_set() and monotonic() < deadline:
                    pcm = capture.read()
                    self.meter = (capture.level, capture.label)
                    if pcm:
                        audio.extend(pcm)
                if self.changed.is_set():
                    done(None, "Grabación cancelada.")
                    return
                if not interface:
                    self.preferred_routes[selection] = capture.route.legacy_key
            reading = self.sample(bytes(audio), minimum)
            self.last_biometrics["uso"] = "registro_o_prueba"
            done(reading.sample, reading.message())
        except ERRORS as error:
            self.last_biometrics = {"resultado": Reason.ERROR.value, "uso": "registro_o_prueba"}
            LOG.warning("biometría: error de registro (%s)", type(error).__name__)
            done(None, "No se pudo grabar o verificar la muestra. Comprueba el micrófono y su interfaz.")

    def run_capture(self, settings):
        devices = input_devices(refresh=True)
        try:
            detector = WakeDetector(settings.sensitivity, corroborate=lambda audio, sensitivity:
                                    corroborate_wake(self.speech_model(), audio, sensitivity))
        except ERRORS as error:
            raise RecognitionError(f"No se pudo iniciar la detección de «Jarvis»: {error}") from error
        selection, interface = devices.migrate(settings.device, settings.interface)
        preferred = self.preferred_routes.get(selection, "")
        rejected = set()
        while not self.changed.is_set():
            capture = None
            try:
                with capture_input(devices, selection, self.changed, rejected, interface, preferred,
                                   recover_interface=True) as capture:
                    if capture is not None:
                        automatic = capture.automatic and (
                            capture.route.api == "Windows WASAPI" or
                            len({r.api for r in capture.available_routes}) > 1
                        )
                        self.set_capture_diagnostics(capture)
                        self.listen(capture, detector, settings, automatic=automatic)
                    return
            except DefaultInputChanged:
                self.preferred_routes.pop("", None)
                raise
            except (CaptureError, RecognitionRouteError) as error:
                if capture is None:
                    raise
                stage = "reconocimiento" if isinstance(error, RecognitionRouteError) else "captura"
                LOG.warning("%s: probando otra ruta tras %s: %s", stage, capture.label, error)
                if isinstance(error, RecognitionRouteError):
                    reject_recognition(capture, rejected, whole_interface=True)
                else:
                    rejected.add(capture.route.index)
                if preferred == capture.route.legacy_key:
                    preferred = ""
                    self.preferred_routes.pop(selection, None)
                detector.reset()
            finally:
                self.meter = (0, "")

    def preview(self, capture):
        try:
            probe = RecognitionProbe(self.recognize())
            deadline = monotonic() + TEST_SECONDS
            while not self.changed.is_set() and monotonic() < deadline:
                pcm = capture.read()
                self.meter = (capture.level, capture.label)
                if pcm is not None:
                    self.test_progress = probe.feed(pcm, capture.peak)
            if not self.changed.is_set():
                return probe.finish()
        except CaptureError:
            raise
        except ERRORS as error:
            raise RecognitionError(str(error)) from error
        return None

    def run_test(self, selection, interface, microphone):
        if not microphone:
            self.on_test("Activa «Micrófono» en la bandeja para probar la entrada.")
            return
        best, label = None, ""
        rejected = set()
        try:
            devices = input_devices(refresh=True)
            selection, interface = devices.migrate(selection, interface)
            while not self.changed.is_set():
                capture = None
                try:
                    with capture_input(devices, selection, self.changed, rejected, interface) as capture:
                        if capture is None:
                            return
                        self.test_progress = None
                        reading = self.preview(capture)
                        if reading is None:
                            return
                        LOG.info("prueba de voz %s: %s", capture.label, reading.status())
                        score = (reading.recognized, reading.voice, reading.signal)
                        if best is None or score > (best.recognized, best.voice, best.signal):
                            best, label = reading, capture.label
                        if reading.recognized and reading.voice:
                            if not interface:
                                self.preferred_routes[selection] = capture.route.legacy_key
                            break
                        reject_recognition(capture, rejected)
                except CaptureError as error:
                    LOG.warning("captura prueba: %s", error)
                    if capture is not None:
                        rejected.add(capture.route.index)
                        continue
                    if best is None:
                        raise
                    break
            if best is not None and not self.changed.is_set():
                self.test_progress = best
                self.on_test(f"{best.status()} · {label}")
        except ERRORS as error:
            stage = "reconocimiento" if isinstance(error, RecognitionError) else "captura"
            LOG.error("%s prueba: %s", stage, error)
            if not self.changed.is_set():
                self.on_test(f"Falló la prueba de {stage}: {error}")

    def listen(self, capture, detector, settings, automatic=False):
        with ExitStack() as stack:
            meter = None
            if settings.playback_guard and sys.platform == "win32":
                try:
                    meter = stack.enter_context(playback_meter())
                except OSError:
                    self.trace("audio", "medidor_de_salida_no_disponible")
            self.listen_frames(capture, detector, settings, automatic, PlaybackActivity(meter))

    def listen_frames(self, capture, detector, settings, automatic, playback):
        failures = 0
        dialogue = Dialogue(settings.speech_detail, settings.conversational)
        recover = (lambda audio: safe_redecode(self.speech_model(), audio)) if settings.language == "es" else None
        exchange = Conversation(detector, self.recognize, self.notify, recover)
        owner = None
        threshold = settings.speaker_threshold / 100
        self.notify("waiting", capture.notice)
        signal_reported = False
        while not self.changed.is_set():
            if self.speech_stop.is_set():
                self.speech_stop.clear()
                dialogue.clear()
                owner = None
                exchange.reset()
            pcm = capture.read()
            self.meter = (capture.level, capture.label)
            now = monotonic()
            dialogue.expire(now)
            playback.observe(now)
            if pcm is None:
                continue
            if exchange.active is None and now - self.model_used > MODEL_IDLE_SECONDS:
                self.model = self.speaker_model = self.english = None
            if not signal_reported and capture.level >= 3:
                self.trace("audio", "señal_recibida")
                signal_reported = True
            was_listening = exchange.active is not None
            following = exchange.following
            try:
                transcript = exchange.feed(pcm, now)
                if not was_listening and exchange.active is not None:
                    if getattr(detector, "weak", False) is True and playback.overlapped(now):
                        self.trace("activación", "variante_durante_reproduccion")
                        exchange.reset()
                        continue
                    self.stage_session += 1
                    self.trace("activación", "reconocida")
                    owner = None
            except ERRORS as error:
                raise RecognitionError(f"Falló el reconocimiento de voz: {error}") from error
            if was_listening and exchange.active is None and transcript is None:
                if following:
                    dialogue.abandon_question()
                else:
                    LOG.info("reconocimiento: activación sin orden antes del tiempo de espera")
                    self.trace("activación", "sin_orden")
            if transcript is None or self.changed.is_set():
                continue
            if following:
                self.stage_session += 1
                self.trace("activación", "continuación")
            self.trace("transcripción", "clara" if transcript.understood else "baja_confianza")
            capture.pause()
            self.meter = (0, capture.label)
            text = clean(transcript.text)
            intent = parse(normalize_order(transcript.text))
            power_veto = bool(intent and intent[0] == "prohibit" and len(intent) > 1
                              and intent[1] in POWER_PROHIBITIONS)
            safe_stop = transcript.confidence >= 0.73 and (
                power_veto or text in STOP or text in CANCEL_ORDERS or text in {"deten la operacion", "cancela la orden", "no confirmo la orden"} or
                (following and text in {"no", "no gracias", "no, gracias", "no cancela la orden"})
            )
            if transcript.words:
                origin = now - len(exchange.audio) / BYTES_PER_SECOND
                mixed = playback.overlapped(now, origin + transcript.words[0][1], origin + transcript.words[-1][2])
            else:
                mixed = playback.overlapped(now)
            if mixed:
                self.trace("audio", "reproduccion_simultanea")
            choosing = bool(dialogue.pending or dialogue.verbal)
            action = bool(intent and classify(intent) != "query")
            if not safe_stop and needs_clean_turn(transcript, mixed, self.biometrics, action, choosing):
                self.trace("audio", "reproduccion_simultanea_orden_incierta")
                dialogue.clear()
                owner = None
                self.play("La orden se mezcló con otros sonidos. Di Jarvis y repítela.", settings, capture)
                if self.changed.wait(PLAYBACK_GUARD_SECONDS):
                    return
                capture.resume()
                exchange.reset()
                continue
            if following and transcript.confidence < 0.73 and not safe_stop:
                capture.resume()
                exchange.listen_for_reply(now, max(0, exchange.deadline - now))
                continue
            if safe_stop and self.on_cancel:
                self.on_cancel(None)  # Cancelling never grants permission.
                self.on_history(f"VOZ · {transcript.text}", "you")
                self.on_history("Cancelación: ninguna autorización concedida.", "reply")
                dialogue.clear()
                answer = f"De acuerdo, no {intent[1]} «{intent[2]}»." if power_veto else "De acuerdo, cancelado."
                turn = Turn(speech=answer, end=True)
            elif self.biometrics:
                self.last_biometrics = {}
                # A mixed or poorly delimited prefix can never authorize an
                # operation. Only the non-sensitive help response may use it.
                help_only = parse(normalize_order(transcript.text)) == ("help",)
                audio, activation = exchange.speaker_audio(transcript, include_cue=help_only)
                reason, speaker = verify(self.sample, audio, activation,
                                         self.profiles, threshold, owner)
                self.last_biometrics.update(uso="orden", resultado=reason.value)
                self.trace("hablante", reason.value)
                if speaker is None:
                    if reason == Reason.UNAUTHORIZED:
                        dialogue.clear()
                        owner = None
                        self.notify("voice_rejected", MESSAGES[reason])
                        turn = Turn(end=True, accepted=False)
                    else:
                        state = ("voice_short" if reason == Reason.SHORT else
                                 "voice_error" if reason in {Reason.ERROR, Reason.MISSING} else "voice_quality")
                        self.notify(state, MESSAGES[reason])
                        prompt = MESSAGES[reason]
                        if reason == Reason.SHORT and dialogue.verbal:
                            prompt = "Necesito más voz. Di «Sí, confirma la orden», o di «cancela»."
                        elif reason == Reason.SHORT and text == "ayuda":
                            prompt = "Necesito más voz. Di «Dime cómo puedes ayudarme»."
                        turn = Turn(speech=prompt, followup=True)
                else:
                    owner = speaker
                    self.notify("processing")
                    turn = self.interpret(transcript, dialogue, settings, now, speaker, bytes(exchange.audio))
            else:
                owner = UNVERIFIED
                self.trace("hablante", "verificación_desactivada_por_usuario")
                self.notify("processing")
                turn = self.interpret(transcript, dialogue, settings, now, owner, bytes(exchange.audio))
            if self.changed.is_set():
                return
            if following and not turn.accepted and not turn.end:
                capture.resume()
                exchange.listen_for_reply(now, max(0, exchange.deadline - now))
                continue
            if not following and intent and not turn.end:
                failures = 0 if turn.accepted else failures + 1
            warning, interrupted = self.play(turn.speech, settings, capture, owner)
            if self.changed.wait(PLAYBACK_GUARD_SECONDS if turn.speech else 0):
                return
            capture.resume()
            if turn.speech or turn.accepted:
                exchange.reset()
            else:
                # Keep the specific rejection visible until a new activation.
                exchange.reset(notify=False)
            self.check_route(automatic, failures)
            if interrupted:
                self.speech_stop.clear()
                if self.on_cancel:
                    self.on_cancel(None)
                dialogue.clear()
                owner = None
            elif not turn.end and not warning and (turn.followup or (
                settings.conversational and settings.volume and turn.speech and turn.accepted
            )):
                now = monotonic()
                if not turn.followup or not dialogue.expires:
                    dialogue.keep(now, settings.context_seconds)
                exchange.listen_for_reply(now, min(settings.reply_seconds, settings.context_seconds))
            else:
                owner = None
            if warning:
                LOG.warning("síntesis: %s", warning)

    @staticmethod
    def check_route(automatic, failures):
        if automatic and failures >= RECOGNITION_FAILURES:
            raise RecognitionRouteError("Dos activaciones consecutivas sin una orden reconocida.")

    def interpret(self, transcript, dialogue, settings, now, speaker=None, audio=b""):
        if speaker is None:
            return Turn(end=True, accepted=False)
        if not transcript.understood or (dialogue.verbal and transcript.confidence < 0.73):
            LOG.info("reconocimiento: orden descartada por baja confianza (%.2f)", transcript.confidence)
            return Turn(speech="No he entendido la orden.", accepted=False)
        text = self.adaptation.apply(normalize_order(transcript.text))
        intent = parse(text)
        if intent and intent[0] in OPPOSITES:
            score = verb_evidence(transcript, intent[0])
            conflict = False
            if 0.80 <= score < 0.95 and audio:
                try:
                    conflict = contradictory(intent, alternative_transcripts(self.command_model(), audio))
                except ERRORS:
                    LOG.info("reconocimiento: revisión del verbo no disponible")
                    conflict = True
            if score < 0.80 or conflict:
                dialogue.clear()
                self.on_history(f"VOZ · {transcript.original or transcript.text}", "you")
                self.on_history("Rechazo: no se pudo distinguir abrir de cerrar.", "reply")
                self.trace("intención", "verbo_ambiguo")
                return Turn(speech="No distinguí si quieres abrir o cerrar. Di Jarvis y repite la acción completa.",
                            end=True, accepted=False)
        if intent and CATEGORIES.get(classify(intent), CATEGORIES["security"]).risk in {"alto", "crítico"}:
            if transcript.confidence < 0.78 or any(word[3] < 0.55 for word in transcript.words):
                self.trace("intención", "riesgo_con_confianza_insuficiente")
                return Turn(speech="No oí con suficiente claridad la acción sensible. Repítela.", accepted=False)
        self.trace("intención", classify(intent) if intent else "sin_orden_directa")
        if intent and intent[0] not in {"apps", "windows", "screens", "help"} and transcript.confidence < 0.66:
            return Turn(speech="La orden no se oyó con claridad. Repítela, por favor.", accepted=False)
        if self.on_cancel and clean(text) in STOP:
            self.on_cancel(speaker)
        if settings.conversational or dialogue.verbal:
            turn = dialogue.turn(text, now)
        elif parse(text):
            turn = Turn(command=text)
        else:
            return Turn(speech="No he entendido la orden. Puedes decir ayuda.", accepted=False)
        if turn.command is None:
            return turn
        if type(turn.command) is str:
            hints, secondary, uncertain = (), "", False
            if intent and intent[0] in TARGET_ACTIONS:
                words = target_words(transcript, intent[1])
                uncertain = bool(words and min(word[3] for word in words) < 0.72)
                names = self.context_names()
                folded = clean(intent[1])
                if names and audio and (uncertain or not any(clean(name) == folded for name in names)):
                    try:
                        hints = hypotheses(self.command_model(), audio, intent[0], intent[1], names, settings.language)
                        if settings.language == "es" and intent[0] in OPPOSITES:
                            clip = target_audio(transcript, intent[1], audio)
                            foreign, secondary = self.foreign_names(clip, intent[1], names)
                            hints = (*hints, *foreign)
                    except ERRORS:
                        LOG.info("reconocimiento: segunda hipótesis contextual no disponible")
            turn = replace(turn, command=ContextOrder(turn.command, hints, transcript.original or transcript.text, uncertain, secondary))
        elif isinstance(turn.command, (SelectedCommand, ApprovalAnswer)):
            turn = replace(turn, command=replace(turn.command, heard=transcript.text))
        self.notify("executing")
        reply = self.submit(turn.command, speaker)
        while not self.changed.is_set() and not self.speech_stop.is_set():
            try:
                result = reply.result(timeout=0.2)
            except TimeoutError:
                continue
            except Exception as error:
                result = f"No pude completar la orden: {error}"
            return dialogue.answer(turn.command, result)
        reply.cancel()
        return Turn(end=True)

    def play(self, text, settings, capture=None, speaker=None):
        if not text or not settings.volume:
            return "", self.speech_stop.is_set()
        self.notify("speaking")
        try:
            for part in split_speech(text):
                # During playback only the explicit stop grammar has access
                # to microphone frames. The command recognizer stays out.
                model = self.model if capture is not None and WAKE_WORD.casefold() not in part.casefold() else None
                try:
                    # Stopping speech or a pending operation is always safe.
                    token = SpeechCancellation(self.changed, self.speech_stop, capture, model)
                except ERRORS as error:
                    LOG.warning("reconocimiento: no se pudo iniciar la interrupción por voz: %s", error)
                    model = None
                    token = SpeechCancellation(self.changed, self.speech_stop, capture)
                if self.changed.is_set() or self.speech_stop.is_set():
                    break
                if model:
                    capture.resume()
                try:
                    speak(part, settings, token)
                finally:
                    if model:
                        capture.pause()
                if token.error:
                    raise token.error
        except CaptureError:
            raise
        except ERRORS as error:
            return str(error), self.speech_stop.is_set()
        return "", self.speech_stop.is_set()
