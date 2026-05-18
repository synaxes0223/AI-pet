import json
from datetime import date
from pathlib import Path
from typing import Any


def _default_profile(pet_name: str) -> dict[str, Any]:
    return {
        "pet_name": pet_name,
        "pet_type": "",
        "breed": "",
        "traits": [],
        "mannerisms": [],
        "triggers": [],
        "summary": "",
        "videos_analysed": 0,
        "last_updated": "",
    }


def load_profile(pets_dir: Path, pet_name: str) -> dict[str, Any]:
    pet_dir = pets_dir / pet_name
    pet_dir.mkdir(parents=True, exist_ok=True)
    path = pet_dir / "profile.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return _default_profile(pet_name)


def merge_analysis(profile: dict[str, Any], analysis: dict[str, Any]) -> dict[str, Any]:
    for key in ("traits", "mannerisms", "triggers"):
        merged = sorted(set(profile.get(key, [])) | set(analysis.get(key, [])))
        profile[key] = merged
    for key in ("pet_type", "breed", "summary"):
        if analysis.get(key):
            profile[key] = analysis[key]
    profile["videos_analysed"] = profile.get("videos_analysed", 0) + 1
    profile["last_updated"] = str(date.today())
    return profile


def save_profile(pets_dir: Path, pet_name: str, profile: dict[str, Any]) -> None:
    path = pets_dir / pet_name / "profile.json"
    path.write_text(json.dumps(profile, indent=2, ensure_ascii=False), encoding="utf-8")
