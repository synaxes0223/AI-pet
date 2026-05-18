from generation.prompt_templates import build_prompt, PROMPTS, STYLE_PREFIX

def test_all_eight_states_have_prompts():
    for state in ("idle", "listening", "thinking", "talking", "happy", "surprised", "sleeping", "sad"):
        assert state in PROMPTS, f"Missing prompt for state: {state}"

def test_build_prompt_includes_style_prefix():
    profile = {"traits": [], "mannerisms": []}
    assert build_prompt("idle", profile).startswith(STYLE_PREFIX)

def test_build_prompt_includes_state_text():
    profile = {"traits": [], "mannerisms": []}
    prompt = build_prompt("happy", profile)
    assert "wagging" in prompt

def test_build_prompt_appends_profile_traits():
    profile = {"traits": ["energetic", "curious"], "mannerisms": ["tilts head"]}
    prompt = build_prompt("idle", profile)
    assert "energetic" in prompt
    assert "curious" in prompt
    assert "tilts head" in prompt

def test_build_prompt_with_empty_profile():
    profile = {"traits": [], "mannerisms": []}
    prompt = build_prompt("sleeping", profile)
    assert "sleeping" in prompt or "eyes closed" in prompt
