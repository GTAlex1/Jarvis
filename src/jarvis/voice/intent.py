"""Assess the spoken operator independently of the application it names."""
import json

from jarvis.commands.parser import ACTIONS, ENGLISH_REQUEST, clean, parse
from jarvis.commands.language import REQUEST
from jarvis.commands.words import colloquial_verb
from jarvis.voice.wake_word import BYTES_PER_SECOND, RATE


OPPOSITES = {"open": "close", "close": "open"}


def verb_evidence(transcript, action):
    if transcript.recovered:
        return 0.0
    words = [clean(word[0]) for word in transcript.words]
    phrase = " ".join(words)
    if prefix := REQUEST.match(phrase) or ENGLISH_REQUEST.match(phrase):
        index = len(prefix[0].split())
    else:
        index = 0
    if index >= len(words):
        return 0.0
    operator = colloquial_verb(words[index])
    if ACTIONS.get(operator) == action or (operator == "pon" and action == "open"):
        return transcript.words[index][3]
    return 0.0


def alternative_transcripts(model, audio):
    from vosk import KaldiRecognizer

    decoder = KaldiRecognizer(model, RATE)
    decoder.SetMaxAlternatives(3)
    completed = decoder.AcceptWaveform(audio[:6 * BYTES_PER_SECOND])
    result = decoder.Result() if completed else decoder.FinalResult()
    return tuple(item.get("text", "") for item in json.loads(result).get("alternatives", ())[:3])


def contradictory(intent, alternatives):
    action = intent[0]
    for text in alternatives:
        other = parse(text)
        if other and other[0] in {OPPOSITES[action], "prohibit", "compound", "cancel_order"}:
            return True
    return False
