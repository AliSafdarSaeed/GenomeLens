"""A step player for algorithm animations: a slider plus Play / Pause / Step / Reset.

The frames come from a tracer (cached by the page). The current step lives in
st.session_state. The body runs inside st.fragment, so while it plays only this
block reruns on a timer (run_every), not the whole page. Starting or stopping the
timer needs one full rerun, because run_every is fixed when the fragment is made.
Only one player runs at a time: pressing Play pauses every other player.
"""

from __future__ import annotations

from typing import Callable, Hashable

import streamlit as st

SPEEDS = {"Slow": 1.0, "Normal": 0.5, "Fast": 0.2}  # seconds per step
_PLAYERS = "_gl_players"


def _keys(key: str) -> dict[str, str]:
    """Namespace widget and playback state so multiple players can share a page."""
    return {k: f"{key}__{k}" for k in ("step", "playing", "speed", "rerun", "sig")}


def _pause_all_but(key: str) -> None:
    """Stop playback for the other players without losing their frame positions."""
    for other in st.session_state.get(_PLAYERS, set()):
        if other != key:
            st.session_state[f"{other}__playing"] = False


def _on_play(key: str, last: int) -> None:
    """Toggle playback, restarting at frame zero if the player reached the end."""
    k = _keys(key)
    ss = st.session_state
    playing = not ss[k["playing"]]
    if playing:
        _pause_all_but(key)
        if ss[k["step"]] >= last:
            ss[k["step"]] = 0
    ss[k["playing"]] = playing
    ss[k["rerun"]] = True


def _on_step(key: str, delta: int, last: int) -> None:
    """Pause and move by delta frames, clamping the frame index to [0, last]."""
    k = _keys(key)
    ss = st.session_state
    if ss[k["playing"]]:
        ss[k["playing"]] = False
        ss[k["rerun"]] = True
    ss[k["step"]] = min(max(ss[k["step"]] + delta, 0), last)


def _on_reset(key: str) -> None:
    """Return to frame zero and stop the timer if it was running."""
    k = _keys(key)
    ss = st.session_state
    if ss[k["playing"]]:
        ss[k["rerun"]] = True
    ss[k["playing"]] = False
    ss[k["step"]] = 0


def _on_slider(key: str) -> None:
    """Keep the frame selected by the slider and suspend automatic advancement."""
    k = _keys(key)
    if st.session_state[k["playing"]]:
        st.session_state[k["playing"]] = False
        st.session_state[k["rerun"]] = True


def _on_speed(key: str) -> None:
    """Request a new fragment interval only when playback is active."""
    k = _keys(key)
    if st.session_state[k["playing"]]:
        st.session_state[k["rerun"]] = True


def set_step(key: str, step: int) -> None:
    """Jump a player to a step (used by demo presets). Call before the player is drawn."""
    st.session_state[f"{key}__step"] = step
    st.session_state[f"{key}__playing"] = False


def stepper(key: str, n_frames: int, render: Callable[[int], None], *,
            signature: Hashable = None, label: str = "Step", default_speed: str = "Normal") -> None:
    """Draw the controls and the current frame; render(step) draws one frame.

    signature: anything that identifies the input; when it changes the player
    goes back to step 0 and stops.
    """
    if n_frames <= 0:
        return
    ss = st.session_state
    k = _keys(key)
    last = n_frames - 1
    ss.setdefault(_PLAYERS, set()).add(key)
    if ss.get(k["sig"], signature) != signature:
        ss[k["step"]] = 0
        ss[k["playing"]] = False
    ss[k["sig"]] = signature
    if k["step"] not in ss or not 0 <= ss[k["step"]] <= last:
        ss[k["step"]] = 0
    ss.setdefault(k["playing"], False)
    ss.setdefault(k["speed"], default_speed)
    interval = SPEEDS.get(ss[k["speed"]], 0.5) if ss[k["playing"]] else None

    @st.fragment(run_every=interval, key=f"{key}__frag")
    def body() -> None:
        # Consume the flag once so the full rerun can rebuild the timer without looping.
        if ss.pop(k["rerun"], False):
            st.rerun()
        if ss[k["playing"]]:
            if ss[k["step"]] < last:
                ss[k["step"]] += 1
            if ss[k["step"]] >= last:
                ss[k["playing"]] = False
                st.rerun()

        c_play, c_step, c_reset, c_speed, c_info = st.columns([1.1, 1, 1, 1.3, 3.6], vertical_alignment="center")
        c_play.button("Pause" if ss[k["playing"]] else "Play",
                      icon=":material/pause:" if ss[k["playing"]] else ":material/play_arrow:",
                      key=f"{key}__btn_play", on_click=_on_play, args=(key, last), width="stretch")
        c_step.button("Step", icon=":material/skip_next:", key=f"{key}__btn_step",
                      on_click=_on_step, args=(key, 1, last), width="stretch")
        c_reset.button("Reset", icon=":material/replay:", key=f"{key}__btn_reset",
                       on_click=_on_reset, args=(key,), width="stretch")
        c_speed.selectbox("Speed", list(SPEEDS), key=k["speed"], on_change=_on_speed, args=(key,),
                          label_visibility="collapsed")
        c_info.markdown(f"**{label} {ss[k['step']] + 1} of {n_frames}**")
        if last > 0:
            st.slider(label, 0, last, key=k["step"], on_change=_on_slider, args=(key,),
                      label_visibility="collapsed")
        render(ss[k["step"]])

    body()
