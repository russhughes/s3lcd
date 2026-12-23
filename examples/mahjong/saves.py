"""Two alternating checkpoints keep the previous move if a write is interrupted."""
import json
import os

from game import Game, NAMES


# JSON stores the layout name so reordering the layouts preserves old deals.
# Change this version if the fields or their meanings change.
SAVE_VERSION = 1


def restore(record):
    """Validate a deal and replay the moves to reconstruct the live mask."""
    version, serial, name, shaded, faces, solution, history = record
    if type(version) is not int or version != SAVE_VERSION:
        raise ValueError("Unknown save version")
    if type(serial) is not int or serial < 1 or type(shaded) is not bool:
        raise ValueError("Invalid checkpoint")
    if not all(type(items) is list for items in (faces, solution, history)):
        raise ValueError("Invalid saved lists")
    if not all(type(face) is int for face in faces):
        raise ValueError("Invalid picture")
    if sorted(faces) != sorted(list(range(8))*4) or len(solution) != 16 or len(history) > 16:
        raise ValueError("Invalid deal")
    game = Game(NAMES.index(name), (faces, [tuple(pair) for pair in solution]))
    # Check the full solution and the player's possibly different route.
    # Checking legality also rejects repeated or already removed positions.
    for route in (solution, history):
        game.restart()
        for a, b in route:
            if (type(a) is not int or type(b) is not int or
                    not 0 <= a < 32 or not 0 <= b < 32 or a == b or
                    not game.board.free(game.mask, a) or
                    not game.board.free(game.mask, b) or faces[a] != faces[b]):
                raise ValueError("Invalid saved move")
            game.tap(a)
            game.tap(b)
    return serial, game, shaded


class Saves:
    """Persist deals, completed moves and shading. Ignore transient highlights."""
    def __init__(self, folder):
        self.folder = folder
        self.serial = 0
        self.last = None

    def path(self, slot):
        return self.folder + "/save" + str(slot) + ".json"

    def load(self):
        """Choose the newest valid file. A fresh install has neither slot."""
        self.serial = 0
        self.last = None
        best = None
        for slot in (0, 1):
            try:
                with open(self.path(slot)) as f:
                    serial, game, shaded = restore(json.load(f))
                if serial > self.serial:
                    self.serial = serial
                    best = game, shaded
            except OSError as exc:
                if exc.args[0] != 2:
                    print("Cannot read Mahjong save", exc)
            except (ValueError, TypeError, IndexError, KeyError):
                print("Ignoring damaged Mahjong save", slot)
        if best:
            self.last = self.key(*best)
        return best

    def key(self, game, shaded):
        # A new deal creates a new Board. Each committed move changes mask.
        return game.board, game.mask, shaded

    def save(self, game, shaded):
        """Write the next slot only when the persistent state changes.

        Advance the serial after closing and syncing the file. A failed
        write can then retry the same slot without damaging the older one.
        """
        key = self.key(game, shaded)
        if self.last == key:
            return
        serial = self.serial + 1
        data = [SAVE_VERSION, serial, NAMES[game.index], shaded, game.faces,
                game.solution, game.history]
        try:
            with open(self.path(serial % 2), "w") as f:
                f.write(json.dumps(data))
                if hasattr(os, "fsync"):
                    f.flush()
                    os.fsync(f.fileno())
            if hasattr(os, "sync") and not hasattr(os, "fsync"):
                os.sync()
        except OSError as exc:
            print("Could not save Mahjong move", exc)
            return
        self.serial = serial
        self.last = key
