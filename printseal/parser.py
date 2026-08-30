"""Small, explicit G-code tokenizer and modal-state simulator."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, replace


class ParseError(ValueError):
    """A source line cannot be interpreted as a supported G-code line."""


@dataclass(frozen=True)
class Event:
    line: int
    command: str
    params: dict[str, float]
    raw: str
    tail: str = ""


@dataclass(frozen=True)
class State:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    e: float = 0.0
    unit_scale: float = 1.0
    absolute_xyz: bool = True
    absolute_e: bool = True
    feed_mm_min: float = 0.0
    homed: bool = False
    hotend_target: float | None = None
    bed_target: float | None = None
    move_count: int = 0
    layer_count: int = 0
    distance_mm: float = 0.0
    extrusion_mm: float = 0.0


_COMMAND = re.compile(r"(?P<command>(?:G|M|T)\d+|[A-Za-z_$][A-Za-z0-9_]*)", re.IGNORECASE)
_WORD = re.compile(
    r"(?P<letter>[A-Za-z])\s*(?P<value>[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)"
)
_STRICT = {
    "G0",
    "G1",
    "G2",
    "G3",
    "G20",
    "G21",
    "G28",
    "G90",
    "G91",
    "G92",
    "M18",
    "M82",
    "M83",
    "M84",
    "M104",
    "M109",
    "M140",
    "M190",
    "M211",
    "M303",
    "M500",
    "M502",
}


def parse_text(text: str) -> list[Event]:
    events: list[Event] = []
    for line_number, source in enumerate(text.splitlines(), start=1):
        body = source.split(";", 1)[0].strip()
        if not body:
            continue
        match = _COMMAND.match(body)
        if match is None:
            raise ParseError(f"line {line_number}: expected a G-code command")
        command = match.group("command").upper()
        remainder = body[match.end() :]
        params: dict[str, float] = {}
        consumed = 0
        for word in _WORD.finditer(remainder):
            gap = remainder[consumed : word.start()]
            if gap.strip() and command in _STRICT:
                raise ParseError(f"line {line_number}: malformed parameter near {gap.strip()[0]}")
            letter = word.group("letter").upper()
            if letter in params:
                raise ParseError(f"line {line_number}: duplicate parameter {letter}")
            params[letter] = float(word.group("value"))
            consumed = word.end()
        tail = remainder[consumed:].strip()
        if tail and command in _STRICT:
            raise ParseError(f"line {line_number}: malformed parameter near {tail[0]}")
        events.append(Event(line_number, command, params, source.rstrip(), tail))
    return events


def _coordinate(old: float, value: float, absolute: bool, scale: float) -> float:
    return value * scale if absolute else old + value * scale


def simulate(events: list[Event]) -> State:
    state = State()
    for event in events:
        state = advance(state, event)
    return state


def advance(state: State, event: Event) -> State:
    command = event.command
    p = event.params
    if command == "G20":
        return replace(state, unit_scale=25.4)
    if command == "G21":
        return replace(state, unit_scale=1.0)
    if command == "G90":
        return replace(state, absolute_xyz=True)
    if command == "G91":
        return replace(state, absolute_xyz=False)
    if command == "M82":
        return replace(state, absolute_e=True)
    if command == "M83":
        return replace(state, absolute_e=False)
    if command == "G28":
        return replace(state, homed=True)
    if command == "G92":
        return replace(
            state,
            x=p.get("X", state.x / state.unit_scale) * state.unit_scale,
            y=p.get("Y", state.y / state.unit_scale) * state.unit_scale,
            z=p.get("Z", state.z / state.unit_scale) * state.unit_scale,
            e=p.get("E", state.e / state.unit_scale) * state.unit_scale,
        )
    if command in {"G0", "G1", "G2", "G3"}:
        x = (
            _coordinate(state.x, p["X"], state.absolute_xyz, state.unit_scale)
            if "X" in p
            else state.x
        )
        y = (
            _coordinate(state.y, p["Y"], state.absolute_xyz, state.unit_scale)
            if "Y" in p
            else state.y
        )
        z = (
            _coordinate(state.z, p["Z"], state.absolute_xyz, state.unit_scale)
            if "Z" in p
            else state.z
        )
        e = (
            _coordinate(state.e, p["E"], state.absolute_e, state.unit_scale)
            if "E" in p
            else state.e
        )
        feed = p["F"] * state.unit_scale if "F" in p else state.feed_mm_min
        distance = math.dist((state.x, state.y, state.z), (x, y, z))
        e_delta = e - state.e
        return replace(
            state,
            x=x,
            y=y,
            z=z,
            e=e,
            feed_mm_min=feed,
            move_count=state.move_count + 1,
            layer_count=state.layer_count + (1 if z > state.z + 1e-9 else 0),
            distance_mm=state.distance_mm + distance,
            extrusion_mm=state.extrusion_mm + max(0.0, e_delta),
        )
    if command in {"M104", "M109"} and "S" in p:
        return replace(state, hotend_target=p["S"])
    if command in {"M140", "M190"} and "S" in p:
        return replace(state, bed_target=p["S"])
    return state
