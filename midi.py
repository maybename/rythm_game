#!/usr/bin/env python3
"""
Convert a MIDI file to WAV by rendering with FluidSynth or ffmpeg.

Prerequisites:
- fluidsynth (CLI) available on PATH, or
- ffmpeg available on PATH (optionally built with libfluidsynth), or
- pyFluidSynth (optional Python fallback)
- a SoundFont (.sf2) file (pass with --sf2 or place FluidR3_GM.sf2 in a common path)

Usage:
    python3 scripts/midi_to_mp3.py input.mid output.wav --sf2 /path/to/FluidR3_GM.sf2

The script will prefer direct ffmpeg rendering (if built with libfluidsynth),
otherwise use the fluidsynth binary (or pyFluidSynth) to render a WAV.
"""
import argparse
import shutil
import subprocess
import tempfile
import os
import sys
from typing import Optional

COMMON_SF2_PATHS = [
    "/usr/share/sounds/sf2/FluidR3_GM.sf2",
    "/usr/share/soundfonts/FluidR3_GM.sf2",
    "/usr/share/soundfonts/FluidR3_GM/FluidR3_GM.sf2",
    "/usr/local/share/sounds/sf2/FluidR3_GM.sf2",
]


def find_executable(name: str) -> str | None:
    return shutil.which(name)


def find_soundfont(provided: str | None) -> str:
    if provided:
        if os.path.exists(provided):
            return provided
        raise FileNotFoundError(f"Provided soundfont not found: {provided}")
    for p in COMMON_SF2_PATHS:
        if os.path.exists(p):
            return p
    raise FileNotFoundError("No soundfont found. Pass --sf2 /path/to/soundfont.sf2 or install FluidR3_GM.sf2")


def run(cmd, **kwargs):
    print("RUN:", " ".join(map(str, cmd)))
    subprocess.run(list(map(str, cmd)), check=True, **kwargs)


def midi_to_wav(midi_path: str, out_wav: str, sf2: str | None = None, rate: int = 44100, volume: Optional[str] = None):
    if not os.path.exists(midi_path):
        raise FileNotFoundError(midi_path)

    ffmpeg = find_executable('ffmpeg')
    fluidsynth_bin = find_executable('fluidsynth')
    sf2_path = find_soundfont(sf2)

    # helper: detect libfluidsynth in ffmpeg build
    def ffmpeg_has_libfluidsynth(ffmpeg_exe: str) -> bool:
        try:
            p = subprocess.run([ffmpeg_exe, '-version'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
            out = p.stdout + p.stderr
            return 'libfluidsynth' in out.lower()
        except Exception:
            return False

    # 1) If ffmpeg has libfluidsynth support, use it directly to render WAV
    if ffmpeg and ffmpeg_has_libfluidsynth(ffmpeg):
        print('ffmpeg has libfluidsynth — using direct ffmpeg rendering to WAV')
        cmd = [ffmpeg, '-y', '-i', midi_path, '-soundfont', sf2_path, '-ar', str(rate), '-ac', '2']
        if volume:
            cmd += ['-af', f'volume={volume}']
        cmd += [out_wav]
        run(cmd)
        print('Wrote', out_wav)
        return

    # 2) If fluidsynth binary is present, render WAV
    if fluidsynth_bin:
        print('Using fluidsynth binary to render WAV')
        tmp_wav = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
        tmp_wav.close()
        try:
            run([fluidsynth_bin, '-ni', sf2_path, midi_path, '-F', tmp_wav.name, '-r', str(rate)])
            # If ffmpeg is available and a volume filter was requested, use ffmpeg to apply it
            if ffmpeg and volume:
                run([ffmpeg, '-y', '-i', tmp_wav.name, '-af', f'volume={volume}', out_wav])
                print('Wrote', out_wav)
                return
            # otherwise move the temp file into place (works across filesystems)
            shutil.move(tmp_wav.name, out_wav)
            print('Wrote', out_wav)
            return
        finally:
            try:
                if os.path.exists(tmp_wav.name):
                    os.unlink(tmp_wav.name)
            except Exception:
                pass

    # 3) Try Python pyFluidSynth (fluidsynth package)
    try:
        import fluidsynth as pyfluidsynth  # pyFluidSynth
    except Exception:
        pyfluidsynth = None

    if pyfluidsynth is not None:
        print('Using pyFluidSynth to render WAV')
        tmp_wav = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
        tmp_wav.close()
        try:
            if hasattr(pyfluidsynth, 'midi_to_audio'):
                pyfluidsynth.midi_to_audio(midi_path, sf2_path, tmp_wav.name)
            else:
                # best-effort: many pyFluidSynth versions expose midi_to_audio; otherwise fail
                raise RuntimeError('pyFluidSynth missing midi_to_audio; please install fluidsynth CLI')
            # If ffmpeg is available and a volume filter was requested, use ffmpeg to apply it
            if ffmpeg and volume:
                run([ffmpeg, '-y', '-i', tmp_wav.name, '-af', f'volume={volume}', out_wav])
                print('Wrote', out_wav)
                return
            shutil.move(tmp_wav.name, out_wav)
            print('Wrote', out_wav)
            return
        finally:
            try:
                if os.path.exists(tmp_wav.name):
                    os.unlink(tmp_wav.name)
            except Exception:
                pass

    raise SystemExit('No renderer available: install ffmpeg with libfluidsynth, or install fluidsynth binary, or pip install pyfluidsynth')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description='Render MIDI to WAV')
    p.add_argument('midi')
    p.add_argument('out', help='Output WAV file')
    p.add_argument('--sf2', default=None, help='Path to SoundFont (.sf2)')
    p.add_argument('--rate', default=44100, type=int, help='Sample rate for rendering')
    p.add_argument('--volume', default=None, help='ffmpeg volume filter value, e.g. 2.0 or 6dB')
    args = p.parse_args()
    try:
        midi_to_wav(args.midi, args.out, args.sf2, args.rate, args.volume)
    except subprocess.CalledProcessError as e:
        print('Command failed:', e, file=sys.stderr)
        sys.exit(2)
    except Exception as e:
        print('Error:', e, file=sys.stderr)
        sys.exit(1)
