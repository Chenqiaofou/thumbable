---
name: thumbable
description: Make a web app work on phones. A script opens every page in a real browser on four sizes of phone screens, with a finger instead of a mouse, and measures what does not work - pages that slide sideways, buttons too small to hit, text that is cut off or overlaps, buttons under the browser bar or the notch, fields that make an iPhone zoom, menus that need a mouse, windows taller than the screen - with the file, the line and a fix. After the fix it looks again and makes a before-and-after page. Use when someone says "fix my app on phones", "make it responsive" or "mobile layout", or that a page looks broken, too wide or cannot be tapped on a phone.
license: MIT
compatibility: Python 3.9 or newer, standard library only. Chrome, Chromium or Edge to look at the pages.
metadata:
  version: "0.1.1"
---

# thumbable

A script does the looking. You mend the causes, and the script looks again. **Do not guess from the code what is wrong on phones, and do not say it is fixed before the script has seen it.**

`SKILL` below means the folder this file is in. Write its full path instead. Run the commands from the folder of the app, in any shell. **On Windows write `python` instead of `python3`** (or `py -3`). Nothing needs to be installed. If there is no Python 3.9 or newer, tell the user and stop: do not install it without asking.

**Every command ends with a suggested next step**, with the paths filled in for this machine. Follow it. What the user says comes first. No questions are needed: decide, do it, and say what you did.

## 1. Look

Start the app the way the project does it (`npm run dev`), in the background, and leave it running. Then give the address **that it prints**: if another app has the port already, it takes a different one. Plain HTML files need no server: give the folder.

```bash
python3 "SKILL/scripts/thumbable.py" look http://localhost:5173
```

It takes about ten seconds to a minute and a half. It follows the links, opens the menus and windows, and lists the problems by cause: where it is, how it was measured, which line does it, what would mend it. **Open the picture it names**, `thumbable/phones.png`: the numbers in it are the numbers of the list. Below the blue dotted line, people have to scroll. What is behind red stripes is outside of the screen. Exit code 1 means that there is something to mend, 0 that nothing is left, 3 that nobody has seen the pages.

Do this **before you change anything**. The first visit is the "before" that all later ones are compared with, on phones and on a computer. `--fresh` begins again with a new one.

- "Not looked at yet": run it again with the `--most` that it names. Pages it could not find: `--pages /,/settings,/orders/3`. Never add what signs somebody out or deletes something. A window that only one button opens: `--press "Add task"`.
- A sign-in page: never ask for the password. `signin` opens a window where the user signs in by hand.
- It says "NOT SEEN" if there is no browser, if a sandbox stops it, or if the browser gave no picture of a page. Try once more outside the sandbox. If that is not possible, work from the list it makes of the code, and tell the user that nobody has opened the pages.

## 2. Mend the causes, not the places

Read `SKILL/references/fixes.md` for the kinds that are in the list.

- **Begin with what makes the page slide sideways**, and with what many pages share. One box that is too wide often makes three other things look wrong.
- **"Tried here: then the page fits"** means that the script has tried it in the browser, and it worked. Take it, unless you know something better for this app.
- **The page on a computer must stay as it is.** Put what is only for fingers inside of `@media (pointer: coarse)`, and what is only for narrow screens inside of the width that this project already uses. The list names one that fits, also if the project has none yet.
- **Write it the way the project does**: its breakpoints, its Tailwind classes, its components. No second system next to the first, no `!important`, no new package.
- **`overflow-x: hidden` on the page is not a fix.** It hides what sticks out, and nobody can get to it any more. The script notices.
- **One of a kind means all of them.** The list shows what was on the screen. If the same class is also in a part that was not open (an empty list, an error, a longer name), mend it there too.
- If the list ends with a part "Not sure", look at those in the picture, and decide. If something is meant to be so, say `--leave 7,9` the next time.

## 3. Look again

The same command. It says what is fixed, what is left, what is new, and whether something on the computer has changed. Go on until nothing is left to fix. Usually that takes two or three rounds, because one fault can hide another: a page that is long enough to scroll again may end under the bar. Then open the picture and **look at every phone yourself**: the script measures, but only eyes see what is ugly, squashed or in a strange order. Never say you looked when you did not.

## 4. Tell the user

Short: what was wrong and is fixed, what you left and why, which pages or windows were not opened. Give them `thumbable/before-after.html`: a double click opens it, with two phones side by side, before and after. Say that this was Chrome acting as a phone, and that the keyboard and the feel of it need one look on a real one. The folder `thumbable` is not part of the project, git ignores it, and it can be deleted.
