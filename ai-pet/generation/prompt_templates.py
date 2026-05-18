STYLE_PREFIX = "cute animated pet, consistent character, loopable, soft lighting, "

PROMPTS: dict[str, str] = {
    "idle":      "resting calmly, slow breathing, gentle eye blink, subtle movement",
    "listening": "ears perked up, alert and attentive, head slightly tilted",
    "thinking":  "head tilted to side, thoughtful expression, eyes shifting",
    "talking":   "mouth moving as if speaking, engaged expression",
    "happy":     "tail wagging excitedly, bouncing, joyful expression, tongue out",
    "surprised": "eyes wide open, ears back, startled expression",
    "sleeping":  "eyes closed, slow breathing, fully relaxed, peaceful",
    "sad":       "drooping ears, downward gaze, slow movement, dejected",
}

def build_prompt(state: str, profile: dict) -> str:
    extras = profile.get("traits", []) + profile.get("mannerisms", [])
    suffix = (", " + ", ".join(extras)) if extras else ""
    return STYLE_PREFIX + PROMPTS[state] + suffix
