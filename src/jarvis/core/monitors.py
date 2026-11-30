"""Names and geometric relations for a logical desktop."""
from dataclasses import dataclass

from jarvis.commands.parser import clean


@dataclass(frozen=True)
class Display:
    number: int
    bounds: tuple
    work: tuple
    primary: bool
    identifier: str = ""
    model: str = ""
    manufacturer: str = ""
    dpi: int | None = None

    def description(self, alias=""):
        return " · ".join(dict.fromkeys(part for part in (alias, self.manufacturer, self.model) if part))


def centre(bounds):
    left, top, right, bottom = bounds
    return (left + right) / 2, (top + bottom) / 2


def select_display(displays, selector, current=None, aliases=None):
    if type(selector) is int and selector > 0:
        return displays.get(selector)
    if selector in (None, 0) or selector == ("current", ""):
        if selector == ("current", ""):
            return displays.get(current)
        return displays.get(current) or next((item for item in displays.values() if item.primary), None)
    kind, value = selector
    if kind == "alias":
        matches = [item for item in displays.values() if value in (
            clean((aliases or {}).get(item.identifier, "")), clean(item.model), clean(item.manufacturer),
            clean(item.description()),
        )]
        if len(matches) > 1:
            raise ValueError("Varias pantallas tienen ese nombre. Usa un número o asigna un alias distinto.")
        return matches[0] if matches else None
    source = select_display(displays, None, current)
    if source is None:
        return None
    horizontal, sign = {"left": (True, -1), "right": (True, 1),
                        "top": (False, -1), "bottom": (False, 1)}[value]
    axis = 0 if horizontal else 1
    cross = 1 - axis
    bounds = source.bounds
    options = []
    for item in displays.values():
        if item.number == source.number:
            continue
        frame = item.bounds
        gap = frame[axis] - bounds[axis + 2] if sign > 0 else bounds[axis] - frame[axis + 2]
        overlap = min(frame[cross + 2], bounds[cross + 2]) - max(frame[cross], bounds[cross])
        if gap >= 0 and overlap > 0:
            offset = abs(centre(frame)[cross] - centre(bounds)[cross])
            options.append((gap, -overlap, offset, item.number, item))
    return min(options)[-1] if options else None


def reference_screen(selector, current):
    """Unqualified directions refer to the primary monitor; placements stay local."""
    return None if selector == 0 or isinstance(selector, tuple) and selector[0] == "relative" else current


def covers_work_area(actual, work, tolerance):
    return all(abs(given - wanted) <= tolerance for given, wanted in zip(actual, work))


def map_rectangles(displays, width, height, margin=12):
    if not displays:
        return {}
    left = min(item.bounds[0] for item in displays.values())
    top = min(item.bounds[1] for item in displays.values())
    right = max(item.bounds[2] for item in displays.values())
    bottom = max(item.bounds[3] for item in displays.values())
    scale = min((width - 2 * margin) / max(1, right - left),
                (height - 2 * margin) / max(1, bottom - top))
    return {item.number: tuple(margin + (value - origin) * scale for value, origin in
                              zip(item.bounds, (left, top, left, top))) for item in displays.values()}
