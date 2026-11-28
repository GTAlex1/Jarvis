"""Names and geometric relations for a logical desktop."""
from dataclasses import dataclass
from math import hypot

from commands import clean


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
    if selector in (None, 0):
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
    cx, cy = centre(source.bounds)
    horizontal, sign = {"left": (True, -1), "right": (True, 1),
                        "top": (False, -1), "bottom": (False, 1)}[value]
    options = []
    for item in displays.values():
        if item.number == source.number:
            continue
        x, y = centre(item.bounds)
        axis, cross = (x - cx, y - cy) if horizontal else (y - cy, x - cx)
        if axis * sign > 0 and abs(axis) >= abs(cross) * .7:
            options.append((hypot(axis, cross) + abs(cross), item.number, item))
    return min(options)[2] if options else None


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
