#! /home/michal/Desktop/game/.venv/bin/python

import pygame
import json
import os
import pretty_midi


def get_path(src:str, path: list[str]):
    out = src
    for p in path:
        out = os.path.join(out, p)

    return out

def import_midi(path: str):
    if not os.path.exists(path):
        raise FileNotFoundError("Invalid path to midi")

    pm = pretty_midi.PrettyMIDI(path)
    if len(pm.instruments) == 0:
        raise SystemExit("No instruments found in MIDI")
    inst = pm.instruments[0]

    notes: list[dict[str,float]] = []
    l_pitch = 0
    l_chan = 0
    for n in inst.notes:
        tick = n.start
        length = (n.end - n.start)
        if length <= 0.2:
            continue
        
        pitch = int(n.pitch)%12
        val: int = pitch - l_pitch # note in one octave

        if val > 0:
            channel = l_chan + (val+1)//2
        elif val == 0:
            channel = l_chan
        else:
            channel = l_chan - (val+1)//2

        channel %= 4

        notes.append({
            "channel": channel,
            "tick": tick,
            "length": length,
        })
        l_chan = channel
        l_pitch = pitch

    print(notes, len(notes))
    # input()
    return notes


class Note:
    def __init__(self, start: int, length: int) -> None:
        # start: int                - start in ticks
        # end: int                  - end in ticks
        self.pressed = False
        self.start = start
        self.length = length

    def draw(self, pos: tuple[int, int], width: int, color: tuple[int, int, int], screen: pygame.Surface):
        # pos: tuple[int, int]       - pos of top left corner
        # width: int                 - width of the note
        # color: tuple[int,int,int]  - color in RGB
        # surface: pygame.Surface    - where to draw
        
        
        p_color = pygame.color.Color(color[0], color[1], color[2])
        gray = pygame.color.Color(100,100,100)

        if self.pressed:
            p_color = gray
        height = self.length

        pygame.draw.rect(screen, p_color, pygame.rect.Rect(pos[0], pos[1] - self.length, width, height))

    def in_time(self, time: int) -> bool:
        if self.start <= time and self.start + self.length >= time:
            return True
        else:
            return False

class Channel:
    def __init__(self, id: int, pos: tuple[int,int], width: int, color: tuple[int, int, int], key: int):
        self.id = id
        self.notes: list[tuple[int,'Note']] = []
        self.time: int = 0
        self.pos = pos
        self.width = width
        self.color = color
        self.key = key

    def add_note(self, note: 'Note', tick: int):
        self.notes.append((tick, note))
        self.notes.sort(key=lambda x: x[0])

    def tick(self, surface: pygame.Surface, keys: set[int]) -> int:
        score = 0
        if len(self.notes) == 0:
            return score
        _, note = self.notes[0]
        while note.start + note.length < self.time:
            self.notes.pop(0)
            if not note.pressed:
                score -= 1
            if len(self.notes) == 0:
                return score
            _, note = self.notes[0]
        # keys is a set of pressed key constants
        print(self.key in keys, note.in_time(self.time))
        if note.in_time(self.time) and (self.key in keys):
            print(self.time, self.pos[1] - (note.start - self.time))
            note.pressed = True
            score += 1

        pygame.draw.line(surface, pygame.color.THECOLORS["black"], (0, self.pos[1]), (1000, self.pos[1]))
        for tick, note in self.notes:
            y = self.pos[1] - (tick - self.time)
            if y < 0:
                break
            pos = (self.pos[0], y)
            note.draw(pos, self.width - 2, self.color, surface)

        self.time += 1
        return score


class Game:
    def __init__(self):
        # initialize pygame subsystems before creating windows or reading input
        pygame.init()
        try:
            pygame.mixer.init()
        except Exception:
            pass

        self.src = os.path.join(os.getcwd(), 'src')
        self.config_file = os.path.join(self.src, 'config.json')

        if os.path.exists(self.config_file):
            with open(self.config_file) as f:
                self.config = json.load(f)
        else:
            raise FileExistsError('Invalid config path, check your directory')

        self.display_size = self.config["settings"]["screen_size"][:2]
        self.display = pygame.display.set_mode(self.display_size, pygame.RESIZABLE)   # default window
        self.screen = pygame.Surface(self.display_size)
        self.timer = pygame.time.Clock()
        self.fps = self.config["settings"]["FPS"]

    def main(self):
        l_path = self.config["levels"][0]["cfg_path"]
        self.level(get_path(self.src, l_path))

    def level(self, cfg:str):
        l = Level(self)
        l.load_level(cfg)
        l.start(self.screen)

        running = True
        pressed_keys: set[int] = set()
        pause = False
        l.bkg_music.unpause()
        while running:

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    break

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        pause = not pause
                        print("pause", pause)

                    pressed_keys.add(event.key)
                elif event.type == pygame.KEYUP:
                    pressed_keys.discard(event.key)

            if not pause:
                l.bkg_music.unpause()
                self.screen = pygame.Surface(self.display_size)
                running = l.proc(self.screen, pressed_keys)

                pygame.transform.scale(self.screen, self.display.get_size(), self.display)
                pygame.display.flip()
                self.timer.tick(self.fps)   # FPS
                print("hi")
            
            else:
                l.bkg_music.pause()

        print(l.score)
        print(l.in_row)
        print(l.fail)


class Level():
    def __init__(self, Game: 'Game'):
        self.g = Game
        
        self.score = 0
        self.in_row = 0
        self.fail = 0


        self.background = pygame.image.load(get_path(self.g.src, self.g.config["images"]["level_bkg"])).convert()
        pygame.transform.scale(self.background, self.g.display_size)

        self.channels: dict[int, Channel] = {}
        self.loaded = False
        for i, chan in enumerate(self.g.config["channels"]):
            self.channels[i] = Channel(i, chan["pos"], chan["width"], chan["color"], key = pygame.key.key_code(chan["key"]))

    def load_level(self, cfg:str):
        if os.path.exists(cfg):
            with open(cfg) as f:
                self.l_conf = json.load(f)
        else:
            raise FileExistsError("Invalid Level config file: ", cfg)
        
        midi: str | None = None
        if not self.l_conf["midi"] == [] and os.path.exists(get_path(self.g.src, self.l_conf["midi"])):
            midi = get_path(self.g.src, self.l_conf["midi"])
            self.l_conf["notes"] = import_midi(midi)

        for note in self.l_conf["notes"]:
            tick, length = note["tick"] * self.g.fps, note["length"] * self.g.fps

            self.channels[note["channel"]].add_note(Note(tick, length), tick)

        self.song = get_path(self.g.src, self.l_conf["song"])
        if os.path.exists(self.song):
            if midi is not None:
                fold = get_path(self.g.src, ["sounds"])
                if not os.path.exists(fold):
                    os.mkdir(fold)

                self.song = get_path(self.g.src, ["sounds", self.l_conf["name"]+".wav"])
                try:
                    from midi import midi_to_wav
                    midi_to_wav(midi, self.song, volume="4.0")
                except Exception as e:
                    print(e)
                    self.song = ""

                with open(cfg, "w") as f:
                    json.dump(self.l_conf, f)
        else:
            self.song = ""

        if not self.song == "":
            self.bkg_music = pygame.mixer.Channel(0)
            self.bkg_music.queue(pygame.mixer.Sound(self.song))


        self.loaded = True
        
    def start(self, surface: pygame.Surface):
        if not self.loaded:
            raise EnvironmentError("Level not loaded, load level first")
        if not self.song == "":
            self.bkg_music.unpause()
        surface.blit(self.background, (0, 0))
    
    def proc(self, surface: pygame.Surface, pressed_keys: set[int]) -> bool:
        surface.blit(self.background, (0, 0))
        # diagnostic: print whether the window has keyboard focus
        print("focused:", pygame.key.get_focused(), "display_active:", pygame.display.get_active())
        # `pressed_keys` is passed from the main loop (updated via KEYDOWN/KEYUP)
        more = False
        for _, channel in self.channels.items():
            points = channel.tick(surface, pressed_keys)
            if points > 0:
                self.in_row += 1
                self.score += points + points * self.in_row/20
            else:
                self.in_row = 0
                if points < 0:
                    self.fail += 1
                    print("fail")

            if len(channel.notes) > 0:
                more = True

        return more





if __name__ == "__main__":
    g = Game()
    g.main()