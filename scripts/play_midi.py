#!/usr/bin/env python3
"""
Simple MIDI player using `mido`.
Usage:
    pip install mido python-rtmidi
    python3 scripts/play_midi.py file.mid

This will open the default output port and stream messages in real-time.
"""
import argparse
import time

try:
    import mido
except Exception:
    raise ImportError("mido is required: pip install mido python-rtmidi")


def play(midi_path: str, port_name: str | None = None):
    mid = mido.MidiFile(midi_path)
    if port_name is None:
        out = mido.open_output()
    else:
        out = mido.open_output(port_name)

    start = time.time()
    for msg in mid.play():
        if not msg.is_meta:
            out.send(msg)
    out.close()


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('midi')
    p.add_argument('--port', default=None)
    args = p.parse_args()
    play(args.midi, args.port)
