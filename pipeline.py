"""Tamil kids story/rhyme pipeline: script -> voice -> pictures -> video -> (optional) YouTube."""
import argparse, asyncio, base64, json, os, random, subprocess, sys, time
from pathlib import Path

import requests

W, H, FPS = 1920, 1080, 25
GEMINI_MODEL = os.getenv("GEMINI_MODEL") or "gemini-2.5-flash"
VOICES = {"story": "ta-IN-PallaviNeural", "rhyme": "ta-IN-PallaviNeural"}
STYLE = ("soft 2D children's storybook illustration, bright warm colours, rounded shapes, "
         "rural Tamil Nadu setting, no text, no letters. ")

PROMPT = """You write original Tamil content for children aged 2-7.
Type: {kind}. Theme: {topic}.
Rules: original (no existing songs, films or channel characters), gentle, no violence or fear,
simple spoken Tamil in Tamil script. A story is told by a paati (grandmother) and ends with a moral.
A rhyme has short rhythmic lines with new wording. Do not reuse these earlier titles: {used}.
Return JSON only:
{{"title": "Tamil title | English title", "description": "...", "tags": ["..."],
 "characters": "fixed English visual description of every character",
 "scenes": [{{"tamil": "narration, 1-3 short sentences", "image": "English description of the picture"}}]}}
Write {n} scenes."""


def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"Command failed ({result.returncode}): {' '.join(cmd)}\n{detail[-4000:]}")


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
        f"{provider} API returned HTTP {response.status_code}: {message}",
        response=response,
    )


def pick_topic():
    lines = [l.strip() for l in Path("topics.txt").read_text(encoding="utf-8").splitlines()]
    lines = [l for l in lines if l and not l.startswith("#")]
    used = history()
    done = {h["topic"] for h in used}
    fresh = [l for l in lines if l.split("|", 1)[1].strip() not in done]
    if not fresh:
        sys.exit("All topics used. Add new ones to topics.txt.")
    kind, topic = (p.strip() for p in random.choice(fresh).split("|", 1))
    return kind, topic


def history():
    p = Path("history.json")
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def write_script(kind, topic):
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Add a valid key as a GitHub Actions "
            "repository secret named GEMINI_API_KEY."
        )
    used = ", ".join(h["title"] for h in history()[-30:]) or "none"
    prompt = PROMPT.format(kind=kind, topic=topic, used=used, n=10 if kind == "story" else 8)

    def call():
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
            headers={"x-goog-api-key": api_key},
            json={"contents": [{"parts": [{"text": prompt}]}],
                  "generationConfig": {"responseMimeType": "application/json"}},
            timeout=180)
        if not r.ok:
            raise_api_error(r, "Gemini")
        candidates = r.json().get("candidates", [])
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
        return data

    return retry(call)


def make_image(prompt, path, seed):
    def call():
        r = requests.post(
            f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CF_ACCOUNT_ID']}"
            "/ai/run/@cf/black-forest-labs/flux-1-schnell",
            headers={"Authorization": f"Bearer {os.environ['CF_API_TOKEN']}"},
            json={"prompt": prompt[:2048], "steps": 4, "seed": seed}, timeout=180)
        if not r.ok:
            raise_api_error(r, "Cloudflare Workers AI")
        path.write_bytes(base64.b64decode(r.json()["result"]["image"]))

    retry(call)


def make_voice(text, voice, path, rate):
    import edge_tts
    retry(lambda: asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(str(path))))


def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", str(path)])
    return float(out)


def ass_file(text, seconds, path):
    end = f"0:{int(seconds // 60):02d}:{seconds % 60:05.2f}"
    path.write_text(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BorderStyle, Outline, Alignment, MarginL, MarginR, MarginV
Style: T,Noto Sans Tamil,58,&H00FFFFFF,&H00202020,1,4,2,100,100,60

[Events]
Format: Layer, Start, End, Style, Text
Dialogue: 0,0:00:00.00,{end},T,{' '.join(text.split()).replace('{', '(').replace('}', ')')}
""", encoding="utf-8")


def make_clip(img, audio, text, out, index):
    secs = duration(audio) + 0.8
    frames = int(secs * FPS) + 1
    zoom = "min(zoom+0.0006,1.15)" if index % 2 == 0 else "if(eq(on,1),1.15,max(zoom-0.0006,1.0))"
    sub = out.with_suffix(".ass")
    ass_file(text, secs, sub)
    # FLUX returns square images, so fill the 16:9 frame by scaling and cropping.
    vf = (f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
          f"zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},"
          f"subtitles={sub.as_posix()},format=yuv420p")
    run(["ffmpeg", "-y", "-i", str(img), "-i", str(audio), "-vf", vf, "-af", "apad",
         "-t", f"{secs:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
         "-c:a", "aac", "-ar", "44100", "-ac", "2", str(out)])


def build(data, kind, outdir, offline=False):
    seed = random.randint(1, 10**6)
    clips = []
    for i, scene in enumerate(data["scenes"]):
        img, aud, clip = (outdir / f"{i:02d}.{e}" for e in ("jpg", "mp3", "mp4"))
        if offline:
            run(["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0x4a90d9:s=1024x1024",
                 "-frames:v", "1", str(img)])
            run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=f=440:d=2", str(aud)])
        else:
            make_image(STYLE + data["characters"] + ". " + scene["image"], img, seed)
            make_voice(scene["tamil"], VOICES[kind], aud, "-10%" if kind == "story" else "+0%")
        make_clip(img, aud, scene["tamil"], clip, i)
        clips.append(clip)
    listing = outdir / "clips.txt"
    listing.write_text("".join(f"file '{c.name}'\n" for c in clips))
    final = outdir / "final.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(final)])
    return final


def upload(video, data):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build as api
    from googleapiclient.http import MediaFileUpload
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
                        client_id=os.environ["YT_CLIENT_ID"],
                        client_secret=os.environ["YT_CLIENT_SECRET"],
                        token_uri="https://oauth2.googleapis.com/token")
    body = {"snippet": {"title": data["title"][:100].replace("<", "").replace(">", ""),
                        "description": data["description"][:4000],
                        "tags": data["tags"][:15], "categoryId": "27", "defaultLanguage": "ta"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": True,
                       "containsSyntheticMedia": True}}
    req = api("youtube", "v3", credentials=creds).videos().insert(
        part="snippet,status", body=body, media_body=MediaFileUpload(str(video), resumable=True))
    res = None
    while res is None:
        _, res = req.next_chunk(num_retries=5)
    print("Uploaded as private:", res["id"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--upload", action="store_true", help="upload to YouTube as private")
    ap.add_argument("--offline", action="store_true", help="test rendering with no API keys")
    args = ap.parse_args()
    if not args.offline:
        required = ["GEMINI_API_KEY", "CF_ACCOUNT_ID", "CF_API_TOKEN"]
        if args.upload:
            required.extend(["YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"])
        missing = [name for name in required if not os.getenv(name, "").strip()]
        if missing:
            raise SystemExit("Missing required environment variables: " + ", ".join(missing))
    outdir = Path("output") / time.strftime("%Y%m%d-%H%M%S")
    outdir.mkdir(parents=True)
    if args.offline:
        kind, topic = "story", "test"
        data = {"title": "சோதனை | Test", "description": "test", "tags": [], "characters": "",
                "scenes": [{"tamil": "ஒரு ஊரில் ஒரு பாட்டி இருந்தாள்.", "image": "x"}] * 2}
    else:
        kind, topic = pick_topic()
        data = write_script(kind, topic)
    (outdir / "script.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    video = build(data, kind, outdir, args.offline)
    print("Video:", video)
    if args.offline:
        return
    if args.upload:
        upload(video, data)
    Path("history.json").write_text(json.dumps(
        history() + [{"topic": topic, "title": data["title"]}], ensure_ascii=False, indent=2),
        encoding="utf-8")


if __name__ == "__main__":
    main()
