"""Turn a story into a complete, ready-to-upload viral package.

A great video with a weak title, thumbnail and description dies unseen. This
module builds every piece of metadata a Tamil kids channel needs to publish and
get discovered, deterministically and without any API key:

* three A/B-testable titles (curiosity, SEO, punch)
* a description whose first line is the hook that shows in search
* 15-20 tags mixing Tamil, English and long-tail search phrases
* hashtags (the first three are the ones YouTube shows above the title)
* a pinned comment engineered to start a comment thread
* three thumbnail text variants for YouTube's thumbnail A/B test
* a Shorts plan (0-2s hook, beats, loop-friendly ending, CTA)
* an upload checklist and the best posting windows for Tamil audiences

Everything is derived from the story's own fields, so every new story in
``stories.py`` instantly gets a strong launch kit.
"""

HASHTAGS = [
    "#TamilKadhaigal",
    "#TamilStoriesForKids",
    "#TamilMoralStories",
    "#KidsStories",
    "#TamilStory",
    "#StorytimeTamil",
    "#TamilKids",
]

EVERGREEN_TAGS = [
    "tamil stories for kids", "tamil kathaigal", "kids stories in tamil",
    "tamil moral stories", "story for kids", "tamil cartoon story",
    "bedtime stories tamil", "tamil story for children", "kids video tamil",
    "moral stories for kids in tamil",
]

BEST_TIMES = [
    "07:00-09:00 IST - school run and breakfast screen time",
    "12:00-14:00 IST - lunch break",
    "18:30-20:30 IST - after school, highest kids viewership",
]

UPLOAD_CHECKLIST = [
    "Title: paste variant A, then test variant B after 24 hours if CTR is under 4%.",
    "Description: keep the first line as the hook, then the summary, moral and hashtags.",
    "Thumbnail: one character, one Tamil word, bright warm colours, face near the text.",
    "Audience: set 'Made for Kids' - mandatory for this content.",
    "Category: Education. Language: Tamil.",
    "Add to a playlist such as 'Tamil Moral Stories' for binge sessions.",
    "Pin the prepared comment right after publishing to seed replies.",
    "Upload a Shorts teaser within 24 hours linking back to this video.",
    "Reply to the first 10 comments within an hour to boost early engagement.",
    "Check YouTube Studio analytics at 48 hours: CTR target 5-8%, retention target 40%+.",
]


def _first_sentence(text):
    for sep in (".", "!", "?"):
        if sep in text:
            return text.split(sep, 1)[0].strip() + sep
    return text.strip()


def title_variants(story):
    """Three titles for A/B testing. Curiosity beats keyword-stuffing early."""
    ta = story["title_ta"]
    hook = story["hook"].rstrip("!?.")
    punch = story["thumbnail_text"].rstrip("!?")
    return [
        "%s? | %s | Tamil Stories for Kids" % (hook, ta),
        "%s | Tamil Moral Story for Kids | %s" % (ta, punch),
        "%s - Tamil Kids Story | Morals for Children" % ta,
    ]


def build_description(story, chapters=None):
    ta_title = story["title_ta"]
    hook_ta = story["hook"]
    moral = story["moral"]
    base = story.get("description", "")
    ta_part, _, en_part = base.partition("\n\n")

    lines = [
        hook_ta,
        en_part.strip() or ta_part.strip(),
        "",
        ta_part.strip(),
        "",
        "கற்றுக்கொள்ளும் பாடம்: %s" % moral,
        "",
    ]
    if chapters:
        lines.append("Chapters:")
        for stamp, label in chapters:
            lines.append("%s %s" % (stamp, label))
        lines.append("")
    lines += [
        "Subscribe for a new Tamil story every week.",
        "More Tamil moral stories for kids: add your channel playlist link here.",
        "",
        "%s %s %s" % (HASHTAGS[0], HASHTAGS[1], HASHTAGS[2]),
    ]
    return "\n".join(lines)


def build_tags(story):
    seen, tags = set(), []

    def add(values):
        for value in values:
            key = value.strip().lower()
            if key and key not in seen:
                seen.add(key)
                tags.append(value.strip())

    add(story.get("tags", []))
    add([story["title_ta"], story["title_ta"] + " story"])
    add(EVERGREEN_TAGS)
    return tags[:20]


def thumbnail_variants(story):
    punch = story["thumbnail_text"].rstrip("!?")
    ta = story["title_ta"]
    return [
        "%s" % story["thumbnail_text"],
        "%s?" % punch,
        "%s - %s" % (punch, ta) if len(ta) < 14 else ta,
    ]


def shorts_plan(story):
    return {
        "length_seconds": "30-45",
        "hook_0_2s": story["shorts_hook"],
        "beats": [
            "0-3s: show the problem and say the hook out loud.",
            "3-20s: one fast beat from the story with a big caption.",
            "20-35s: the turn - the moment everything changes.",
            "35-40s: the moral and a reason to watch the full video.",
        ],
        "on_screen_text": [story["thumbnail_text"], story["moral"]],
        "cta": "Full story link in the pinned comment.",
        "loop": "End on the same line the Short opened with so it replays cleanly.",
        "hashtags": "#shorts %s %s" % (HASHTAGS[0], HASHTAGS[1]),
    }


def pinned_comment(story):
    return (
        "%s\n\n%s என்று நீங்கள் நினைக்கிறீர்களா? "
        "உங்கள் வீட்டுக் குழந்தை இந்தக் கதையிலிருந்து என்ன கற்றுக்கொண்டது? "
        "கீழே சொல்லுங்கள்!" % (story["hook"], story["moral"])
    )


def build_pack(story, chapters=None):
    return {
        "story_id": story.get("id"),
        "titles": title_variants(story),
        "description": build_description(story, chapters),
        "tags": build_tags(story),
        "hashtags": HASHTAGS,
        "hashtags_line": " ".join(HASHTAGS[:3]),
        "pinned_comment": pinned_comment(story),
        "thumbnail_text_variants": thumbnail_variants(story),
        "shorts": shorts_plan(story),
        "best_times": BEST_TIMES,
        "upload_checklist": UPLOAD_CHECKLIST,
        "moral": story["moral"],
    }


def youtube_metadata(story, pack, chapters=None):
    """What the YouTube API call actually sends."""
    return {
        "title": pack["titles"][0][:100],
        "description": pack["description"][:4900],
        "tags": pack["tags"][:20],
        "categoryId": "27",
        "defaultLanguage": "ta",
        "defaultAudioLanguage": "ta",
        "madeForKids": True,
    }


def render_markdown(story, pack):
    shorts = pack["shorts"]
    lines = [
        "# Viral upload kit - %s" % story["title_ta"],
        "",
        "Moral: %s" % story["moral"],
        "",
        "## Titles (A/B test)",
    ]
    for index, title in enumerate(pack["titles"], 1):
        lines.append("%d. %s" % (index, title))
    lines += ["", "## Thumbnail text (A/B test)"]
    for variant in pack["thumbnail_text_variants"]:
        lines.append("- %s" % variant)
    lines += ["", "## Tags", ", ".join(pack["tags"]), "", "## Hashtags", pack["hashtags_line"]]
    lines += ["", "## Description", "```", pack["description"], "```"]
    lines += ["", "## Pinned comment", "```", pack["pinned_comment"], "```"]
    lines += ["", "## Shorts plan"]
    lines.append("Hook (0-2s): %s" % shorts["hook_0_2s"])
    for beat in shorts["beats"]:
        lines.append("- %s" % beat)
    lines.append("Loop: %s" % shorts["loop"])
    lines.append("Hashtags: %s" % shorts["hashtags"])
    lines += ["", "## Best posting windows"]
    for window in pack["best_times"]:
        lines.append("- %s" % window)
    lines += ["", "## Upload checklist"]
    for item in pack["upload_checklist"]:
        lines.append("- [ ] %s" % item)
    return "\n".join(lines) + "\n"
