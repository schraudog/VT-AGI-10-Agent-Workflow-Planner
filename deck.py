"""Export a final LangGraph state or an existing completed JSONL run."""
import json
from pathlib import Path
from textwrap import shorten
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_AUTO_SIZE

# Presentation copy for the fixed manufacturing demo. Preserve original text in notes.
DEMO = {
    "Opening": ("Tracking unplanned stops", "A pilot for plant supervisors"),
    "Problem": ("How long does it take to classify a machine stop?",
                "Interview plant supervisors to find out where they lose time when they record an unplanned stop."),
    "Why now": ("Machine events could point to the cause sooner",
                "Test whether a feed of machine events helps supervisors narrow down likely causes."),
    "Solution": ("A guided workflow for each stop",
                 "Build a prototype that walks supervisors through recording and classifying a stop. Test it alongside their current process."),
    "Market": ("How large is the reachable market?",
               "Count the sites the team can reach. Multiply that count by the annual price a site would pay, then test that price with buyers."),
    "Competition": ("Can the prototype save supervisors time?",
                    "Compare the time and effort it takes to classify the same stops manually, with existing software and with the prototype."),
    "Business model": ("From a paid pilot to an annual subscription",
                       "Test whether a plant will pay for a pilot and then subscribe for a year at a price set per site."),
    "Go to market": ("Finding the first pilot site",
                     "Reach plant supervisors through industry groups. Ask an interested supervisor to sponsor a trial at one site."),
    "Team": ("Who will run the pilot?",
             "Identify the founder who will deliver the prototype and the plant partner who will check the results."),
    "Funding": ("Two funding options to investigate",
                "A state manufacturing grant may fit a pilot that measures productivity. Consider NSF’s America’s Seed Fund only if the work requires novel technical R&D. Verify current terms for both."),
    "Ask": ("We’re seeking a plant partner",
            "Help us set a budget, build a prototype and measure how many minutes supervisors need to classify a stop."),
    "Pilot evidence": ("Minutes to classify a stop",
                       "Record a baseline before the pilot. Compare it with the time the same supervisors take to classify stops after the trial.")
}


def write_deck(state, path, model=None):
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    domain = state["domain"]
    slides = state["slides"]
    demo = (not model and domain.lower().strip() == "manufacturing"
            and state["research"]["metric"] == "minutes to classify a stop"
            and tuple(slides) == tuple(DEMO))
    deck.core_properties.title = domain + " pitch outline"
    for i, (section, original) in enumerate(slides.items(), 1):
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        dark = i in (1, len(slides))
        ink, accent = ("FFFFFF", "71E4C2") if dark else ("112C3D", "006B62")
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = RGBColor.from_string("102D40" if dark else "F6F7F2")

        def label(name, value, x, y, w, h, size, color, bold=False):
            box = slide.shapes.add_textbox(*map(Inches, (x, y, w, h)))
            box.name = name
            frame = box.text_frame
            frame.word_wrap = True
            frame.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
            frame.margin_left = frame.margin_right = Pt(0)
            frame.margin_top = frame.margin_bottom = Pt(0)
            p = frame.paragraphs[0]
            p.text = value
            p.font.name = "Calibri"
            p.font.size = Pt(size)
            p.font.bold = bold
            p.font.color.rgb = RGBColor.from_string(color)

        title, body = DEMO[section] if demo else (section, original)
        label("Section", section.upper() if demo else shorten(domain.upper(), 48),
              .9, .65, 10, .5, 15, accent, True)
        label("Page", f"{i:02} / {len(slides):02}", 11.35, .65, 1.7, .5, 15, accent)
        label("Headline", title, .9, 1.63, 11.55, 1.95,
              52 if len(title) < 30 else 42, ink, True)
        label("Pitch", body, .9, 3.76, 11.35, 2.45,
              28 if len(body) < 145 else 22 if len(body) < 265 else 16, ink)
        mode = "Offline demo" if not model else "AI draft"
        if state["status"] != "approved":
            mode += "   /   Needs human review"
        label("Footer", mode + "   /   " + shorten(domain, 52), .9, 6.75, 11.5, .45, 14, accent)
        slide.notes_slide.notes_text_frame.text = original
    deck.save(str(path))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("trace", type=Path)
    trace = parser.parse_args().trace
    state = {}
    for line in trace.read_text(encoding="utf8").splitlines():
        event = json.loads(line)
        state.update(event["output"], domain=event["domain"])
    if state.get("status") not in ("approved", "needs human review"):
        parser.error("Select a completed trace.")
    output = trace.with_name("pitch.pptx")
    write_deck(state, output, None if event["mode"] == "offline" else event["mode"])
    print(output.resolve())
