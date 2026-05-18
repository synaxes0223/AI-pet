import argparse
import sys


def main() -> None:
    parser = argparse.ArgumentParser(prog="ai-pet", description="AI Pet — desktop controller")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("run", help="Start the WebSocket server (runtime mode)")

    setup = sub.add_parser("setup", help="Run setup pipeline for a pet")
    setup.add_argument("pet_name", help="Folder name under pets/ (e.g. buddy)")
    setup.add_argument(
        "--analyse-only", action="store_true",
        help="Only analyse new videos, skip clip generation"
    )

    upload = sub.add_parser("upload", help="Serve animation frames for ESP32 download")
    upload.add_argument("pet_name", help="Folder name under pets/ (e.g. buddy)")

    args = parser.parse_args()

    if args.command == "run":
        from server import start
        start()

    elif args.command == "setup":
        from generation.generator import run_analysis, run_generation
        print(f"[setup] Analysing videos for '{args.pet_name}'...")
        profile = run_analysis(args.pet_name)
        print(f"[setup] Profile updated: {profile.get('summary', '(no summary yet)')}")
        if not args.analyse_only:
            print("[setup] Generating animation clips (this may take a few minutes)...")
            run_generation(args.pet_name)
            print("[setup] Done. Run 'python main.py upload <pet_name>' to serve frames to ESP32.")

    elif args.command == "upload":
        import time
        from pathlib import Path
        from config import PETS_DIR, UPLOADER_PORT
        from generation.uploader import FrameUploader
        animations_dir = PETS_DIR / args.pet_name / "animations"
        if not animations_dir.exists():
            print(f"Error: {animations_dir} does not exist. Run setup first.", file=sys.stderr)
            sys.exit(1)
        uploader = FrameUploader(animations_dir, port=UPLOADER_PORT)
        url = uploader.start()
        print(f"[upload] Serving frames at {url}")
        print("[upload] Point your ESP32 to this address. Press Ctrl+C to stop.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            uploader.stop()
            print("[upload] Stopped.")


if __name__ == "__main__":
    main()
