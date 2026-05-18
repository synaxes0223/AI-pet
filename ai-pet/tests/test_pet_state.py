import pytest
from pet_state import PetState, PetStateMachine

def test_initial_state_is_idle():
    sm = PetStateMachine()
    assert sm.state == PetState.IDLE

def test_valid_transition_idle_to_listening():
    sm = PetStateMachine()
    assert sm.transition(PetState.LISTENING) is True
    assert sm.state == PetState.LISTENING

def test_valid_transition_listening_to_thinking():
    sm = PetStateMachine()
    sm.force(PetState.LISTENING)
    assert sm.transition(PetState.THINKING) is True
    assert sm.state == PetState.THINKING

def test_invalid_transition_returns_false_and_keeps_state():
    sm = PetStateMachine()
    assert sm.transition(PetState.TALKING) is False
    assert sm.state == PetState.IDLE

def test_force_sets_any_state_regardless_of_transitions():
    sm = PetStateMachine()
    sm.force(PetState.TALKING)
    assert sm.state == PetState.TALKING

def test_all_states_exist():
    for name in ("idle", "listening", "thinking", "talking", "happy", "surprised", "sleeping", "sad"):
        assert PetState(name) is not None
