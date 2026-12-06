# Tamil Kids Story - Viral Content Playbook

This is the strategy layer for the pipeline. The code makes the video, thumbnail,
Shorts and metadata; this document explains *how to use them so the videos
actually travel*.

---

## 1. The genre map (inspired by, never copied)

Both reference sites organise around the same handful of formats that Tamil kids
and parents actually search for:

| Genre | Why it works | How to use it here |
|---|---|---|
| Animal fables (Panchatantra style) | Animals + a moral, instantly understood | `kakkavum-anilum` |
| Paati / grandparent tales | Warmth, nostalgia, a familiar voice | `paattiyin-maamaram` |
| Courage / feelings stories | Parents want emotional learning | `mazhaikku-bhayandha-kandru` |
| Cleverness tales (Tenali / Birbal style) | The "trick" keeps kids watching | add to the bank |

**Copyright rule.** The *story text and illustrations* on tamilkidsstory.com and
tamilbookspdf.com belong to their owners - do not lift their wording, images or
translations for a monetised channel. The *underlying folk tales* (Panchatantra,
Tenali Raman, Akbar-Birbal, Thirukkural couplets - all centuries old) are public
domain, so you may retell them, **but always write your own narration, design
your own art and credit the format, not the file.** The bank in `stories.py` is
100% original for exactly this reason.

---

## 2. What makes a kids story video go viral

1. **The 2-second question.** The first line must create a "then what?" itch.
   Not "Once there was a crow" - that is a fact, not a hook.
2. **One idea, repeated.** Toddlers do not track plots; they track patterns.
   Repeat the sound word ("திப் திப்", "வூஷ்") until the child mouths it.
3. **A face on the thumbnail.** Thumbnails with one big face and one big Tamil
   word beat keyword-stuffed collages every time.
4. **Zero dead air.** The scene changes when the sentence ends, not after it.
5. **A line the parent can repeat.** Ending on "பகிர்ந்தால் சுவை இரட்டிப்பு!"
   gives the parent something to say to the child tomorrow.

---

## 3. Titles that get clicked (and A/B tested)

The kit writes three titles. The winning formulas:

- **Curiosity + format + keyword**
  `பகிர்ந்தால் என்ன ஆகும்? | காக்காவும் அணிலும் | Tamil Stories for Kids`
- **Title + moral + "Moral Story"**
  `காக்காவும் அணிலும் | Tamil Moral Story for Kids | பகிர்ந்தால்`
- **Short punchy**
  `காக்காவும் அணிலும் - Tamil Kids Story | Morals for Children`

Rules:
- Put the Tamil keyword first - most views come from Tamil-speaking parents
  searching in Tamil.
- Keep the part before the first `|` under ~45 characters so it is not cut on
  mobile.
- Avoid ALL-CAPS and emoji spam; infant channels are reviewed for it.
- YouTube now lets you **test 3 titles and 3 thumbnails** natively. Run the test
  for 7 days, then lock the winner. Target: **CTR 5-8%** on the browse feed.

---

## 4. Thumbnails

`artwork.make_thumbnail()` produces a 1280x720 frame with:
- a colour-graded scene,
- a dark bottom band for contrast,
- **one big Tamil word** (yellow, thick outline),
- the story title top-centre,
- a small "TAMIL KIDS STORY" badge.

Design rules that keep CTR high:
- **Maximum 3 Tamil words** on the image. The brain reads it in 0.4s.
- One character, eyes toward the text.
- Warm colours (yellow, orange, red) read as "storybook" at thumbnail size.
- Never put the same words in the thumbnail and the title - they should complete
  each other.

---

## 5. Descriptions and SEO

`viral.build_description()` puts the **hook in the first line**, because only the
first ~100 characters show in search. Then the summary, the moral, the chapters
(real timestamps from the render) and the hashtags.

- The **first three hashtags** are the ones shown above the title:
  `#TamilKadhaigal #TamilStoriesForKids #TamilMoralStories`.
- Tags are 15-20 items mixing Tamil script, English and long-tail phrases
  ("bedtime stories tamil", "moral stories for kids in tamil").
- Always fill the **chapters**; YouTube surfaces timestamped videos for
  "Tamil story for kids" searches.

---

## 6. Shorts: the discovery engine

Long-form builds trust; **Shorts build reach.** Every long video ships with a
vertical cut (`short.mp4`) built from its first ~40 seconds:

- **0-2s:** the hook question on screen and in the voice.
- **2-20s:** one fast beat, huge captions.
- **20-35s:** the turn.
- **35-40s:** "முழுக் கதை - சேனலில் பாருங்கள்!" and link the full video in the
  pinned comment.
- End on the same word it opened with, so the loop is seamless and the Short
  replays itself.

Post one Short **within 24 hours** of the long video, then a second one 3 days
later cut from the *ending* (the moral) - different hook, same video.

---

## 7. Upload cadence and timing

For an Indian Tamil audience (IST):

| Day | Upload | Why |
|---|---|---|
| Tuesday | Long story | Weekday evening build-up |
| Friday | Long story | Weekend watch time |
| Sunday | Short(s) only | Peak browsing, low competition |

Best windows: **07:00-09:00**, **12:00-14:00**, **18:30-20:30 IST** - the kit
lists them. Consistency beats volume: two long videos + two Shorts weekly is a
sustainable, algorithm-friendly rhythm.

---

## 8. Publish checklist (per video)

The kit writes this into `viral_kit.md`; the essentials:

- [ ] **Made for Kids** = yes (mandatory, non-negotiable).
- [ ] Category **Education**, language **Tamil**.
- [ ] Paste title variant A, description, tags from `upload.json`.
- [ ] Upload `thumbnail.jpg`, set the three variants for the A/B test.
- [ ] Add to the **Tamil Moral Stories** playlist.
- [ ] Pin the prepared comment to start replies.
- [ ] Post the Short within 24h.
- [ ] Reply to the first 10 comments within an hour.
- [ ] At 48h check: CTR 5-8%, average view duration 40%+, and iterate the
      thumbnail if CTR < 4%.

---

## 9. Reading the numbers

| Metric | Healthy | Action if low |
|---|---|---|
| Impressions CTR | 5-8% | Change thumbnail first, title second |
| Avg. view duration | 40%+ | Tighten scene length, cut dead air |
| Returning viewers | rising | Make it a series ("பாட்டி கதைகள் - பாகம் 2") |
| Shorts viewed vs swiped | 70%+ | Move the hook earlier |

Treat each metric as a knob, not a verdict: change one thing per week and keep
the rest constant, or you will never know what worked.

---

## 10. Scale into a series

Virality compounds when it is a *series*, not a one-off:

- Group stories: "பாட்டி கதைகள்", "காட்டு விலங்கு கதைகள்", "தைரியக் கதைகள்".
- Use the same opening line and the same end music across a series - kids
  recognise it as "their" show.
- Put part numbers in the title for the second story onward.
- Add stories to `stories.py` with the same viral fields
  (`hook`, `thumbnail_text`, `shorts_hook`, `moral`) and the pipeline produces a
  complete kit for each one automatically.
