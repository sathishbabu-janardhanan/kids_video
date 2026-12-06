"""Tamil kids story/rhyme pipeline.

script -> voice -> pictures -> captioned 16:9 video -> viral kit (thumbnail,
Shorts, titles, tags, description) -> optional YouTube upload.

Scripts come from Gemini when a key is available, or from the curated ORIGINAL
story bank in ``stories.py`` when it is not. Every finished run writes a ready
"viral upload kit" so a human only has to review and publish.
"""
import argparse
import asyncio
import base64
import json
import os
import random
import sys
import time
from pathlib import Path

import requests

import artbank
import artwork
import render_text as rt
import stories
import viral

W, H, FPS = 1920, 1080, 25
GEMINI_MODEL = os.getenv("GEMINI_MODEL") or "gemini-2.5-flash"
VOICES = {"story": "ta-IN-PallaviNeural", "rhyme": "ta-IN-PallaviNeural"}
STYLE = (
    "bright cinematic 2D children's storybook background, no characters, no people, "
    "no text, no letters, rounded shapes, warm rural Tamil Nadu atmosphere. "
)

PROMPT = """You write original Tamil video content for children aged 2-7.
Type: {kind}. Theme: {topic}.
Create a distinct, original story or rhyme; do not copy or closely imitate named literature, websites, PDFs, songs, films, or existing channel characters.
Viral structure you must follow:
- Scene 1 opens with a question or surprise that makes a child say "then what?".
- Plant a tiny problem in scenes 2-3, make it worse around the middle, then resolve it kindly.
- Use repetition and sound words ("திப் திப்", "வூஷ்") so children can join in.
- End on one short, memorable final line that repeats the moral.
Rules: gentle conflict solved kindly, simple spoken Tamil in Tamil script, no fear or violence, no brand names.
Do not reuse these earlier titles: {used}.
Return JSON only:
{{"title": "Tamil title | English title", "title_ta": "Tamil title only",
 "moral": "one Tamil sentence", "hook": "curiosity hook in Tamil, under 60 characters",
 "thumbnail_text": "2-3 Tamil words for a thumbnail",
 "shorts_hook": "one Tamil question that opens a Short",
 "description": "Hook-focused viral description in Tamil and English",
 "tags": ["short Tamil SEO tags"], "characters": "fixed English visual description of every main character",
 "scenes": [{{"tamil": "narration, 1-2 short sentences, 4-8 seconds", "image": "one English background description without characters or text", "action": "walk|wave|look|dance|float|rest"}}]}}
Write {n} scenes. Keep total narration suitable for a 60-90 second video. Use 1-3 simple repeated ideas instead of too many names."""


def retry(fn, tries=3):
    for i in range(tries):
        try:
            return fn()
        except requests.HTTPError as error:
            status = error.response.status_code if error.response is not None else None
            if status is not None and 400 <= status < 500 and status != 429:
                raise
            if i == tries - 1:
                raise
            time.sleep(10 * (i + 1))
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(10 * (i + 1))


def raise_api_error(response, provider):
    try:
        payload = response.json()
    except ValueError:
        payload = None

    message = ""
    status = ""
    details = ""
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict):
            message = str(error.get("message") or "")
            status = str(error.get("status") or "")
            details = " ".join(
                str(item.get("reason") or "") for item in error.get("details", [])
                if isinstance(item, dict)
            ).strip()

        errors = payload.get("errors")
        if isinstance(errors, list):
            cloudflare_errors = [
                str(item.get("message") or item.get("code") or "")
                for item in errors if isinstance(item, dict)
            ]
            message = "; ".join(part for part in (message, *cloudflare_errors) if part)

    if not message:
        message = response.text[:1000] or "No response details returned"
    message = "; ".join(part for part in (status, details, message) if part)
    raise requests.HTTPError(
        "%s API returned HTTP %s: %s" % (provider, response.status_code, message),
        response=response,
    )


def history():
    path = Path("history.json")
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def pick_topic():
    lines = [line.strip() for line in Path("topics.txt").read_text(encoding="utf-8").splitlines()]
    lines = [line for line in lines if line and not line.startswith("#")]
    done = {entry["topic"] for entry in history()}
    fresh = [line for line in lines if line.split("|", 1)[1].strip() not in done]
    if not fresh:
        sys.exit("All topics used. Add new ones to topics.txt.")
    kind, topic = (part.strip() for part in random.choice(fresh).split("|", 1))
    return kind, topic


def normalise_script(data, kind):
    """Fill in the viral fields if a script (e.g. an old one) lacks them."""
    title = data.get("title", "Tamil Kids Story")
    data.setdefault("kind", kind)
    data.setdefault("title_ta", title.split("|")[0].strip())
    data.setdefault("moral", "")
    data.setdefault("hook", data["title_ta"])
    data.setdefault("thumbnail_text", data["title_ta"].split()[0] if data["title_ta"] else "கதை")
    data.setdefault("shorts_hook", data.get("hook", data["title_ta"]))
    data.setdefault("characters", "")
    return data


def write_script(kind, topic):
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Add it as an environment variable, or run "
            "`python pipeline.py --story <id>` to use the built-in original story bank."
        )
    used = ", ".join(entry["title"] for entry in history()[-30:]) or "none"
    prompt = PROMPT.format(kind=kind, topic=topic, used=used, n=10 if kind == "story" else 8)

    def call():
        response = requests.post(
            "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % GEMINI_MODEL,
            headers={"x-goog-api-key": api_key},
            json={"contents": [{"parts": [{"text": prompt}]}],
                  "generationConfig": {"responseMimeType": "application/json"}},
            timeout=180,
        )
        if not response.ok:
            raise_api_error(response, "Gemini")
        candidates = response.json().get("candidates", [])
        if not candidates:
            raise ValueError("Gemini returned no candidate; check the prompt and API response.")
        data = json.loads(candidates[0]["content"]["parts"][0]["text"])
        if not isinstance(data, dict) or not data.get("title") or not data.get("description"):
            raise ValueError("Generated script must include a title and description.")
        if not isinstance(data.get("tags"), list) or not isinstance(data.get("scenes"), list):
            raise ValueError("Generated script must include tags and scenes arrays.")
        if len(data["scenes"]) < 4:
            raise ValueError("Generated script must include at least four scenes.")
        if not all(scene.get("tamil") and scene.get("image") for scene in data["scenes"]):
            raise ValueError("Every scene must include Tamil narration and an image description.")
        return normalise_script(data, kind)

    return retry(call)


def make_image(prompt, path, seed):
    def call():
        response = requests.post(
            "https://api.cloudflare.com/client/v4/accounts/%s"
            "/ai/run/@cf/black-forest-labs/flux-1-schnell" % os.environ["CF_ACCOUNT_ID"],
            headers={"Authorization": "Bearer %s" % os.environ["CF_API_TOKEN"]},
            json={"prompt": prompt[:2048], "steps": 4}, timeout=180,
        )
        if not response.ok:
            raise_api_error(response, "Cloudflare Workers AI")
        path.write_bytes(base64.b64decode(response.json()["result"]["image"]))

    retry(call)


def make_voice(text, voice, path, rate):
    import edge_tts
    retry(lambda: asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(str(path))))


def make_clip(image, audio, text, out, index, character=None, action="walk"):
    """One 16:9 scene clip with a burnt-in Tamil caption."""
    seconds = rt.duration(audio) + 0.8
    sub = Path(out).with_suffix(".ass")
    rt.write_ass(
        [{"start": 0, "end": seconds, "text": text}],
        sub, W, H, fontsize=60, margin_v=72, outline_width=5,
    )
    frames = int(seconds * FPS) + 1
    bob = "10*sin(2*t)" if action in ("walk", "dance", "float") else "4*sin(t)"
    graph = (
        "[0:v]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,"
        "eq=contrast=1.05:saturation=1.08,"
        "zoompan=z='1.03':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        ":d=%d:s=%dx%d:fps=%d[bg]"
        % (W, H, W, H, frames, W, H, FPS)
    )
    inputs = ["-i", str(image)]
    if character:
        graph += (
            ";[1:v]scale=-2:380[ch];"
            "[bg][ch]overlay=x=70:y='H-h-30+%s':shortest=1[withch]" % bob
        )
        inputs += ["-loop", "1", "-i", str(character)]
        last = "withch"
    else:
        last = "bg"
    graph += ";[%s]%s,format=yuv420p[out]" % (last, rt.subtitle_filter(sub))
    rt.run([
        rt.find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
        *inputs,
        "-filter_complex", graph, "-map", "[out]",
        "-af", "apad", "-t", "%.2f" % seconds,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-r", str(FPS), str(out),
    ])
    return seconds


def make_placeholder_image(path, index=0):
    """A pleasant flat-illustration scene for keyless runs (no text, no people)."""
    from PIL import Image, ImageDraw

    palettes = [
        ((255, 214, 140), (255, 170, 120), (126, 200, 160), (70, 150, 110)),
        ((176, 224, 255), (140, 196, 255), (150, 210, 150), (90, 160, 110)),
        ((255, 196, 196), (255, 158, 158), (150, 200, 140), (100, 150, 100)),
        ((214, 196, 255), (186, 160, 255), (160, 200, 170), (100, 150, 120)),
    ]
    top, bottom, hill, hill_dark = palettes[index % len(palettes)]
    size = 1024
    image = Image.new("RGB", (size, size), top)
    draw = ImageDraw.Draw(image)
    for y in range(size):
        ratio = y / float(size)
        colour = tuple(int(top[c] + (bottom[c] - top[c]) * ratio) for c in range(3))
        draw.line([(0, y), (size, y)], fill=colour)
    draw.ellipse((700, 90, 900, 290), fill=(255, 245, 190, 255))
    draw.ellipse((120, 160, 300, 220), fill=(255, 255, 255))
    draw.ellipse((220, 140, 340, 220), fill=(255, 255, 255))
    draw.polygon([(0, 720), (320, 520), (640, 720)], fill=hill_dark)
    draw.polygon([(520, 760), (860, 500), (1200, 760)], fill=hill)
    draw.rectangle((0, 720, size, size), fill=hill_dark)
    draw.rectangle((820, 520, 860, 780), fill=(120, 84, 60))
    draw.ellipse((740, 420, 940, 560), fill=hill)
    image.save(path)


def make_placeholder_voice(path, seconds=2.4):
    rt.run([
        rt.find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=%.2f" % seconds,
        "-af", "volume=0.05", str(path),
    ])


def make_character_image(path):
    from PIL import Image, ImageDraw

    image = Image.new("RGBA", (700, 900), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((140, 800, 560, 850), fill=(0, 0, 0, 55))

    skin = (242, 194, 150, 255)
    hair = (55, 45, 43, 255)
    outfit = (244, 119, 72, 255)
    saffron = (255, 193, 77, 255)

    draw.rounded_rectangle((240, 620, 325, 820), radius=38, fill=(43, 55, 69, 255))
    draw.rounded_rectangle((375, 620, 460, 820), radius=38, fill=(43, 55, 69, 255))
    draw.rounded_rectangle((155, 430, 545, 690), radius=100, fill=outfit)
    draw.polygon([(350, 430), (350, 690), (420, 690), (385, 440)], fill=saffron)

    draw.rounded_rectangle((125, 455, 220, 640), radius=46, fill=skin)
    draw.rounded_rectangle((480, 455, 575, 640), radius=46, fill=skin)
    draw.ellipse((178, 395, 235, 452), fill=skin)
    draw.ellipse((465, 395, 522, 452), fill=skin)

    draw.ellipse((170, 75, 530, 440), fill=hair)
    draw.ellipse((210, 105, 490, 420), fill=skin)
    draw.pieslice((190, 70, 510, 280), 185, 355, fill=hair)
    draw.ellipse((168, 115, 235, 205), fill=hair)
    draw.ellipse((465, 115, 532, 205), fill=hair)

    draw.ellipse((280, 225, 310, 255), fill=(48, 48, 48, 255))
    draw.ellipse((390, 225, 420, 255), fill=(48, 48, 48, 255))
    draw.ellipse((286, 231, 296, 241), fill=(255, 255, 255, 255))
    draw.ellipse((396, 231, 406, 241), fill=(255, 255, 255, 255))
    draw.arc((280, 290, 420, 355), 15, 165, fill=(150, 58, 58, 255), width=10)

    draw.ellipse((240, 65, 460, 155), fill=(128, 88, 78, 255))
    draw.polygon([(240, 110), (350, 35), (460, 110), (420, 145), (280, 145)], fill=hair)

    image.save(path)


def clock(seconds):
    return "%d:%02d" % (int(seconds // 60), int(seconds % 60))


def short_label(text, words=5):
    parts = text.replace('"', "").split()
    return " ".join(parts[:words])


def build(data, kind, outdir, offline=False, want_short=True):
    """Render all scenes, the thumbnail and the Short. Returns a result dict."""
    outdir = Path(outdir)
    seed = random.randint(1, 10 ** 6)
    story_id = data.get("id")
    character = outdir / "character.png"
    make_character_image(character)

    clips, scene_files, durations = [], [], []
    for index, scene in enumerate(data["scenes"]):
        audio = outdir / ("%02d.mp3" % index)
        clip = outdir / ("%02d.mp4" % index)
        curated = artbank.scene_art(story_id, index)
        if curated is not None:
            image = curated
        else:
            image = outdir / ("%02d.jpg" % index)
            if offline:
                make_placeholder_image(image, index)
            else:
                make_image(STYLE + scene["image"], image, seed)
        if curated is not None or not offline:
            make_voice(scene["tamil"], VOICES.get(kind, VOICES["story"]), audio,
                       "-10%" if kind == "story" else "+0%")
        else:
            try:
                make_voice(scene["tamil"], VOICES.get(kind, VOICES["story"]), audio,
                           "-10%" if kind == "story" else "+0%")
            except Exception:
                make_placeholder_voice(audio)
        overlay = None if curated is not None else character
        seconds = make_clip(image, audio, scene["tamil"], clip, index, overlay,
                            scene.get("action", "walk"))
        clips.append(clip)
        durations.append(seconds)
        scene_files.append({"index": index, "image": image, "audio": audio,
                            "tamil": scene["tamil"]})

    listing = outdir / "clips.txt"
    listing.write_text("".join("file '%s'\n" % clip.name for clip in clips))
    final = outdir / "final.mp4"
    rt.run([
        rt.find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(final),
    ])

    thumb_source = artbank.cover_art(story_id) or scene_files[min(1, len(scene_files) - 1)]["image"]
    thumbnail = artwork.make_thumbnail(
        thumb_source, outdir / "thumbnail.jpg",
        data.get("thumbnail_text", data.get("title_ta", "கதை")),
        data.get("title_ta", ""),
    )
    short = None
    if want_short:
        try:
            short = artwork.build_short(outdir, data, scene_files, character)
        except Exception as error:  # never lose the main video over a Short
            print("Short generation skipped:", error)
    return {"video": final, "thumbnail": thumbnail, "short": short,
            "durations": durations, "scene_files": scene_files}


def write_viral_kit(outdir, story, durations):
    chapters, elapsed = [], 0.0
    for index, seconds in enumerate(durations):
        chapters.append((clock(elapsed), short_label(story["scenes"][index]["tamil"])))
        elapsed += seconds
    pack = viral.build_pack(story, chapters)
    metadata = viral.youtube_metadata(story, pack, chapters)
    Path(outdir).joinpath("viral_kit.md").write_text(
        viral.render_markdown(story, pack), encoding="utf-8")
    Path(outdir).joinpath("upload.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return pack


def upload(video, pack, thumbnail):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build as api
    from googleapiclient.http import MediaFileUpload

    credentials = Credentials(
        None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
    )
    body = {
        "snippet": {
            "title": pack["title"][:100].replace("<", "").replace(">", ""),
            "description": pack["description"][:4900],
            "tags": pack["tags"][:20],
            "categoryId": pack["categoryId"],
            "defaultLanguage": pack["defaultLanguage"],
            "defaultAudioLanguage": pack["defaultAudioLanguage"],
        },
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": True,
                   "containsSyntheticMedia": True},
    }
    service = api("youtube", "v3", credentials=credentials)
    request = service.videos().insert(
        part="snippet,status", body=body,
        media_body=MediaFileUpload(str(video), resumable=True),
    )
    response = None
    while response is None:
        _, response = request.next_chunk(num_retries=5)
    print("Uploaded as private:", response["id"])
    if thumbnail and Path(thumbnail).exists():
        try:
            service.thumbnails().set(
                videoId=response["id"],
                media_body=MediaFileUpload(str(thumbnail)),
            ).execute()
            print("Thumbnail set.")
        except Exception as error:
            print("Custom thumbnail skipped:", error)
            print("The video remains private and was uploaded successfully.")
    return response["id"]


def main():
    parser = argparse.ArgumentParser(description="Tamil kids story video pipeline")
    parser.add_argument("--upload", action="store_true", help="upload to YouTube as private")
    parser.add_argument("--offline", action="store_true",
                        help="placeholder art + no API keys (TTS still used when online)")
    parser.add_argument("--story", help="use a story id from the built-in bank")
    parser.add_argument("--list-stories", action="store_true",
                        help="print the built-in story ids and exit")
    parser.add_argument("--no-short", action="store_true", help="skip the vertical Short")
    args = parser.parse_args()

    if args.list_stories:
        for story in stories.STORIES:
            print("%-26s %s" % (story["id"], story["title_ta"]))
        return

    if args.story:
        bank_story = stories.story_by_id(args.story)
        if bank_story is None:
            raise SystemExit("Unknown story id: %s\nAvailable: %s"
                             % (args.story, ", ".join(stories.story_ids())))
        kind, topic, data = bank_story["kind"], bank_story["title_ta"], dict(bank_story)
    else:
        if not args.offline:
            required = ["GEMINI_API_KEY", "CF_ACCOUNT_ID", "CF_API_TOKEN"]
            missing = [name for name in required if not os.getenv(name, "").strip()]
            if missing:
                raise SystemExit("Missing required environment variables: " + ", ".join(missing))
        kind, topic = pick_topic() if not args.offline else ("story", "demo")
        data = write_script(kind, topic) if not args.offline else normalise_script(
            dict(stories.STORIES[0]), "story")

    outdir = Path("output") / time.strftime("%Y%m%d-%H%M%S")
    outdir.mkdir(parents=True)
    (outdir / "script.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    result = build(data, kind, outdir, args.offline, want_short=not args.no_short)
    pack = write_viral_kit(outdir, data, result["durations"])

    print("Video     :", result["video"])
    print("Thumbnail :", result["thumbnail"])
    print("Short     :", result["short"])
    print("Viral kit :", outdir / "viral_kit.md")
    print("Upload meta:", outdir / "upload.json")

    if args.upload:
        metadata = viral.youtube_metadata(data, pack)
        upload(result["video"], metadata, result["thumbnail"])

    Path("history.json").write_text(json.dumps(
        history() + [{"topic": topic, "title": data["title"],
                      "story_id": data.get("id")}],
        ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
