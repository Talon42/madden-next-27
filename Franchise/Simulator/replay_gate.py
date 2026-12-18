"""Pure rehearsal of the live decision gate; never sends input to Madden."""
from dataclasses import dataclass

ACTIONS = {"preseason": "sim_season", "regular": "sim_season", "playoffs": "sim_playoffs"}
KNOWN_PHASES = (*ACTIONS, "offseason", "training_camp")

@dataclass(frozen=True)
class Frame:
    year: int
    phase: str
    screen: str
    stage: int
    week: int
    progress: int
    stable: bool
    modal: str = ""
    schedule_ready: bool = False
    save_ready: bool = False

    def identity(self):
        return (self.year, self.phase, self.screen, self.stage, self.week, self.modal, self.progress)

class Gate:
    """One in-flight action; only validated native progress or verified archive clears it."""
    def __init__(self, verified_routes=None):
        self.routes = dict(verified_routes or {})
        self.pending = None
        self.count = 0
        self.armed = False
        self.paused = False
        self.issued = set()

    def arm(self, archived=0):
        if self.pending or not 0 <= archived <= 30:
            raise ValueError("Cannot arm at this checkpoint")
        self.count = archived
        self.armed = True
        self.paused = False

    def observe(self, frame):
        if not self.armed or self.paused or self.count == 30:
            return None
        if frame.year not in (max(self.count - 1, 0), self.count) or frame.phase not in KNOWN_PHASES:
            self.paused = True
            return None
        if frame.modal or not frame.stable:
            return None
        if self.pending:
            _, action = self.pending
            if action == "save" or frame.identity() == self.pending[0]:
                return None
            old = self.pending[0]
            if (frame.year, frame.phase, frame.stage, frame.week) == (old[0], old[1], old[3], old[4]):
                return None  # callbacks or UI changes alone do not prove a new decision is safe
            self.pending = None
        if frame.phase == "training_camp":
            # Camp is the new season's pre-opening state, not the annual save.
            # Only the native menu route is eligible; never bypass its decision.
            if not (self.count > 0 and frame.year == self.count and frame.stage == 10 and frame.week == 0):
                return None
            action = self.routes.get((frame.phase, frame.screen, frame.stage, "advance"))
            if action != "skip_training_camp":
                return None
        elif frame.year == self.count:
            if not (frame.phase == "preseason" and frame.week == 0 and frame.schedule_ready and frame.save_ready):
                return None
            action = self.routes.get((frame.phase, frame.screen, frame.stage, "save"))
            if action != "save":
                return None
        else:
            action = self.routes.get((frame.phase, frame.screen, frame.stage, "advance"))
            if frame.phase in ACTIONS and action != ACTIONS[frame.phase]:
                return None
            if frame.phase == "offseason" and action != "delegate_and_advance":
                return None
        identity = frame.identity()
        key = (frame.year, frame.phase, frame.stage, frame.week, frame.screen, action)
        if key in self.issued:
            self.paused = True
            return None
        self.issued.add(key)
        self.pending = (identity, action)
        return action

    def archived(self, year):
        if not self.pending or self.pending[1] != "save" or self.pending[0][0] != year or year != self.count:
            raise ValueError("Archive does not match outstanding save")
        self.count += 1
        self.pending = None

    def watchdog_expired(self):
        self.paused = True
