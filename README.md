# Two short computer science lessons

Sample lessons by Ken Macek. Play them here: https://percycodesios.github.io/cs-lesson-samples/

| Lesson | What it teaches |
| --- | --- |
| [The agent says it works](https://percycodesios.github.io/cs-lesson-samples/agent-says-it-works/) | A passing test is evidence only for the inputs it touched. The learner runs an AI agent's test, reads the loop, builds the input that breaks it, fixes it, and packs a test kit that has to catch four wrong versions. |
| [Find the first break](https://percycodesios.github.io/cs-lesson-samples/find-the-first-break/) | Binary search. The learner finds a broken game save in four loads, sees why the same plan handles a million saves in 20, then catches the bug in an agent's version of the search. |

Each lesson is eight short steps and a closing screen, built for a phone.

## How these were made

I asked Claude Code, an AI coding agent, to make sample lessons for a job application. I set the brief. The agent designed and built both lessons. Separate reviewer agents then tried to break them, and the problems they found were fixed.

## What is here

- `index.html` is the landing page.
- `agent-says-it-works/index.html` and `find-the-first-break/index.html` are the lessons. Each is one HTML file with its styles and script inside. There is no build step. The only outside request is for web fonts.
- `checks/` holds one Python script per lesson.

## How the answers are checked

The Python a learner sees is simulated in the browser by a small JavaScript stand-in. Two things keep it honest.

1. Each lesson has a table of what real Python prints for the calls it shows. The script in `checks/` reads the code and that table out of the lesson file, runs the code in real Python 3, and compares.
2. Each lesson has a page that reruns the stand-in against the same table. Open it from the link at the bottom of the lesson, "For reviewers: how this page checks itself".

To run the scripts you need Python 3 and nothing else:

```
python checks/check-agent-says-it-works.py
python checks/check-find-the-first-break.py
```

Each one prints a line per check and ends with a count, such as `36 of 36 checks pass`.

## What has not been tested

A real screen reader, Safari and Firefox, and real learners. The lessons were driven in a Chromium browser at phone widths from 320 to 375 pixels.
