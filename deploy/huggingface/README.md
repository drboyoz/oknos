---
title: Oknos
emoji: 🫏
colorFrom: yellow
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
license: cc-by-sa-4.0
short_description: Learn Greek from Turkish or English, for the A2 and B1 exams
---

# Oknos: the demo

This is a live demo of [Oknos](https://github.com/soulipaco/oknos), a free, open-source app for
learning Greek, with explanations in Turkish or English, that prepares you for the Greek A2 exam
for long-term residence and the Ελληνομάθεια B1 exam.

- **Everyone shares one demo learner**, who has been practising for 24 days. Nothing you type or
  say is kept, and the demo starts afresh every day.
- **What the demo leaves out** is the coach: in your own Oknos, an AI agent (Claude Code, Codex…)
  reads your practice, writes new exercises, and marks your writing and speaking. The demo also
  records nothing, so speaking cards are said aloud.
- **To get your own**, follow the README on GitHub: it runs on your computer, with or without an agent.

Code MIT, content CC BY-SA 4.0. This Space holds only a Dockerfile: it clones the app from GitHub
when it builds, and runs `scripts/demo_space.py`.
