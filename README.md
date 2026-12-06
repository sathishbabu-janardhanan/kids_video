# Tamil Kids Story & Rhyme Pipeline

Generate original Tamil children's stories and spoken rhymes, illustrate each scene, render a captioned 16:9 video, and optionally upload it to YouTube as **private**. Stories use original Tamil settings and characters, including paati (grandmother) tales; this project does not reproduce another channel's characters, songs, scripts, or branding.

The pipeline uses Gemini for scripts, Cloudflare Workers AI (FLUX) for illustrations, edge-tts for Tamil narration, and FFmpeg for editing. Rhymes are spoken rather than sung; still illustrations use gentle camera movement instead of character animation.

## Requirements

- Python 3.10 or later
- FFmpeg with the `subtitles` filter (libass), plus Noto Sans Tamil
- For generation: Gemini API access and Cloudflare Workers AI credentials
- For YouTube uploads: a Google Cloud project with YouTube Data API v3 and OAuth Desktop credentials

## Run locally

1. Create and activate a virtual environment, then install dependencies:

  ```sh
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
  ```

2. Install FFmpeg and Noto Sans Tamil for your operating system.
3. Copy `.env.example` to `.env`, add your provider credentials, then export them in the shell before running:

  ```sh
  set -a; source .env; set +a
  python pipeline.py
  ```

The default model is configurable with `GEMINI_MODEL`. To exercise the renderer without API keys, use `python pipeline.py --offline`; this writes a short sample MP4 under `output/`.

`python pipeline.py` generates one topic selected from `topics.txt`. It records completed topics in `history.json` to avoid repeats. Add topics in `kind | theme` format (`story` or `rhyme`).

## Enable scheduled GitHub Actions

1. Push this project to a GitHub repository and enable Actions.
2. Add repository Actions secrets: `GEMINI_API_KEY`, `CF_ACCOUNT_ID`, `CF_API_TOKEN`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, and `YT_REFRESH_TOKEN`.
3. Optionally add the Actions variable `GEMINI_MODEL` to override the default.
4. Run **Make Tamil kids video** manually from the Actions tab to test. The workflow is also scheduled for Tuesday and Friday at 07:00 India Standard Time.

Create the YouTube OAuth credentials in Google Cloud Console, enable YouTube Data API v3, and create an OAuth client of type **Desktop app**. Save its downloaded JSON as `client_secret.json`, then run `python get_token.py` locally and add the printed values as Actions secrets. Never commit OAuth files, refresh tokens, API keys, or `.env`.

The workflow renders a video, uploads it as private, stores the MP4 and script as a 14-day Actions artifact, and commits the used-topic history. Uploads require valid provider credentials and API quota. If the OAuth consent screen remains in Testing, its refresh token may expire; follow Google's current OAuth verification requirements.

### Fix a Gemini HTTP 403

Open **Settings → Secrets and variables → Actions** and verify that `GEMINI_API_KEY` exists as a repository secret (not an Actions variable), contains a current key from Google AI Studio, and has no copied whitespace. Do not paste the key into workflow logs or chat. In Google AI Studio / Google Cloud, confirm the Gemini API is enabled for the key's project, that the project and key are active and have access/quota for the configured model, and that API restrictions allow the Gemini API. A 403 response is authorization/configuration related; rerunning the job will not repair an invalid or restricted key. The workflow now fails early with the names of missing secrets and prints Gemini's returned error reason for invalid or restricted credentials.

## Review every video

- Have a fluent Tamil speaker review pronunciation, grammar, cultural details, and the story's message.
- Check the script and every illustration for originality, age suitability, consistency, and accidental text/artifacts.
- Add human creative input (for example, revise the story, record a family voice, or compose original music) before considering public release.
- Confirm the audience and synthetic/altered-content disclosures in YouTube Studio. The API request declares the video Made for Kids and synthetic media.
- Keep uploads private until reviewed. Do not copy existing songs, stories, characters, or another channel's distinctive presentation.

YouTube API projects that have not passed Google's audit can be restricted to private uploads. Public release may require an API audit or manual review and publishing in YouTube Studio. Made-for-kids videos have restricted features and personalized advertising. Check current provider terms, licensing, pricing, quotas, and monetization rules before commercial use; the edge-tts client is unofficial and its availability or terms may change.
