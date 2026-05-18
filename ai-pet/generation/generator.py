import json
from pathlib import Path
from config import PETS_DIR
from generation.video_analyser import analyse_video
from generation.profile_manager import load_profile, merge_analysis, save_profile
from generation.fal_client import generate_clip
from generation.frame_extractor import extract_frames
from generation.prompt_templates import build_prompt, PROMPTS


def run_analysis(pet_name: str) -> dict:
    """Analyse any new videos in pets/<pet>/videos/ and update profile.json."""
    pet_dir = PETS_DIR / pet_name
    videos_dir = pet_dir / "videos"
    analysis_dir = pet_dir / "analysis"
    analysis_dir.mkdir(parents=True, exist_ok=True)

    profile = load_profile(PETS_DIR, pet_name)
    already_analysed = profile["videos_analysed"]
    new_videos = sorted(videos_dir.glob("*.mp4"))[already_analysed:]

    for i, video_path in enumerate(new_videos):
        print(f"  Analysing {video_path.name}...")
        analysis = analyse_video(video_path)
        idx = already_analysed + i + 1
        (analysis_dir / f"analysis_{idx:03d}.json").write_text(
            json.dumps(analysis, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        profile = merge_analysis(profile, analysis)

    save_profile(PETS_DIR, pet_name, profile)
    return profile


def run_generation(pet_name: str) -> None:
    """Generate animation clips for all 8 states and extract frames."""
    pet_dir = PETS_DIR / pet_name
    photo_path = pet_dir / "photo.jpg"
    if not photo_path.exists():
        raise FileNotFoundError(f"Reference photo not found: {photo_path}")

    profile = load_profile(PETS_DIR, pet_name)
    from config import TFT_WIDTH, TFT_HEIGHT, ANIMATION_FPS

    for state in PROMPTS:
        prompt = build_prompt(state, profile)
        print(f"  Generating '{state}' clip...")
        video_url = generate_clip(photo_path, prompt)
        output_dir = pet_dir / "animations" / state
        count = extract_frames(video_url, output_dir, TFT_WIDTH, TFT_HEIGHT, ANIMATION_FPS)
        print(f"    → {count} frames saved to {output_dir}")
