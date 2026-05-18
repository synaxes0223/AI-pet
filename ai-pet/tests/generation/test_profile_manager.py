import json
import pytest
from pathlib import Path
from generation.profile_manager import load_profile, merge_analysis, save_profile

def test_load_returns_default_when_no_file(tmp_path):
    profile = load_profile(tmp_path, "buddy")
    assert profile["pet_name"] == "buddy"
    assert profile["traits"] == []
    assert profile["videos_analysed"] == 0

def test_load_creates_pet_directory(tmp_path):
    load_profile(tmp_path, "buddy")
    assert (tmp_path / "buddy").is_dir()

def test_merge_adds_new_traits():
    profile = {"traits": ["calm"], "mannerisms": [], "triggers": [],
                "pet_type": "", "breed": "", "summary": "", "videos_analysed": 0}
    analysis = {"traits": ["playful", "calm"], "mannerisms": ["tilts head"],
                 "triggers": ["walk"], "pet_type": "dog", "breed": "Labrador",
                 "summary": "playful dog"}
    result = merge_analysis(profile, analysis)
    assert set(result["traits"]) == {"calm", "playful"}
    assert "tilts head" in result["mannerisms"]
    assert result["pet_type"] == "dog"
    assert result["videos_analysed"] == 1

def test_merge_deduplicates_traits():
    profile = {"traits": ["calm", "playful"], "mannerisms": [], "triggers": [],
                "pet_type": "", "breed": "", "summary": "", "videos_analysed": 1}
    analysis = {"traits": ["calm"], "mannerisms": [], "triggers": [],
                 "pet_type": "", "breed": "", "summary": ""}
    result = merge_analysis(profile, analysis)
    assert result["traits"].count("calm") == 1

def test_save_and_reload_roundtrip(tmp_path):
    profile = load_profile(tmp_path, "buddy")
    profile["traits"] = ["happy"]
    profile["summary"] = "test summary"
    save_profile(tmp_path, "buddy", profile)
    loaded = load_profile(tmp_path, "buddy")
    assert loaded["traits"] == ["happy"]
    assert loaded["summary"] == "test summary"

def test_save_writes_valid_json(tmp_path):
    profile = load_profile(tmp_path, "buddy")
    save_profile(tmp_path, "buddy", profile)
    raw = (tmp_path / "buddy" / "profile.json").read_text()
    parsed = json.loads(raw)
    assert parsed["pet_name"] == "buddy"
