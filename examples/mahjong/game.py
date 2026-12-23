"""Mahjong solitaire rules and deal generation, shared by Python and MicroPython."""
import random

# Coordinates in half-grid steps. Each tile spans two steps on both axes.
BASE = tuple((2*x, 2*y, 0) for y in range(4) for x in range(6))


def layout(rows, summit=()):
    """Append the raised tiles in paint order.

    Each row gives a half-step y and a sequence of whole column numbers.
    For example, (1, (2, 3)) straddles base rows 0 and 1 in columns 2 and 3.
    Summit coordinates are already in half-steps on both axes, allowing
    a tile to rest across the seam between columns as well as rows.
    """
    middle = tuple((2*x, y, 1) for y, columns in rows for x in columns)
    return BASE + middle + tuple((x, y, 2) for x, y in summit)


NAMES = ("Diamond", "Bridges", "Staircase", "The Temple", "Twin Peaks", "Lantern")
LAYOUTS = (
    layout(((1, (2, 3)), (3, (1, 2, 3, 4)), (5, (2, 3)))),  # diamond
    layout(((1, (1, 2, 3, 4)), (5, (1, 2, 3, 4)))),          # bridges
    layout(((1, (0, 1, 2)), (3, (2, 3)), (5, (3, 4, 5)))),  # staircase
    layout(((1, (2, 3)), (3, (1, 2, 3, 4))), ((4, 2), (6, 2))),
    layout(((1, (1, 4)), (3, (1, 4)), (5, (1, 4))), ((2, 2), (8, 4))),
    layout(((1, (2, 3)), (3, (2, 3)), (5, (2, 3))), ((5, 2), (5, 4))),
)


def shuffle(items):
    """Shuffle in place with Fisher-Yates using only random.randrange."""
    for i in range(len(items)-1, 0, -1):
        j = random.randrange(i+1)
        items[i], items[j] = items[j], items[i]


class Board:
    """Precompute the blockers for each position once per layout.

    Position i always owns bit 1 << i. A set bit in the live mask means
    that tile is still on the table. For example, mask 0b101 leaves tiles
    0 and 2. Intersecting a blocker mask with it ignores removed tiles.
    """
    def __init__(self, positions):
        self.positions = positions
        self.full = (1 << len(positions)) - 1
        self.above = []
        self.left = []
        self.right = []
        for x, y, z in positions:
            above = left = right = 0
            for j, (u, v, w) in enumerate(positions):
                # Two steps apart vertically means the tiles share no height.
                # One step apart still counts, even with only half an overlap.
                if abs(v-y) >= 2:
                    continue
                if w > z and abs(u-x) < 2:
                    above |= 1 << j
                if w == z and u == x-2:
                    left |= 1 << j
                if w == z and u == x+2:
                    right |= 1 << j
            self.above.append(above)
            self.left.append(left)
            self.right.append(right)

    def free(self, mask, i):
        """A present tile needs a clear top and at least one open side."""
        return bool(mask & (1 << i)) and not (mask & self.above[i]) and (
            not (mask & self.left[i]) or not (mask & self.right[i]))

    def available(self, mask):
        """Return free position indices in layout order."""
        return [i for i in range(len(self.positions)) if self.free(mask, i)]

    def path(self):
        """Find a sequence of removable pairs before assigning any artwork.

        steps holds the tentative route. choices[k] holds untried pairs
        after k removals. On a dead end, restore the last pair and resume
        its parent's list. Keeping that list prevents retrying failed moves.
        """
        # Iterative depth-first search keeps MicroPython's call stack small.
        mask = self.full
        steps = []
        choices = []
        while mask:
            if len(choices) == len(steps):
                free = self.available(mask)
                shuffle(free)
                # Pair each position with earlier ones only, so (a, b)
                # and (b, a) never appear as separate branches.
                choices.append([(a, b) for k, a in enumerate(free) for b in free[:k]])
            if choices[-1]:
                a, b = choices[-1].pop()
                steps.append((a, b))
                # Both bits are set because both positions were free.
                # XOR clears them here. OR restores them on backtracking.
                mask ^= (1 << a) | (1 << b)
            else:
                choices.pop()
                if not steps:
                    raise ValueError("Layout cannot be cleared")
                a, b = steps.pop()
                mask |= (1 << a) | (1 << b)
        return steps


class Game:
    """Manage one deal, its live tiles and the player's move history."""
    def __init__(self, index=0, deal=None):
        self.index = index
        self.board = Board(LAYOUTS[index])
        if deal is not None:
            # Saved deals retain their exact solution, independent of the RNG.
            self.faces, self.solution = deal
            self.restart()
            return
        self.solution = self.board.path()
        # Assign one picture per step. Playing the recorded steps now
        # guarantees a match at every turn. Two steps per picture give
        # four copies, so players can also pair tiles across steps.
        pairs = list(range(8)) * 2
        shuffle(pairs)
        self.faces = [0] * 32
        for (a, b), symbol in zip(self.solution, pairs):
            self.faces[a] = self.faces[b] = symbol
        self.restart()

    def restart(self):
        """Restore all positions while keeping the layout and pictures."""
        self.mask = self.board.full
        self.history = []
        self.selected = None
        self.hint = ()

    def match(self):
        """Return a legal pair or (). A hint looks only at the current move."""
        free = self.board.available(self.mask)
        # Prefer the generated solution when its next pair is available.
        for a, b in self.solution:
            if a in free and b in free:
                return (a, b)
        # A player can split a planned pair. Look for any two remaining
        # copies of the same symbol before declaring the board stuck.
        seen = {}
        for i in free:
            face = self.faces[i]
            if face in seen:
                return (seen[face], i)
            seen[face] = i
        return ()

    def tap(self, i):
        """Ignore blocked tiles, toggle a selection or remove a matching pair."""
        if not self.board.free(self.mask, i):
            return
        self.hint = ()
        a = self.selected
        if a == i:
            self.selected = None
        elif a is None or self.faces[i] != self.faces[a]:
            self.selected = i
        else:
            self.mask ^= (1 << a) | (1 << i)
            # Faces never move, so Undo only needs the two indices.
            self.history.append((a, i))
            self.selected = None

    def control(self, name):
        """Apply a named button action and clear the previous highlight."""
        self.selected = None
        self.hint = ()
        if name == "Undo" and self.history:
            a, b = self.history.pop()
            self.mask |= (1 << a) | (1 << b)
        elif name == "Hint":
            self.hint = self.match()
        elif name == "Restart":
            self.restart()
        elif name == "New Deal":
            self.__init__((self.index+1) % len(LAYOUTS))

    def status(self):
        """Distinguish an empty board from a nonempty board with no match."""
        if not self.mask:
            return "Cleared!"
        if not self.match():
            return "No moves"
        return "pairs left"
