"""
folder_organizer.py — Clean up a messy Downloads folder in one command.

WHAT IT DOES
    Moves every file into a sub-folder by type: Images, Videos, Documents, Code...
    It is SAFE by default: without --apply it only PRINTS what it would do.

RUN IT
    python scripts/folder_organizer.py ~/Downloads            # preview only
    python scripts/folder_organizer.py ~/Downloads --apply    # actually move files
"""
from __future__ import annotations

import argparse
import shutil  # shutil.move() moves files across folders and drives
from pathlib import Path

# Category name -> the file extensions that belong to it.
CATEGORIES: dict[str, set[str]] = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".heic"},
    "Videos": {".mp4", ".mov", ".mkv", ".webm", ".avi"},
    "Audio": {".mp3", ".wav", ".m4a", ".aac"},
    "Documents": {".pdf", ".docx", ".doc", ".txt", ".md", ".pptx", ".xlsx", ".csv"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Code": {".py", ".js", ".ts", ".dart", ".html", ".css", ".json", ".java", ".cs"},
    "Installers": {".exe", ".msi", ".dmg", ".apk", ".deb"},
}


def category_for(path: Path) -> str:
    """Return the folder name a file should go to, or 'Other'."""
    ext = path.suffix.lower()
    for name, extensions in CATEGORIES.items():
        if ext in extensions:
            return name
    return "Other"


def unique_destination(dest: Path) -> Path:
    """If 'photo.jpg' already exists, return 'photo (1).jpg', 'photo (2).jpg'..."""
    if not dest.exists():
        return dest
    counter = 1
    while True:
        candidate = dest.with_name(f"{dest.stem} ({counter}){dest.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def plan_moves(folder: Path) -> list[tuple[Path, Path]]:
    """Work out every (from, to) move WITHOUT touching anything."""
    moves = []
    for item in sorted(folder.iterdir()):
        # Skip folders and hidden files like .DS_Store.
        if item.is_dir() or item.name.startswith("."):
            continue
        target = folder / category_for(item) / item.name
        moves.append((item, target))
    return moves


def main() -> None:
    parser = argparse.ArgumentParser(description="Sort files into folders by type.")
    parser.add_argument("folder", help="folder to organise, e.g. ~/Downloads")
    parser.add_argument("--apply", action="store_true", help="really move files (default: preview)")
    args = parser.parse_args()

    # expanduser() turns "~" into your home folder path.
    folder = Path(args.folder).expanduser()
    moves = plan_moves(folder)

    for src, dest in moves:
        if args.apply:
            dest.parent.mkdir(exist_ok=True)
            final = unique_destination(dest)
            shutil.move(str(src), str(final))
            print(f"moved   {src.name} -> {final.parent.name}/")
        else:
            print(f"preview {src.name} -> {dest.parent.name}/")

    if not args.apply:
        print(f"\n{len(moves)} file(s) would move. Run again with --apply to do it.")


if __name__ == "__main__":
    main()
