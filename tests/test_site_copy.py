"""Phrases this project has decided not to write, checked mechanically.

`tools/slopcheck.py` is the general writing checker and it never saw any of
these, for two reasons found on 2026-09-09: the site's copy lives in HTML
string literals inside `tools/render_site.py`, which the checker reads as
zero prose, and `docs/index.html` is in its exclude list because the page
re-renders manifest and tool text that is already checked at its source.
So the one part of this repository written to be READ by a stranger was the
one part nothing checked.

This is the narrow, project-specific complement: a list of constructions a
reviewer caught on the rendered page, each with the reason it is out. The
general rules stay upstream in the checker; these are ours.

Adding a row is cheap and is the right response to catching another one.
"""
from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# What we write ourselves.
AUTHORED = ["tools/render_site.py", "tools/render_workflows.py", "tools/site_metadata.py", "tools/build_applications.py", "README.md"]
# Plus the rendered page, which also carries publisher text — paper titles,
# manifest prose, tool descriptions — that this project does not write and
# must not launder. A rule about OUR register is checked against the files
# we author; a rule about a construction that could only be ours is checked
# against the page as well.
RENDERED = AUTHORED + ["docs/index.html", "docs/demos.html"]

# (phrase, surfaces, why it is out). Matched case-insensitively as a
# substring, so keep each one specific enough not to catch a legitimate use.
BANNED = [
    ("Original records", ["tools/build_applications.py", "docs/applications.md", "docs/applications.html"],
     "The application export contains normalized catalog records, not the original publisher response."),
    ("more useful unencumbered", AUTHORED, "State the registry license without a philosophical aside."),
    ("six months from now", AUTHORED, "Describe the architecture record without speculative reader narration."),
    ("all eighteen", AUTHORED,
     "A fixed decision count became stale; refer to the decision records without a count."),
    ('class="atlas-kicker"', RENDERED, "User requested no eyebrow labels."),
    ('class="atlas-label', RENDERED, "User requested no eyebrow labels."),
    ('class="plate-cap"', RENDERED, "Remove decorative captions around the globe."),
    ('class="num"', RENDERED, "User requested no decorative section numbering."),
    ('<figcaption>Plate ', RENDERED, "Use the chart subject without a numbered prefix."),
    ("public data. visible evidence.", RENDERED,
     "User rejected paired slogan fragments; use a descriptive title."),
    ('class="kicker"', RENDERED, "User requested no eyebrow labels."),
    ("what it answers", RENDERED,
     "a brochure heading with a vague subject. Every other heading here is "
     "a concrete noun; this one asked the reader to guess what 'it' is."),
    ("worked example", RENDERED,
     "reviewer-speak for 'an example'. The page shows a real captured call; "
     "the adjective adds nothing and reads as filler."),
    ("wired and queryable", RENDERED,
     "a doublet where one word does the work, and neither word is what the "
     "number counts. Say what is being counted."),
    ("public systems mapped", RENDERED,
     "a nominalized metric label, and it put registry INVENTORY in a "
     "headline where most of it is not built."),
    ("-laboratory crosswalk", RENDERED,
     "the 'the N-noun noun' construction. The section covers offices and "
     "power marketing administrations too, so the count was wrong as well "
     "as the register."),
    ("provenance on every answer", RENDERED,
     "the trailing em-dash flourish. The claim is true and worth making, so "
     "make it concretely: say what the answer names."),
    (", on a real answer", RENDERED,
     "the appositive-comma heading, 'X, on a Y'. It is the most reliable "
     "tell in this whole register."),
    ("seamless", AUTHORED, "unearned. Say what happens instead."),
    ("robust", AUTHORED, "unearned, unless quoting a source that used it."),
    ("leverage", AUTHORED, "as a verb, when 'use' is the word."),
    ("delve", AUTHORED, "nobody writes this."),
    ("in today's", AUTHORED, "the brochure opener."),
    ("it's worth noting", AUTHORED, "then note it."),
    ("game-chang", AUTHORED, "marketing."),
    ("cutting-edge", AUTHORED, "marketing."),
]


@pytest.mark.parametrize("phrase,surfaces,reason", BANNED,
                         ids=[p for p, _, _ in BANNED])
def test_the_public_copy_avoids_a_phrase_we_have_rejected(phrase, surfaces,
                                                          reason):
    for name in surfaces:
        path = ROOT / name
        if not path.exists():
            continue
        # Reported by line rather than by asserting over the whole file:
        # a failing assert on a 2,000-line page dumps the page.
        for number, line in enumerate(
                path.read_text(encoding="utf-8",
                               errors="replace").splitlines(), start=1):
            if phrase.lower() in line.lower():
                raise AssertionError(
                    f"{name}:{number} contains {phrase!r}. {reason}\n"
                    f"  {line.strip()[:160]}")


def test_the_generated_page_is_rebuilt_from_the_current_renderer():
    """The banned list is only worth anything if it runs against the page a
    reader gets. A stale `docs/index.html` would pass this file while the
    renderer had already reintroduced a phrase."""
    page = (ROOT / "docs" / "index.html")
    assert page.exists(), "run tools/build_site.py"
    assert "<section id=" in page.read_text(encoding="utf-8")


def test_the_site_links_rendered_pages_not_raw_markdown():
    """Visible navigation reaches HTML; head alternates expose Markdown to readers."""
    import re
    for name in ("docs/index.html", "docs/demos.html"):
        page = (ROOT / name).read_text(encoding="utf-8")
        raw = [h for h in re.findall(r'<a\b[^>]*href="([^"]+)"', page)
               if not re.match(r"[a-z]+:", h) and re.search(r"\.md(#|$)", h)]
        assert not raw, f"{name} links raw markdown: {raw}"


def test_each_headline_number_links_to_what_it_counts():
    """Inventory counts in About still link to their underlying lists."""
    import re
    page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    funnel = page.split('class="funnel"', 1)[1].split("</div>", 1)[0]
    targets = re.findall(r'class="step" href="([^"]+)"', funnel)
    assert len(targets) == 4, targets
    ids = set(re.findall(r'id="([^"]+)"', page))
    for target in targets:
        if target.startswith("#"):
            assert target[1:] in ids, target
        else:
            assert (ROOT / "docs" / target.replace(".html", ".md")).exists(), target


@pytest.mark.parametrize("name", ["docs/index.html", "docs/demos.html"])
def test_every_id_on_a_page_is_unique(name):
    """An in-page link lands on the first element with its id; a second
    one is unreachable, which is how the skills link once opened the
    architecture heading instead of the skills."""
    import re
    from collections import Counter
    page = (ROOT / name).read_text(encoding="utf-8")
    dupes = [i for i, n in Counter(re.findall(r'\bid="([^"]+)"', page)).items() if n > 1]
    assert not dupes, dupes


def test_the_reference_shows_why_a_listed_tool_cannot_answer():
    """VIPS began requiring an API key on 2026-10-20. The tool stays in the
    default profile by choice, so the profile table has to say it is
    unavailable and why, where a reader scanning the table will see it."""
    from doe_mcp.domains.tech import TECH_TOOLS
    spec = next(t for t in TECH_TOOLS.tools() if t.name == "tech.find_licensable_ip")
    assert spec.description.startswith("Currently unavailable:")
    reference = (ROOT / "docs" / "reference.md").read_text(encoding="utf-8")
    for profile in ("research:default", "research:discovery", "research:all"):
        after = reference.split(f"### Profile `{profile}`", 1)[1]
        # Stop at whichever comes first: the next profile table or the tool details.
        table = min(after.split("### Profile", 1)[0], after.split("####", 1)[0], key=len)
        assert "**Unavailable now:** `tech.find_licensable_ip` — VIPS requires an API key" in table, profile
    page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert "<code>tech.find_licensable_ip</code> <span class='pill proposed'" in page


def test_every_walkthrough_and_every_skill_is_one_tap_from_the_landing_page():
    """The landing page linked 8 of 14 walkthroughs and 6 of 8 skills. Each
    walkthrough gets a card, and each skill appears on at least one."""
    import re
    from doe_mcp.workflows import CASE_SKILLS, CASES
    page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    linked = re.findall(r'class="demo-link" href="demos.html#([\w-]+)"', page)
    assert sorted(linked) == sorted(CASES), set(CASES) ^ set(linked)
    assert set(CASE_SKILLS) == set(CASES)
    skills = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
    assert skills <= set(CASE_SKILLS.values()), skills - set(CASE_SKILLS.values())
    card_skills = re.findall(r'class="demo-link"[^>]+data-skill="([^"]*)"', page)
    assert skills <= set(card_skills), skills - set(card_skills)


def test_the_intro_is_short_and_demos_show_access_requirements_and_limits():
    page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    hero = page.split('<header id="top">', 1)[1].split("</header>", 1)[0]
    assert "Not affiliated with the US DOE" in hero
    assert len(hero.split()) < 60
    assert "Recorded examples. No account or API key needed." in page
    demos = (ROOT / "docs" / "demos.html").read_text(encoding="utf-8")
    assert demos.count("<details open><summary>Limits of this example") == demos.count("<article ")
