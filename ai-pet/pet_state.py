from enum import Enum

class PetState(str, Enum):
    IDLE      = "idle"
    LISTENING = "listening"
    THINKING  = "thinking"
    TALKING   = "talking"
    HAPPY     = "happy"
    SURPRISED = "surprised"
    SLEEPING  = "sleeping"
    SAD       = "sad"

_TRANSITIONS: dict[PetState, list[PetState]] = {
    PetState.IDLE:      [PetState.LISTENING, PetState.SLEEPING],
    PetState.LISTENING: [PetState.THINKING, PetState.IDLE],
    PetState.THINKING:  [PetState.TALKING, PetState.IDLE],
    PetState.TALKING:   [PetState.IDLE, PetState.HAPPY, PetState.SAD, PetState.SURPRISED],
    PetState.HAPPY:     [PetState.IDLE],
    PetState.SURPRISED: [PetState.IDLE],
    PetState.SLEEPING:  [PetState.IDLE],
    PetState.SAD:       [PetState.IDLE],
}

class PetStateMachine:
    def __init__(self) -> None:
        self._state = PetState.IDLE

    @property
    def state(self) -> PetState:
        return self._state

    def transition(self, new_state: PetState) -> bool:
        if new_state in _TRANSITIONS.get(self._state, []):
            self._state = new_state
            return True
        return False

    def force(self, new_state: PetState) -> None:
        self._state = new_state
