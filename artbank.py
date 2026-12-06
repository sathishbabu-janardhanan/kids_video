"""Local illustration bank.

Curated, hand-picked scene illustrations live under ``assets/art/<story_id>/``:

    assets/art/kakkavum-anilum/00.png      <- scene 0 background/illustration
    assets/art/kakkavum-anilum/01.png
    ...
    assets/art/kakkavum-anilum/cover.png   <- thumbnail key art (characters, no text)

When real art exists the pipeline uses it instead of calling an image API or a
flat placeholder, and it skips the cardboard character overlay because the
characters are already drawn into each scene. That is what makes the finished
video look illustrated rather than assembled.
"""
from pathlib import Path

ART_DIR = Path(__file__).resolve().parent / "assets" / "art"
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")
COVER_NAMES = ("cover", "thumbnail", "key_art", "keyart")


def _first_existing(base, stem):
    for ext in IMAGE_EXTS:
        candidate = base / (stem + ext)
        if candidate.exists():
            return candidate
    return None


def scene_art(story_id, index):
    """Return a curated illustration for a scene, or None."""
    if not story_id:
        return None
    return _first_existing(ART_DIR / story_id, "%02d" % index)


def cover_art(story_id):
    """Return the curated thumbnail key art for a story, or None."""
    if not story_id:
        return None
    base = ART_DIR / story_id
    for name in COVER_NAMES:
        found = _first_existing(base, name)
        if found:
            return found
    return None


def ensure_scene(story_id, index):
    """Return the scene art, painting it from ``scenery`` if it is missing.

    Anything already in ``assets/art/<id>/`` always wins, so replacing a
    generated scene with real AI art is just a matter of dropping the file in.
    """
    existing = scene_art(story_id, index)
    if existing is not None:
        return existing
    if not story_id:
        return None
    import scenery
    output = ART_DIR / story_id / ("%02d.jpg" % index)
    return scenery.render(story_id, index, output)


def has_art(story_id):
    return bool(story_id) and scene_art(story_id, 0) is not None


def missing_scenes(story_id, count):
    """Indices that still need an illustration."""
    return [index for index in range(count) if scene_art(story_id, index) is None]
