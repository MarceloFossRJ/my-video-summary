# my-video-summary

Turns a video into a presentation-style Markdown summary illustrated with images taken from the video.

## Language

**Summary**:
The published result for one video: a Markdown document plus the assets it references.
_Avoid_: report (that is watch's output), notes

**Asset**:
An image file taken from the video and included in a summary: a still or a GIF. Mermaid diagrams are inline text, not assets.
_Avoid_: media file, attachment

**Still**:
A single frame from the video, chosen at the moment its content is fully on screen.
_Avoid_: screenshot, frame (a frame is any sampled image, chosen or not)

**GIF**:
A short animated clip from the video, used only when the motion itself explains something.
_Avoid_: animation, clip

**Video ID**:
The identifier the video's host assigns to it (e.g. YouTube's 11-character ID). It is stable across runs of the same video. A local file has no host, so its file name stands in.
_Avoid_: slug (the slug comes from the title and can change)

**Video time**:
A position in the video, measured from its start. An asset's video time is where it was taken from (a GIF's is its start).
_Avoid_: timestamp (ambiguous with the time a summary was made)
