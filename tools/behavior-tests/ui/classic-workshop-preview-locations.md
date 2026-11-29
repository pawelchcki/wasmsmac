# Original Classic compact Workshop preview motion

[Case](cases/classic-workshop-preview-locations.json) · [Original observations](observations/smac-gog-classic-workshop-preview-locations.json)

The original GOG Classic `terran.exe` runs at physical 800×600. Each repeat
creates a private original Conquer save and loads its identical copy in a
fresh process. Bunker 118 starts on MY2169 producing the standard Scout
Patrol. The route opens Workshop through City Change, samples the existing
Scout Patrol, selects Colony Module through the Weapon picker, samples the
Colony Pod draft, and cancels back to the original city project. The Weapon
picker replaces the preview. Selecting Colony Module restores the orbit
with the new draft's title and quote.

The sampler reads the real X11 root pixels with Pillow's XCB backend. It
parks the pointer in the same inert chrome position before observation and
makes no inputs during either sample window. The contract declares a 12 ms
pause between grabs and requires at least 45 polls per second averaged
over each window. Private artifacts retain actual elapsed times, pose
changes, silhouette fingerprints, and per-pose rectangles. Rectangle
boundaries use viewport pixels from the upper-left with exclusive right
and bottom edges. The configured search region
excludes the recipe/stat labels. The segmentation ignores the observed
Workshop fill and orbit palette, and rejects foreground that reaches any
search edge.

- The Scout Patrol preview passes through three measured foreground
  rectangles in order during the first 1.9 seconds of settled observation.
  They are `[386, 144, 431, 202]`, `[390, 150, 422, 212]`, and
  `[391, 151, 413, 217]`. Each rectangle comes from a complete sampled
  foreground pose.
- After the Colony Pod draft controls settle, the clock waits another 2.3
  seconds before observing a six-second period with no input. The last
  five seconds have identical sampled preview pixels within each run. Exploratory
  captures caught different starting poses and brief motion, including
  five poses in the first 154 ms of one six-second window. Private
  evidence retains the individual pose locations. The shared contract
  checks the identical-paint tail and the stable preview location.
- Both views paint the orbit at `[244, 9, 555, 320]`. Every measured
  silhouette rectangle contains its midpoint `[399, 164]`. The name,
  quote, status, and recipe text remain stable during each burst. Painted
  Scout Patrol costs 9 minerals and the Colony Pod draft costs 27 minerals.

All six native bases and nine units, the actor roster for every faction,
and the original map fields exported by the verified Classic reader agree
with the original source world. The Bunker 118 project remains Scout
Patrol with zero stored minerals and an empty queue. All waiting queue
counts remain zero. Classic native Workshop draft internals remain
unmeasured. The draft and roster are independently observed as painted
controls.

In a longer exploratory run, the Scout continued moving through 30 seconds
and some silhouettes recurred. Another fresh original stopped changing
about two seconds after the same controls settled and stayed at that pose
through the rest of a 38-second observation. The repeat-backed case
therefore covers the three early pose locations and the later Colony
window. The divergent recordings stay private. Exact full pose order,
motion speed, behavior after the early Scout window, component selection
timing, and audio remain open for repeat-verified measurement.

Two fresh repeated originals agreed across three title and Load
checkpoints and eight gameplay checkpoints. The record indexes 613
viewport rectangles, two viewport points, and 144 native map-tile
points. Offline tests validate the evidence without installed assets. The private recorder requires original game assets,
Wine, Xvfb, Pillow with XCB and the existing Classic OCR runtime.
The repeat environment used Wine 11.20, Pillow 13.0.0 and Tesseract 5.5.2.
