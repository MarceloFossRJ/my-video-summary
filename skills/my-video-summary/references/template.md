# Summary template

The file opens with a front matter block (title, source, author, dates, description, tags). `frontmatter.py` adds it in step 6 of `SKILL.md`; never write it by hand. Below it, every summary has these sections, in this order. Write in English, with tables for parallel facts and `(M:SS)` timestamps on every topic heading.

````markdown
# <Video title>

- **Channel:** <uploader>
- **Length:** <M:SS>
- **Source:** <url>
- **Focus:** <focus>            ← only when a focus was given

<Overview: one paragraph on the format (explainer, talk, demo, interview), what it covers, and its main point.>

> **The pitch (0:00):** <the opening hook or thesis, one or two sentences>   ← when the video has one

---

## Contents                       ← when there are 5 or more topics

| # | Topic | Starts at | One-liner |
|---|---|---|---|

---

## <nn> · <Topic> (<M:SS>)

<What the video says: the key points as bullets or a table, its examples, and the definitions it gives.>
<Stills / GIF / Mermaid for this topic, placed right after the text they illustrate.>

… one section per topic …

---

## Recap (<M:SS>)

<The video's own wrap-up: a table or bullets, then its closing message.>

### How it fits together            ← optional overview Mermaid when the topics connect

## Takeaways

<2–4 practical takeaways. With a focus, tailor them to it (e.g. likely interview follow-ups); without one, aim them at someone applying the content.>

---

*Notes:*
- *<Caption source and language, e.g. "auto-generated Arabic captions of English narration">*
- *<Evidence gaps: missing or partial transcript, no screenshots and why, on-screen text too small to read>*
- *Screenshots and GIFs are taken from the video. The Mermaid diagrams <and snippets> are added for this summary, not from the video.*
````

Rules:
- **Order of topics.** Follow the video's order by default. Group topics by theme instead only when all three hold:
  1. The video is a **list** of numbered, independent items (e.g. "Top 25 interview questions", "10 tips"), not a story where later parts build on earlier ones.
  2. It has **8 or more items**.
  3. The order **jumps between themes**: related items sit far apart (e.g. caching is Q6 and ACID is Q16).

  When grouping, use 3–5 groups with plain names (e.g. Fundamentals, Architecture, Data, Operations), each a `##` heading. Keep each item's **original number and timestamp** in its heading, and keep items within a group in video order. The **Contents table stays in video order**: it is the map back to the video. Say in the overview that the items are grouped by theme.
- Promotional segments (courses, sponsors, discount codes) get one line in the recap, never their own section.
- Keep the video's numbering when it has one (`01 · HTTP & APIs`); otherwise number the topics yourself.
- Image alt text names what the image shows (`![Race condition animation](assets/PsM_4WTuI8Y_05-race-condition_6m42s.gif)`).
