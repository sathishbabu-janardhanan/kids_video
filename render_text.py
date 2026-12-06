"""Tamil text rendering for captions, thumbnails and Shorts.

All text goes through ffmpeg + libass because libass uses HarfBuzz, which does
correct complex-script shaping for Tamil (vowel signs, conjuncts, ligatures).
Pillow's default layout engine mangles Tamil, so it is never used for text.

The project ships its own Tamil font in ``assets/fonts`` and points libass at it
with ``fontsdir``. That means captions render identically on a Mac, on Linux CI,
and on a machine with no Tamil fonts installed at all.
"""
import os
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

FONTS_DIR = Path(__file__).resolve().parent / "assets" / "fonts"
TAMIL_FONT = "Noto Sans Tamil"

# Colours are ASS &HAABBGGRR: alpha, blue, green, red.
WHITE = "&H00FFFFFF"
CREAM = "&H00D8F0FF"
YELLOW = "&H0000E7FF"
DARK = "&H00202020"
BLACK_55 = "&H55000000"

_FFMPEG_CANDIDATES = [
    os.getenv("FFMPEG", "").strip(),
    "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg",
    shutil.which("ffmpeg") or "",
]


@lru_cache(maxsize=8)
def _ffmpeg_has_ass(binary):
    try:
        out = subprocess.run(
            [binary, "-hide_banner", "-filters"],
            capture_output=True, text=True, timeout=30,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return " ass " in out and " subtitles " in out


def find_ffmpeg():
    """Return a path to an ffmpeg build that can render ASS subtitles."""
    for candidate in _FFMPEG_CANDIDATES:
        if candidate and Path(candidate).exists() and _ffmpeg_has_ass(candidate):
            return candidate
    for candidate in _FFMPEG_CANDIDATES:
        if candidate and Path(candidate).exists():
            return candidate
    raise RuntimeError(
        "No ffmpeg found. Install a build with libass + freetype, e.g. "
        "`brew install ffmpeg-full`, or set the FFMPEG environment variable."
    )


def find_ffprobe():
    ffmpeg = Path(find_ffmpeg())
    probe = ffmpeg.with_name("ffprobe")
    if probe.exists():
        return str(probe)
    return shutil.which("ffprobe") or "ffprobe"


def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(
            "Command failed (%d): %s\n%s" % (result.returncode, " ".join(cmd), detail[-3000:])
        )
    return result


def duration(path):
    out = subprocess.check_output([
        find_ffprobe(), "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", str(path),
    ])
    return float(out)


def ass_time(seconds):
    minutes = int(seconds // 60)
    return "0:%02d:%05.2f" % (minutes, seconds - minutes * 60)


def _clean(text):
    """Make arbitrary text safe inside an ASS Dialogue line."""
    text = " ".join(str(text).split())
    return text.replace("{", "(").replace("}", ")")


def _inline_override(cue):
    """Build a {\\anX\\fsY\\c&HBBGGRR&} prefix from per-cue overrides."""
    parts = []
    if cue.get("alignment"):
        parts.append("\\an%d" % cue["alignment"])
    if cue.get("fontsize"):
        parts.append("\\fs%d" % cue["fontsize"])
    if cue.get("color"):
        # ASS colours are &HAABBGGRR; inline \\c uses &HBBGGRR&.
        parts.append("\\c&H%s&" % cue["color"][4:])
    if cue.get("bold"):
        parts.append("\\b1")
    return "{%s}" % "".join(parts) if parts else ""


def write_ass(cues, path, width, height, fontsize=64, margin_v=90,
              alignment=2, color=WHITE, outline=DARK, outline_width=5,
              box=False, wrap=True):
    """Write an .ass file.

    ``cues`` is a list of dicts with ``start``, ``end`` and ``text`` seconds.
    ``alignment`` follows the numpad layout: 2 = bottom-centre, 8 = top-centre,
    5 = middle-centre, 1 = bottom-left, 3 = bottom-right.
    """
    border_style = 3 if box else 1
    lines = [
        "[Script Info]",
        "ScriptType: 4",
        "PlayResX: %d" % width,
        "PlayResY: %d" % height,
        "WrapStyle: %d" % (0 if wrap else 2),
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: T,%s,%d,%s,%s,%s,%s,-1,0,%d,%d,2,%d,90,90,%d,1" % (
            TAMIL_FONT, fontsize, color, color, outline, outline,
            border_style, outline_width, alignment, margin_v,
        ),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Text",
    ]
    for cue in cues:
        text = _clean(cue["text"])
        text = "\\N".join(part.strip() for part in text.split("\\N"))
        lines.append("Dialogue: 0,%s,%s,T,%s%s" % (
            ass_time(cue["start"]), ass_time(cue["end"]),
            _inline_override(cue), text,
        ))
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def subtitle_filter(ass_path):
    """Build a subtitles filter string that uses the bundled Tamil font."""
    fontdir = str(FONTS_DIR).replace("'", "")
    ass = str(Path(ass_path).resolve()).replace("'", "")
    return "subtitles=filename='%s':fontsdir='%s'" % (ass, fontdir)


def burn_subtitles(input_path, ass_path, output_path, extra_filters=None):
    """Burn an ASS file onto a still image or a video."""
    chain = [subtitle_filter(ass_path)]
    if extra_filters:
        chain.append(extra_filters)
    run([
        find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(input_path),
        "-vf", ",".join(chain), "-frames:v", "1", str(output_path),
    ])


def text_image(text, output_path, size=(1280, 720), fontsize=72,
               color=WHITE, outline=DARK, outline_width=6, background=None,
               alignment=5, margin_v=0, box=False):
    """Render Tamil text to a PNG, optionally on a solid background colour."""
    width, height = size
    ass_path = Path(output_path).with_suffix(".ass")
    write_ass(
        [{"start": 0, "end": 60, "text": text}],
        ass_path, width, height, fontsize=fontsize, margin_v=margin_v,
        alignment=alignment, color=color, outline=outline,
        outline_width=outline_width, box=box,
    )
    if background:
        source = ["-f", "lavfi", "-i", "color=c=%s:s=%dx%d" % (background, width, height)]
    else:
        source = ["-f", "lavfi", "-i", "color=c=black@0.0:s=%dx%d,format=rgba" % (width, height)]
    run([
        find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
        *source, "-vf", subtitle_filter(ass_path),
        "-frames:v", "1", str(output_path),
    ])
    return output_path
