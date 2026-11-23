# L2 gate screenshots — opened and described

All **68** PNGs from the final L2 gate set (`shots-run*.sha256`) were rendered and
described. Method: every file was opened, six per labelled contact sheet at
600 px per cell (sheets built from the run directory with ImageMagick `montage`,
`-label <filename>`), plus full-resolution single views for the menu, focus-ring,
size-picker and zoom-menu shots where 1 px geometry matters. Contact sheets are
not evidence by themselves; the files described are the committed PNGs.

Theme note: menus are the inverse of the page by design (`style.css`, "Menus are
the inverse of the page"), so a cream menu on the dark theme and a near-black
menu on the light theme are both correct.

## Dark theme, 1280×900

| File | What is visible | Geometry |
|---|---|---|
| dark-1280-edit-menu | Cream inverse menu under EDIT: Undo Ctrl Z, Redo Ctrl ⇧ Z, rule, Compare C | aligned to menu item, no clipping |
| dark-1280-file-menu | Cream menu under FILE: Open file… Ctrl O, Export Image… E, Reset All R | aligned, 220 px wide, no clipping |
| dark-1280-focus-theme | Moon button has a cream focus ring; Script panel, Depth 91, Category/Set All, Offset 0, Text Style Regular, Use Palette ticked | ring fully visible inside the toolbar |
| dark-1280-fullest-effects | Effect stack: preset chips (Terminal Green, Newspaper, Cyber Glitch, Game Boy, Blueprint, Old Photo, Neon Thermal, Save/Load Preset), Halftone, CRT, Glitch / RGB Split cards with Reset/Remove and sliders | panel scrolls; the wordmark is scrolled out of view by design |
| dark-1280-fullest-top | Wordmark Glyphcraft, Export Image (red) / Reset All, Search controls, MODE Script, script options | no clipping |
| dark-1280-hover-preset | Terminal Green chip outlined while hovered | hover state distinct from peers |
| dark-1280-hover-primary | Reset All tinted while hovered, Export Image unchanged | hover state distinct |
| dark-1280-hover-theme-tooltip | Theme button hovered; native tooltip text is not captured in headless | ring/state visible, HUMAN-CHECK for the tooltip |
| dark-1280-select-focus | Format select has a cream focus ring; Matrix Rain + Retro Palette cards | ring complete |
| dark-1280-size-picker | Cream dropdown with "Search presets…", IPHONE group, 18 Pro Max 1320×2868 … 16 Pro Max rows, one row highlighted | stays inside panel, bottom rows scroll |
| dark-1280-view-menu | Cream menu: Zoom in +, Zoom out −, Fit window 0, Full page ⇧F, Fit small ⇧S, 100% 1, 200% 2, Toggle controls panel \ | no Theme item (G7) |
| dark-1280-zoom-menu | Cream zoom menu anchored to the zoom control: Fit window, Full page, Fit small, 25/50/100 (red)/200/400% | extends left of the trigger, inside viewport |

## Dark theme, 360 wide

| File | What is visible | Geometry |
|---|---|---|
| dark-360-focus-theme | Dark sheet: canvas, status 38% 900×600, wordmark, Export/Reset, search, MODE; moon focused | toolbar fits 360; no horizontal scroll |
| dark-360-fullest-effects | Preset chips and Halftone card in the sheet | panel scrolls; last card cut by scroll, not layout |
| dark-360-fullest-top | Sheet top: wordmark, Export/Reset, search, MODE | no clipping |
| dark-360-hover-preset | Terminal Green outlined | hover distinct |
| dark-360-hover-primary | Reset All tinted | hover distinct |
| dark-360-hover-theme-tooltip | Theme button hovered; native tooltip not captured | expected headless limit |
| dark-360-mobile-menu | Cream full-width menu: Open file, Export Image, Reset All, Zoom in/out, Fit window, Full page, Fit small, 100, 200, Toggle controls panel, Undo, Redo, Compare | fits width, no cut labels |
| dark-360-select-focus | Format select focused in the sheet | ring complete |
| dark-360-size-picker | Cream dropdown over the sheet with preset rows | bottom rows scroll |
| dark-360-zoom-menu | Cream zoom menu near the zoom control | fits, no cut |

## Light theme, 1280×900

| File | What is visible | Geometry |
|---|---|---|
| light-1280-edit-menu | Near-black inverse menu under EDIT (Undo/Redo/Compare) on the light page | intended inversion |
| light-1280-file-menu | Near-black menu Open file…/Export Image…/Reset All | intended inversion |
| light-1280-focus-theme | Sun button focused with a ring; Script panel | ring complete |
| light-1280-fullest-effects | Effect stack on the light panel, green glyph canvas | scroll region |
| light-1280-fullest-top | Wordmark, Export/Reset, search, MODE | no clipping |
| light-1280-host-dark-icon | Light page after a host-dark start + icon toggle: light theme, effects applied | inversion is correct (T returns to light) |
| light-1280-host-dark-reload-light | Empty state: drop zone text, "Choose file", status "No image loaded" | dashed drop zone inside the canvas area |
| light-1280-host-dark-T-light | Light page after host-dark + T, effect applied | correct theme result |
| light-1280-host-os-light-os-light | Light page after an OS-light start, effect applied | correct |
| light-1280-hover-preset | Terminal Green outlined | hover distinct |
| light-1280-hover-primary | Reset All tinted | hover distinct |
| light-1280-hover-theme-tooltip | Theme button hovered; native tooltip not captured | expected |
| light-1280-real-clean-icon | Clean light start, glyph canvas, effects | no clipping |
| light-1280-real-clean-reload-light | Empty state after reload: drop zone + Choose file | correct |
| light-1280-real-clean-T-light | Clean light start after T, effects | correct |
| light-1280-select-focus | Format select focused; Matrix Rain/Retro Palette | ring complete |
| light-1280-size-picker | Near-black dropdown, preset search, iPhone rows, one highlighted | inside panel |
| light-1280-view-menu | Near-black View menu with the zoom/page items | intended inversion, no Theme item |
| light-1280-zoom-menu | Near-black zoom menu anchored to the zoom control | overlaps the panel edge, inside viewport |

## Light theme, 360 wide

| File | What is visible | Geometry |
|---|---|---|
| light-360-focus-theme | Light sheet, sun focused, Export/Reset, search, MODE | toolbar fits |
| light-360-fullest-effects | Preset chips + Halftone in the sheet | scroll |
| light-360-fullest-top | Sheet top | no clipping |
| light-360-host-dark-icon | Light sheet, effect applied, theme icon focused | correct |
| light-360-host-dark-reload-light | Empty state: drop text, OPEN FILE button (uppercase mobile label), "No image loaded" | dashed zone fits |
| light-360-host-dark-T-light | Light sheet, effect applied | correct |
| light-360-host-os-light-os-light | Light sheet, effect applied | correct |
| light-360-hover-preset | Terminal Green outlined | hover distinct |
| light-360-hover-primary | Reset All tinted | hover distinct |
| light-360-hover-theme-tooltip | Theme button hovered | expected |
| light-360-mobile-menu | Near-black full-width menu with every item readable | fits |
| light-360-real-clean-icon | Clean light sheet, effects, theme icon focused | correct |
| light-360-real-clean-reload-light | Empty state with OPEN FILE | correct |
| light-360-real-clean-T-light | Clean light sheet after T | correct |
| light-360-select-focus | Format select focused in the sheet | ring complete |
| light-360-size-picker | Near-black preset dropdown over the sheet | bottom rows scroll |
| light-360-zoom-menu | Near-black zoom menu at the right edge | no cut |

## M1 responsive set (G14)

| File | What is visible | Geometry |
|---|---|---|
| m1-g14-dark-360x680-half | 360×680 dark, half sheet: canvas, status, wordmark, Export/Reset, search | menu/search/zoom/theme/panel toolbar fits |
| m1-g14-dark-360x680-peek | 360×680 dark, peek: canvas tall, status + Export/Reset at the bottom | fits |
| m1-g14-dark-412x800-half | 412×800 dark, empty state, "No image loaded", Open file | fits |
| m1-g14-dark-640x360-half | 640×360 landscape dark, colour effect, half sheet | Export row sits at the sheet edge as designed; sheet is the scroll surface |
| m1-g14-dark-640x360-peek | 640×360 landscape dark, peek: canvas + bottom status strip | fits |
| m1-g14-light-320x568-half | 320×568 light, canvas + sheet (status, wordmark, Export/Reset, search) | 320 is the tightest width; toolbar still fits, no horizontal scrollbar |
| m1-g14-light-320x568-peek | 320×568 light, peek, canvas + bottom strip | fits |
| m1-g14-light-390x750-half | 390×750 light, canvas + sheet | fits |
| m1-g14-light-390x750-peek | 390×750 light, peek | fits |
| m1-g14-light-740x360-half | 740×360 light: FILE/VIEW/EDIT row, then search/zoom/theme/panel, status right | two-row toolbar at this breakpoint, no clipping |

## Defects seen

None that are layout defects: no text overlap, no cut labels, no tofu glyphs, no
element crossing the viewport edge, focus rings complete, hover states distinct,
menus readable in both themes. Two observations, not defects:

1. The native theme tooltip is not rendered in headless shots
   (`*-hover-theme-tooltip`), so its text stays a HUMAN-CHECK.
2. At 320 px the toolbar is at its tightest (seven controls). The G14 overflow
   check passes; the L3 audit still measures `scrollWidth` explicitly at 320.
