from contracts import Refusal, WeaveState


class Loom:
    def __init__(self, options, parser):
        self.parser, self.start, self.rows = parser, options.seed, ()

    def load(self, text, breakPercent):
        deck = self.parser.parse(text)
        if type(deck) is Refusal:
            return deck
        if type(breakPercent) is not int or breakPercent < 0 or breakPercent > 50:
            return Refusal(code='bad_count')
        self.rows, self.name, self.hooks, self.woven, self.stops, self.broken = deck.rows, deck.name, deck.hooks, (), 0, False
        self.S, self.p = self.start % 2147483648, breakPercent
        return self._state()

    def _state(self):
        n = len(self.woven)
        return WeaveState(deck=self.name, hooks=self.hooks, picks=n, nextRow=n % len(self.rows) + 1, passes=n // len(self.rows), stops=self.stops, broken=self.broken)

    def weave(self, count):
        if self.rows == ():
            return Refusal(code='no_deck')
        if self.broken:
            return Refusal(code='thread_broken')
        if type(count) is not int or count < 1 or count > 10000:
            return Refusal(code='bad_count')
        before = len(self.woven)
        for _ in range(count):
            self.S = (self.S * 1103515245 + 12345) % 2147483648
            if self.S // 65536 % 100 < self.p:
                self.stops, self.broken = self.stops + 1, True
                break
            self.woven += (self.rows[len(self.woven) % len(self.rows)],)
        return self.woven[before:]

    def unweave(self, count):
        if self.rows == ():
            return Refusal(code='no_deck')
        if self.broken:
            return Refusal(code='thread_broken')
        if type(count) is not int or count < 1 or count > len(self.woven):
            return Refusal(code='bad_count')
        self.woven = self.woven[:len(self.woven) - count]
        return self._state()

    def mend(self):
        if self.rows == ():
            return Refusal(code='no_deck')
        self.broken = False
        return self._state()

    def state(self):
        return self._state() if self.rows else Refusal(code='no_deck')

    def cloth(self):
        return self.woven if self.rows else Refusal(code='no_deck')


def create(options, cardParser):
    return Loom(options, cardParser)
