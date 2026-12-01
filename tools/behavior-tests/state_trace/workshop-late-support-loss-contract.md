# Original Gaia's Landing support loss after Industrial Collapse

Two fresh original Alien Crossfire processes load sealed `TRACE510.SAV` at MY2611 and take ordinary turns through MY2617. The input state already contains a human Colony Pod and a fielded Laser Penetrator at Gaia's Landing (19, 67). Design 66 is the Needlejet and Laser recipe from the [original Gaian Workshop campaign](workshop-air-original-campaign.md). This replay observes the loaded actors and their loss. Slot continuity from the earlier aircraft's first production to this save is outside the measured interval.

Native MY2616 opens the Operations Director's Industrial Collapse notice for Gaia's Landing. The original reports a reduction of one mineral in every square for ten years. Both tracked actors still exist. The Colony Pod support warning opens first with Zoom to Base selected. Choosing Proceed moves the visible selection and keeps the original paused world unchanged. After the actual OK click the Pod is absent. The Laser Penetrator is still present and compacts from slot 14 to 13. Its separate support warning follows. The aircraft remains at (19, 67) while Proceed receives focus and is absent at the first settled point after OK. The original dialog text already says the unit has been disbanded while the named native unit is still present. Active project 66, the empty waiting queue, zero stored minerals, and the original prototyped design remain through the next settled year.

The 1024×768 record measures the Load selector and summary, the earlier Brother Lal incoming call and Close the Channel focus, each Operations Director dialog and control, the lower Colony Pod tutorial and available Turn Complete control after the second warning, and the neighboring HUD. The tutorial covers the mission-year glyph area in the replay's MY2616 viewport. The settled native year and independently observed calendar remain available. Native world observations retain all seven factions and actual map tiles. The original source includes independently hashed primary save, settled and modal receipts. Fresh and uninterrupted worlds can differ outside the scoped actor sequence. Private source saves, screenshots and unprojected native tables stay out of version control.

## Re-record

Use the pinned original, Wine and Windows Python runtime and the owner-only source save and receipts named in the case.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/workshop-late-support-loss.json \
  --command "python3 tools/behavior-tests/state_trace/workshop_late_support_loss_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --inputs $SMAC_PRIVATE_SUPPORT_INPUTS --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output $SMAC_PRIVATE_ARCHIVE --repeat 2 --jobs 1 --timeout 600
```
