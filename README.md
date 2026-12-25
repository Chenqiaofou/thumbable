<h1 align="center">thumbable</h1>
<p align="center"><b>I fixed the AI-built web apps that fall apart the moment you open them on a phone.</b><br>The page slides sideways, your thumb hits delete instead of edit, and Save is under the browser bar.<br>English · <a href="README.zh-CN.md">中文</a></p>

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/film-dark.svg"><img src="docs/film-light.svg" width="880" alt="thumbable: an app on a phone. The page slides sideways, a thumb that aims for edit hits delete, and the main button is under the bar of the browser. thumbable circles them one by one with the size and the line of code, the agent mends them one by one, and it looks again: 3 found, 3 fixed"></picture></p>

In the folder of your app:

```bash
npx skills add Chenqiaofou/thumbable
```

Then say to your coding agent:

> Fix my app on phones.

It opens every page on four sizes of phone screens in a real browser and **measures** what does not work: with the file, the line and a fix. Your agent mends it, and it looks again until nothing is left. **On a computer, your app stays as it was**: that is compared as well.

You need Python 3.9 or newer, and Chrome, Chromium or Edge. Nothing else is installed.

<details><summary>Other ways to install</summary>

**Claude Code plugin**

```
/plugin marketplace add Chenqiaofou/thumbable
/plugin install thumbable@thumbable
```

**No Node, or an agent without skills?** Say this instead:

> Download https://github.com/Chenqiaofou/thumbable and copy its folder `skills/thumbable` to `.agents/skills/thumbable` here. Then follow the `SKILL.md` in it and fix my app on phones.

**For all your projects**: add `-g` to the first line.

</details>

## What it finds

<p align="center">
<img src="docs/kinds/slide.svg" width="270" alt="The page slides sideways: A page that slides sideways under a finger, then one that stays">
<img src="docs/kinds/small.svg" width="270" alt="Buttons no thumb can hit: A finger covers two tiny icons, then hits one large button">
<img src="docs/kinds/bar.svg" width="270" alt="Save is under the browser bar: The Save button lies under the bar of the browser, then above it">
<img src="docs/kinds/cut.svg" width="270" alt="Words that are cut off: A title runs out of the screen, then it has two lines">
<img src="docs/kinds/window.svg" width="270" alt="Windows higher than the screen: A window that ends below the screen, then one that scrolls and keeps its buttons">
<img src="docs/kinds/squeeze.svg" width="270" alt="Text squeezed into a strip: Text in a narrow strip next to a photo, then below it">
<img src="docs/kinds/hover.svg" width="270" alt="Buttons only a mouse can find: Buttons that only a mouse can bring up, then buttons that are always there">
<img src="docs/kinds/zoom.svg" width="270" alt="Fields that make an iPhone zoom: The page jumps larger when a field is tapped, then it stays">
<img src="docs/kinds/table.svg" width="270" alt="Tables that pull the page along: A table that pulls the whole page along, then one that slides by itself">
</p>

It also notices a missing or wrong `viewport`, zooming that is switched off, and fields the keyboard may cover.

## What you get

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/result-dark.webp"><img src="docs/result-light.webp" width="826" alt="The page at the end: Fixed for phones, 4 fixed, nothing left. Two phones side by side, before with numbered red circles and now, and next to them the list of what was wrong"></picture></p>

A page that opens with a double click: before on the left, now on the right, on four sizes of phones. This one is real. Another AI mended a small travel app after that one sentence.

## What it says

Real output for a small shop page, two of the six, a little shortened:

```
6 things to fix, the worst first:
 2. The page slides sideways because of a row that does not wrap
    on / (usual phone, small phone, large phone): <div.actions> ends 128 px behind the edge (the screen is 390 px wide)
    app.css:7   `display: flex` in `.actions`
    -> add `flex-wrap: wrap` to <div.actions>. Tried here: then the page fits. ...
 3. The bar of the browser lies on 3 buttons at the bottom
    on / (every phone): "Home", "Orders", "Me": 82 px too low at first, because of `height: 100vh` ...
    app.css:3   `height: 100vh` in `.shell`
    -> write `height: 100dvh;` after it ...
```

And after the repair:

```
6 fixed, 0 left, 0 new.
On a computer it looks the same as before.
```

- **It names the cause, not the victims.** One table that is too wide makes the whole page look wrong. You get the table.
- **It tries its own advice.** "Tried here" means that the script changed it in the browser, and then the page fitted.
- **What slides on purpose is left alone**: carousels, rows of tabs, tables and code in a box of their own.
- **What it is not sure of comes separately**, for the agent to look at.
- **Every run says what to do next.** An agent that cannot see pictures gets it all in words, and is told to say that nobody has looked.

## It is careful

- It opens a window that nobody sees, with an empty profile. Your own browser stays as it is.
- It opens menus and windows, but keeps away from delete, buy, pay, send, save, sign out, leave the team and end the subscription, in English and Chinese. That goes for links as well, and by their icon and address too. What it does not touch is still measured. It fills in no form, and while something is open, requests that change data are blocked.
- Pages behind a sign-in? It opens a window, and you sign in yourself, once. The agent never asks for your password.
- What it writes is in one folder, `thumbable`. Git ignores it, and you can delete it.

## How well does it work?

We ran it once on 13 open source apps it had never seen. It was sure of 22 things, and **20 of them were real**. We saw 3 faults that it had missed. Three apps were then mended by an AI that had never heard of thumbable, from that one sentence: nothing was left, and on a computer they look as before.

<details><summary>All the numbers</summary>

| | Before | After | Mended by |
|---|---|---|---|
| Recipe app of our own, React + Tailwind 4 | 6 | 0 | Claude Haiku, from one sentence |
| Travel app of our own, Vue 3 + plain CSS | 4 | 0 | Claude Haiku, from one sentence |
| [Simple social dashboard](https://github.com/lscblack/simple_social_dashboard_pure_html_css_js), open source, plain HTML | 14 | 0 | Claude Haiku, from one sentence |

None of these agents had seen thumbable before. Where they stumbled, we changed the script: one of them first measured another project that had the same port (now it says so and stops), and most of those 14 had one and the same cause (now they are 4).

**How often is it right?** We ran it once on 13 open source apps it had never seen (38 pages; among them 2048, CyberChef, two admin dashboards, two blogs and the TodoMVC of React, Vue and Svelte), and looked at every page ourselves:

- It was sure of 22 things. **20 were real**, 2 were not. For 2 of the 20 it pointed at the wrong place in the code.
- It was not sure of 4 more. All 4 were fine as they were.
- We saw 3 faults that it had missed.

Then we mended thumbable and ran all 13 again: both false alarms and the 4 needless questions are gone, and it now finds 2 of the 3 it missed. The third is a hint text in a field that is cut off. It still does not measure that.

The automatic tests have a broken and a healthy page for every kind of fault, and pages that only look broken. They pass on GitHub's Windows, Mac and Linux machines, with Python 3.9 and with the newest one.

</details>

<details><summary>How is this different from ghost-qa, responsive-audit and others?</summary>

| | What it looks at | You need | Best for |
|---|---|---|---|
| **thumbable** | phones only: four sizes, browser bar, notch, fingers, and what opens when you tap | Python and a browser you have | mending an app for phones, start to end |
| [ghost-qa](https://github.com/avivgerz-hue/ghost-qa) | everything: errors, network, accessibility, speed, layout on three screens | Node.js and Playwright | checking all of the frontend before you say "done" |
| [responsive-audit](https://github.com/brijeshyadav2312/responsive-audit) | the exact widths where a layout breaks, from phones to TVs | Node.js and Playwright | a check that stops a pull request |
| [mobile-refine](https://github.com/kyisaiah47/mobile-refine) | whether the most important thing still comes first on a phone | Node.js and Playwright | rethinking a page for phones |
| [mobile-responsive](https://github.com/AsadSumbul/mobile-responsive) | how to write it, with a script that names what is too wide | Node.js and Playwright for the script | building new pages |

<sub>From each project's own pages, December 2026.</sub>

</details>

**Not tried yet**: a real phone, Windows and Linux by hand, and agents other than Claude. If something is wrong there, [tell me](https://github.com/Chenqiaofou/thumbable/issues).

## What it does not do

- It is Chrome that acts like a phone. Safari on a real iPhone can differ, above all when the keyboard comes up. Take one look on yours.
- Your computer may not have the fonts of an iPhone, so words can be a little wider or narrower there. When only that decides whether something fits, it says so and lists it as not sure.
- It measures. Whether it is beautiful, only you and your agent can see: that is what the pictures are for.
- It looks at 12 pages at a time. It names the ones it left out, and `--most 40` looks at them too. Tell it about pages that no link leads to.
- Web pages only. Not for apps from the App Store.

## By hand

The skill is in `.claude/skills` for Claude Code, and in `.agents/skills` for most others. On Windows write `python`.

```bash
python3 .claude/skills/thumbable/scripts/thumbable.py look http://localhost:5173
```

[MIT](LICENSE). The film at the top was made with [followshot](https://github.com/Chenqiaofou/followshot). Is your dark mode broken as well? That is [owlight](https://github.com/Chenqiaofou/owlight).
