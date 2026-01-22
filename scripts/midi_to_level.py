#!/home/michal/Desktop/game/.venv/bin/python python3
"""
Convert first instrument from a MIDI file into your game's level JSON format.
Usage:
    python3 scripts/midi_to_level.py input.mid output.json --fps 100 --channel 0

Notes:
- Requires `pretty_midi` (pip install pretty_midi)
- Ticks are computed as seconds * fps (from config or passed --fps)
- By default all notes go to `channel` (default 0). You can modify mapping logic.
"""
import argparse
import json
import os

try:
    import pretty_midi
except Exception as e:
    raise ImportError("pretty_midi is required: pip install pretty_midi")


def midi_to_level(midi_path: str, out_path: str, fps: int = 100, channel: int = 0):
    pm = pretty_midi.PrettyMIDI(midi_path)
    if len(pm.instruments) == 0:
        raise SystemExit("No instruments found in MIDI")
    inst = pm.instruments[0]

    notes = []
    for n in inst.notes:
        tick = int(n.start * fps)
        length = max(1, int((n.end - n.start) * fps))
        notes.append({
            "channel": channel,
            "tick": tick,
            "length": length,
        })

    level = {
        "notes": notes,
        "song": ""
    }

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(level, f, indent=4)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("midi", help="Input MIDI file")
    p.add_argument("out", help="Output level JSON file")
    p.add_argument("--fps", type=int, default=100, help="Ticks per second (game FPS)")
    p.add_argument("--channel", type=int, default=0, help="Channel index to assign notes to")
    args = p.parse_args()
    midi_to_level(args.midi, args.out, args.fps, args.channel)
