# Original TRACE890 road-first Mag Tube construction at (0,32)

Two fresh GOG Alien Crossfire processes under Wine 11.20 load the sealed 241,096-byte TRACE890.SAV through the original 1024×768 selector. The [fixture](cases/gaian-road-mag-tube-replay.json) binds the T890 and T900 original seals, native source worlds, measured menus and direct actor and terrain reads by SHA-256. The [observation](observations/smacx-gog-2.0-gaian-road-mag-tube-replay.json) has 15 matching checkpoints from original Load through the first recovered movement sample at MY2995.

The original World Map control receives (800,657). Its camera puts the work tile at viewport point (384,144), where a right-click opens the original context menu. `Activate Unit Here` at [385,205,638,225] receives (511,215), selecting the Gaian Fungicidal Fusion Formers on native tile (0,32). The Formers use design 70, native slot 92, and home base slot 39, Children of Earth at (0,38). The actor stays on (0,32) throughout.

The original Menu control receives (60,539), and Terraform receives (27,447). The first complete Terraform cascade has 34 rows including six separators. Direct `Build Road (1 Turns)` is at [140,121,491,141] and receives (315,131). `Construct Tube To` is present at [140,521,491,541]. The direct Mag Tube row is absent from that cascade.

The first MY2992 Menu click highlights the original button and keeps the map and ready Former visible. The actor, native selection and tile fields hold at the sampled screen. A second click at the same point opens the menu. The new Terraform cascade has 35 rows including six separators. `Build Road (3 Turns)` stays at [140,121,491,141]. Direct `Build Mag Tube (3 Turns)` is at [140,141,491,161] and receives (315,151). The separate `Construct Tube To` row is now at [140,541,491,561]. Each cascade records its extent, every visible row and separator, glyph bounds, and the original availability tone. Shortcut glyphs have bounds wherever the original reader can separate them from the option label. Bounds are top-left viewport pixels.

| Original stage | Native turn | Former order | Movement spent | Native work | Tile item word |
| --- | ---: | ---: | ---: | ---: | --- |
| Held on the farm | 891 | 2 | 0 | 0 | `0x20108402` |
| Activated | 891 | 0 | 0 | 0 | `0x20108402` |
| Road applied | 891 | 0 | 6 | 0 | `0x20108406` |
| Movement reset for tube assignment | 892 | 0 | 0 | 0 | `0x20108406` |
| Direct tube assigned | 892 | 10 | 6 | 2 | `0x20108406` |
| First tube upkeep | 893 | 10 | 6 | 4 | `0x20108406` |
| Tube completed | 894 | 0 | 6 | 0 | `0x2010840E` |
| Movement available again | 895 | 0 | 0 | 0 | `0x2010840E` |

Road placement adds bit `0x4` in the same year, spends movement and clears the native selection. Direct tube assignment has the same native slot as its preceding selection. The tube bit `0x8` appears at MY2994 with the road bit kept. The HUD prints `Farm, Mag Tube` [147,667,234,678] and `Already Moved` [14,698,112,707] then. At MY2995 the original selects the ready Former and displays `Moves: 2` [15,698,61,707]. Each ordinary advance uses (890,584) within the measured Turn Complete label. The location index preserves all 14 original mouse actions, including the native site’s right click.

The two fresh recordings agree on the measured menus, order progression, site and movement reset. The original progress label at assignment uses yellow in fresh paint and blue in the sealed uninterrupted frame, with the same text and bounds. The fresh captures retain the full native world privately, including all actors and terrain. The public trace records the acting Former and home, nine nearby tile rows, all city locations and seven faction research and treasury rows. The uninterrupted route agrees on the two menus and the watched Former and tile outcomes. The fresh and uninterrupted worlds differ in 23, 45, 56 and 85 native tile rows at MY2992 through MY2995 respectively. At completion and movement reset the fresh worlds have 264 and 268 actors, and the uninterrupted worlds have 263 and 267. Each world retains 41 cities at the measured stages. Both recordings end with the Original Former selected after movement recovers.
