"""Audio in, lines out.

The model is a streaming one: it hears every moment of sound exactly once and
never takes back a word. That is what keeps this down to a few percent of one
processor core.
"""

import numpy as np

from .lines import ENOUGH, line_end
from .privacy import no_telemetry

no_telemetry()  # before the engine is loaded
import sherpa_onnx  # noqa: E402

RATE = 16000
PAUSE = 0.9  # seconds of quiet that end what is being said
QUIET = 10 ** (-60 / 20)  # below this level there is nothing to hear
IDLE = 3.0  # after this many seconds of quiet the model stops working
LEAD = 0.5  # seconds kept from before the sound comes back


class Engine:
    def __init__(self, model, threads=1, letters=ENOUGH):
        self.letters = letters
        self.model = sherpa_onnx.OnlineRecognizer.from_transducer(
            tokens=str(model / "tokens.txt"),
            encoder=str(model / "encoder.onnx"),
            decoder=str(model / "decoder.onnx"),
            joiner=str(model / "joiner.onnx"),
            num_threads=threads,
            sample_rate=RATE,
            enable_endpoint_detection=True,
            rule1_min_trailing_silence=60,
            rule2_min_trailing_silence=PAUSE,
            rule3_min_utterance_length=3600,
        )
        self.stream = self.model.create_stream()
        self.given = 0  # words of the current utterance already given out
        self.quiet = 0.0
        self.lead = []

    def feed(self, block, rate=RATE):
        """Takes float32 mono samples and returns the lines that are now ready."""
        if len(block) == 0:
            return []
        seconds = len(block) / rate
        if float(np.max(np.abs(block))) < QUIET:
            self.quiet += seconds
            if self.quiet > IDLE:
                self.lead.append(block)
                while sum(map(len, self.lead)) > LEAD * rate:
                    self.lead.pop(0)
                return []
        else:
            self.quiet = 0.0
            for old in self.lead:
                self.stream.accept_waveform(rate, old)
            self.lead = []
        self.stream.accept_waveform(rate, block)
        return self._decode()

    def forget(self):
        """Drops what it was hearing."""
        self.stream = self.model.create_stream()
        self.given = 0
        self.lead = []

    def finish(self):
        """No more audio: whatever is left."""
        self.stream.accept_waveform(RATE, np.zeros(int(RATE * 1.5), np.float32))
        self.stream.input_finished()
        lines = self._decode()
        lines += self._lines(last=True)
        self.stream = self.model.create_stream()
        self.given = 0
        return lines

    def _decode(self):
        lines = []
        while self.model.is_ready(self.stream):
            self.model.decode_stream(self.stream)
            ended = self.model.is_endpoint(self.stream)
            lines += self._lines(last=ended)
            if ended:
                self.model.reset(self.stream)
                self.given = 0
        return lines

    def _lines(self, last):
        words = self.model.get_result(self.stream).split()[self.given :]
        lines = []
        while words:
            # The last word may still grow, or get its comma
            n = line_end(words, len(words) if last else len(words) - 1, last, self.letters)
            if not n:
                break
            lines.append(" ".join(words[:n]))
            words = words[n:]
            self.given += n
        return lines
