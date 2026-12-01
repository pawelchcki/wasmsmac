# Original Crossfire Gaian relocation at MY2742

The [normalized record](gaian-relocation-campaign-observations/citizen-gaian-my2742-relocation.json)
contains eight observed stages, four distinct native worlds, six measured
rectangles and seven selected journal actions. It continues the same
original campaign as the MY2737 Chiron Preserve founding.

The ordinary MY2741 settlement contains Chiron Preserve at `[5, 29]`.
The MY2742 settlement has no Gaian city and nine Gaian actors stacked at
`[39, 37]`. The Chiron site is absent from the city roster. Both scoped
tiles change territory owner from 1 to −1 and return to owner 1 in the
founded world. The city roster places the new city only at `[39, 37]`.
The cause of the loss and relocation remains unobserved.

Native selection reads slot 136 at the first new stack and Colony Pod
slot 144 at the ready boundary. The supplemental original Save Game
`BR641.SAV` was recorded at completed turn 641, native turn 642, MY2742.
It is 236,932 bytes. The ready and save-confirmed stages have the same
full native checkpoint and different frame receipts.

The original `b` action opens the naming dialog with the selected
default `THORNY VINEYARD`. The actual click `[390, 344]` falls inside
the name OK bounds `[272, 334, 508, 354]`. The next native world has
consumed Pod 144 and contains owner 1 city slot 45 at `[39, 37]`, with
population 5, three workers, two Doctors and project 65. The original
report OK click `[511, 432]` falls inside `[182, 422, 840, 442]`.
The report acknowledgment and Escape preserve the founded world and
roster. The direct founding witness retains original rules word 6158
and an additional home field of −1 for each of the eight surviving
Gaian actors. The generic actor projection has no home field.

All seven faction slots and native city and actor positions are
retained. Tiles use the staggered 40×80 `original-map-tile` space.
Measured paint and input points use `viewport-pixels-top-left` in the
1024×768 frame. Frames without measured rectangles retain their
source receipts.

## Owner reproduction

From `tools/behavior-tests`, pass the owner-only root containing
`campaign/`, `gaian-relocation-641-pre-input-seal/`, and
`gaian-relocation-641-save-seal/`. The extractor uses the same
receipt layout as the MY2737 relocation. It checks the pinned
manifests, paint and native witness, journal prefix and BR641 bytes,
then checks the accepted output hash before creating a new file.

```sh
python3 -B -m state_trace.gaian_second_relocation_campaign_extract \
  --root /owner/local/original-bundle --out /owner/local/relocation-my2742.json
```

Accepted SHA-256
`a656c9c1ad98def0e8ff1c36e221c18f7471756026b9f33a70ca6d6e92ad8c5b`.

```sh
python3 -B -m unittest test_gaian_second_relocation_campaign \
  test_gaian_relocation_campaign test_original_campaign_verify
```
