# What mends it

Only read the parts that are in the list. Each one: the cause, then plain CSS, then Tailwind.

## It slides sideways

Something is wider than the screen. The list names the thing that does it, not everything that sticks out.

| Cause | CSS | Tailwind |
|---|---|---|
| A fixed width | `width: 100%; max-width: 600px` instead of `width: 600px` | `w-full max-w-[600px]` |
| `min-width` on a panel | `min-width: min(600px, 100%)` | `min-w-0 md:min-w-[600px]` |
| `100vw` (it counts the scrollbar and ignores the padding) | `width: 100%` | `w-full` |
| A row that does not wrap | `flex-wrap: wrap`, or below each other on phones | `flex-wrap`, or `flex-col sm:flex-row` |
| A child of a row or a grid that does not shrink | `min-width: 0` on that child | `min-w-0` |
| Columns with a fixed size | `grid-template-columns: repeat(auto-fit, minmax(min(240px, 100%), 1fr))` | `grid-cols-1 sm:grid-cols-3` |
| A picture or a video | `max-width: 100%; height: auto` | `max-w-full h-auto` |
| A long word or address | `overflow-wrap: anywhere` | `wrap-anywhere`, or `break-words` |
| A table | a box around it with `overflow-x: auto`, or each row as a small card | `<div class="overflow-x-auto">` |
| Code | `overflow-x: auto` on `<pre>` | `overflow-x-auto` |
| A decoration that sticks out | `overflow-x: clip` on the section around it, never on the page | `overflow-x-clip` |
| A canvas | the script has to read the width of its box, and draw again after `resize` | |

Rows that are meant to slide (tabs, pictures) stay a row: give that row `overflow-x: auto`.

## Too small for a finger

44 x 44 px, but only where there is a finger. The computer keeps its small buttons.

```css
@media (pointer: coarse) { .icon-button { min-width: 44px; min-height: 44px } }
```

An `<a>` needs `display: inline-flex; align-items: center` for that. Tailwind 4: `pointer-coarse:min-w-11 pointer-coarse:min-h-11`. Tailwind 3: `[@media(pointer:coarse)]:min-w-11`.

If it must keep its looks, make only the area larger. The thing itself needs `position: relative`:

```css
@media (pointer: coarse) { .icon-button::after { content: ""; position: absolute; inset: -10px } }
```

A checkbox: put it into a `<label>` with its words, and give the label the height. Links below each other: padding, not only space between them.

## Cut off, lying on each other, squeezed

- **Cut off**: a fixed `height` becomes `min-height`. `white-space: nowrap` goes, or the text gets `text-overflow: ellipsis` when it is fine to shorten it.
- **On each other**: things with `position: absolute` go back into the normal flow on phones. Negative margins go.
- **Squeezed**: a text next to something wide gets its own line. `flex-direction: column`, or one column instead of three, below the width this project uses.
- **Outside of the screen, and nothing scrolls**: an app with panels and `height: 100vh; overflow: hidden`. On phones either the page scrolls, or one panel is shown at a time, with buttons to change it.

## Under the bar of the browser, or under the notch

`100vh` on a phone is the height without the bars, but the bars are there.

```css
.app { height: 100vh; height: 100dvh }
```

Tailwind: `h-dvh`, `min-h-dvh`. A bar at the bottom of a page that has `viewport-fit=cover`:

```css
.tab-bar { padding-bottom: env(safe-area-inset-bottom) }
```

The end of the page is under a bar that stays: what scrolls needs `padding-bottom`, as much as the bar is high. `position: sticky` keeps that room by itself.

## An iPhone zooms in when a field is tapped

It does that for fields with letters below 16 px, and does not zoom out again.

```css
@media (pointer: coarse) { input, select, textarea { font-size: 16px } }
```

This has to come after the rule that makes them small, and be at least as strong. Never stop it with `maximum-scale=1` or `user-scalable=no`: people who do not see well need to zoom.

## Only under a mouse

- Buttons that appear on a row: always there where there is no mouse, `@media (hover: none) { .actions { opacity: 1 } }`. Tailwind: `[@media(hover:none)]:opacity-100`. Or one button with three dots.
- A menu that opens on `:hover`: a `<button aria-expanded="false">` that opens and closes it. The mouse may still open it too.
- A tooltip that says something important: write it on the page.

## Windows

```css
.dialog { max-height: calc(100dvh - 32px); display: flex; flex-direction: column }
.dialog .body { overflow-y: auto }
```

Then the title and the buttons stay, and only the middle scrolls. Every window needs a way to close it without a keyboard: a cross of 44 px in the corner, and a tap next to it.

A menu that opens next to its button and ends outside of the screen: `right: 0` instead of `left: 0`, and `max-width: calc(100vw - 32px)`.

## The line in <head>

```html
<meta name="viewport" content="width=device-width, initial-scale=1">
```

Next.js: `export const viewport = { width: "device-width", initialScale: 1 }` in the root layout.
