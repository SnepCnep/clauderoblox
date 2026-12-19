---
name: rbx-game-design
description: Game design for Roblox - core loop, first-session onboarding, progression and pacing, economy sources and sinks, reward schedules, retention and return reasons, social play, fair monetization fit, balancing with data. Use for "game idea", "core loop", "players leave after 2 minutes", "progression", "economy balance", "inflation", "what should I add", "retention", "onboarding", "is this fun", "make my game more engaging".
---

# Game design

Design claims are hypotheses until players confirm them. State each recommendation as a hypothesis with the number that would prove it, and prefer the smallest change that tests it.

## 1. Find the loop

Write the core loop in one sentence: *the player does X, gets Y, which lets them do more or better X.* If that sentence is hard to write, that is the problem to fix before adding features. Then the outer loops: session (what makes a 10-minute visit feel complete), return (why come back tomorrow), long-term (what a month of play builds toward).

## 2. First session

Most players decide in the first minutes, many on a phone, many of them children who do not read instructions.
- Playing within seconds of joining: no wall of text, no long cutscene, no menu maze.
- Teach by doing: one action at a time, at the moment it is needed, with the world pointing at it.
- An early win and an early visible goal ("that thing over there is what I want next").
- Never dead-end: after every reward the next step is obvious.
- Instrument it: one onboarding funnel step per real milestone (`rbx-liveops`), then fix the step with the biggest drop, not the one that is most fun to redesign.

## 3. Progression and pacing

- Costs usually grow faster than income (often geometrically) so each step takes a little longer; plot time-to-next-unlock for the first hour and look for cliffs and flat spots.
- New mechanics on a rhythm: introduce, let the player use it, combine it with an old one, then twist it.
- Several kinds of goals at once (short, medium, long) so there is always something nearly done.
- Prestige or rebirth systems reset pacing: make sure the second run is faster and different, not the same grind.

## 4. Economy

- List every **source** (where currency enters) and **sink** (where it leaves) in a table with rates. An economy with strong sources and weak sinks inflates; trading multiplies every mistake.
- Model it before building: a small spreadsheet of earn rate, costs and time per tier catches most problems (offer to build it as a sheet).
- Keep all numbers in config modules on the server so balance changes do not need code changes; log economy events on grant and spend to see the real flow.
- Exploits are economy events too: an unvalidated remote that mints currency ruins balance for everyone (`rbx-security`).

## 5. Reasons to return and social play

- Honest return reasons: things that got better while away, a streak that forgives a missed day, new content on a schedule, friends.
- Playing with others should beat playing alone: shared goals, visiting, trading with safeguards, light competition. Party and friend-join flows matter more than global leaderboards for most games.
- Avoid dark patterns: punishing absence, fake scarcity, pressure timers on purchases. Many players are children; Roblox policy and regional law restrict these, and they cost trust.

## 6. Monetization fit

Sell what the loop makes desirable (time savers with limits, cosmetics, more of something already fun), not a fix for a problem the design created. Free players are the community paying players want to play with. Rules for products, passes and paid random items: `rbx-monetization`.

## 7. Decide with data

For each change: the hypothesis, the metric (funnel step conversion, session length, day-1 return, sink/source ratio), the expected direction, and when you will look. Change one thing at a time where possible. Creator Hub analytics shows retention and funnels; Claude cannot see them, so ask for the numbers or screenshots.

## Output

Loop sentence, the two or three biggest problems with evidence (from the code, the described behaviour or the user's numbers), a ranked list of changes each with hypothesis and metric, and what is unknown. No list of generic "add daily rewards, add pets" suggestions; every item must follow from this game. Then `../rbx-write-code/references/anti-slop.md`.
