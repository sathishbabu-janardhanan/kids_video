"""Thumbnails and vertical Shorts.

Kids channels live or die on the thumbnail and on Shorts. This module renders
both from the exact same assets the main video already produces:

* ``make_thumbnail`` - a 1280x720 thumbnail with one big Tamil word, the story
  title, a colour-graded scene and a dark bottom band so the text always reads.
* ``build_short`` - a 1080x1920 vertical cut of the first ~40 seconds with
  cinematic blurred fill, huge Tamil captions, a hook banner and a CTA end card.

Both use render_text/libass, so Tamil shaping is always correct.
"""
from pathlib import Path

import render_text as rt

VERTICAL_W, VERTICAL_H = 1080, 1920
THUMB_W, THUMB_H = 1280, 720
FPS = 25


def make_thumbnail(background, output, big_text, small_text="",
                   badge="TAMIL KIDS STORY"):
    """Render a YouTube thumbnail (1280x720)."""
    background = Path(background)
    output = Path(output)
    ass_path = output.with_suffix(".ass")
    cues = []
    if small_text:
        cues.append({
            "start": 0, "end": 60, "text": small_text,
            "alignment": 8, "fontsize": 46, "color": rt.CREAM,
        })
    cues.append({
        "start": 0, "end": 60, "text": big_text,
        "alignment": 1, "fontsize": 124, "color": rt.YELLOW, "bold": True,
    })
    cues.append({
        "start": 0, "end": 60, "text": badge,
        "alignment": 9, "fontsize": 32, "color": rt.WHITE,
    })
    rt.write_ass(cues, ass_path, THUMB_W, THUMB_H, fontsize=80,
                 margin_v=64, outline_width=9, outline=rt.DARK)

    grade = (
        "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,"
        "eq=contrast=1.12:saturation=1.18:brightness=0.02,"
        "drawbox=x=0:y=ih*0.52:w=iw:h=ih*0.48:color=black@0.55:t=fill,"
        "drawbox=x=0:y=0:w=iw:h=ih*0.30:color=black@0.35:t=fill"
        % (THUMB_W, THUMB_H, THUMB_W, THUMB_H)
    )
    rt.run([
        rt.find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(background), "-vf",
        "%s,%s,format=yuv420p" % (grade, rt.subtitle_filter(ass_path)),
        "-frames:v", "1", str(output),
    ])
    return output


def _vertical_filter(ass_path, character=None):
    chain = (
        "[0:v]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,"
        "boxblur=24:2,eq=brightness=-0.08[bg];"
        "[0:v]scale=%d:%d:force_original_aspect_ratio=decrease[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2[base];"
        % (VERTICAL_W, VERTICAL_H, VERTICAL_W, VERTICAL_H, VERTICAL_W, VERTICAL_H)
    )
    if character:
        chain += (
            "[1:v]scale=-2:520[ch];"
            "[base][ch]overlay=x=W-w-40:y=H-h-430:shortest=1[withch];"
        )
        last = "withch"
    else:
        last = "base"
    chain += "[%s]%s,format=yuv420p[out]" % (last, rt.subtitle_filter(ass_path))
    return chain


def make_vertical_clip(image, audio, text, output, character=None):
    """One 9:16 clip with a big bottom caption."""
    output = Path(output)
    seconds = rt.duration(audio) + 0.7
    ass_path = output.with_suffix(".ass")
    rt.write_ass(
        [{"start": 0, "end": seconds, "text": text}],
        ass_path, VERTICAL_W, VERTICAL_H, fontsize=76, margin_v=300,
        alignment=2, outline_width=7,
    )
    inputs = ["-loop", "1", "-i", str(image)]
    if character:
        inputs += ["-loop", "1", "-i", str(character)]
    rt.run([
        rt.find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
        *inputs,
        "-filter_complex", _vertical_filter(ass_path, character),
        "-map", "[out]", "-map", "0:a?",
        "-af", "apad", "-t", "%.2f" % seconds,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-r", str(FPS),
        str(output),
    ])
    return output


def _overlay_banner(short_path, story, output):
    """Add the 0-2s hook banner and the closing CTA on top of the Short."""
    seconds = rt.duration(short_path)
    ass_path = Path(output).with_suffix(".ass")
    hook_end = min(3.5, seconds)
    cta_start = max(0.0, seconds - 4.0)
    cues = [
        {"start": 0.0, "end": hook_end, "text": story["shorts_hook"],
         "alignment": 8, "fontsize": 62, "color": rt.YELLOW, "bold": True},
        {"start": cta_start, "end": seconds,
         "text": "முழுக் கதை - சேனலில் பாருங்கள்!",
         "alignment": 5, "fontsize": 66, "color": rt.WHITE, "bold": True},
    ]
    rt.write_ass(cues, ass_path, VERTICAL_W, VERTICAL_H, fontsize=60,
                 margin_v=170, outline_width=8)
    rt.run([
        rt.find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(short_path),
        "-vf", rt.subtitle_filter(ass_path),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
        "-c:a", "copy", str(output),
    ])
    return output


def build_short(outdir, story, scene_files, character=None, max_seconds=40):
    """Build a vertical Short from the first scenes of the story.

    ``scene_files`` is a list of dicts with ``index``, ``image``, ``audio``
    and ``tamil`` keys - the same assets the main video already rendered.
    """
    outdir = Path(outdir)
    clips = []
    total = 0.0
    for scene in scene_files:
        clip = outdir / ("short_%02d.mp4" % scene["index"])
        make_vertical_clip(scene["image"], scene["audio"], scene["tamil"],
                           clip, character)
        clips.append(clip)
        total += rt.duration(clip)
        if total >= max_seconds:
            break
    listing = outdir / "short_clips.txt"
    listing.write_text("".join("file '%s'\n" % c.name for c in clips))
    joined = outdir / "short_joined.mp4"
    rt.run([
        rt.find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", str(listing),
        "-c", "copy", str(joined),
    ])
    final = outdir / "short.mp4"
    _overlay_banner(joined, story, final)
    return final
