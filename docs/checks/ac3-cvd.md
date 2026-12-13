# AC3 - colour-vision-deficiency simulation screenshots

Two screenshots (deuteranopia, protanopia) plus a normal-vision reference.
Simulation: Machado, Oliveira & Fernandes (2009), severity 1.0, applied in linear RGB.
Every screenshot draws the same 8 categorical series and 8 chips; the checker
re-opens each PNG and counts the pixels of every simulated colour.

## cvd-deuteranopia.png

Size: 1680x1160 px. Sampling every 2nd pixel on both axes.

| series | original | simulated | sampled pixels | visible |
| --- | --- | --- | --- | --- |
| 1 | #285EA6 | #2359A5 | 4551 | yes |
| 2 | #007578 | #5D6479 | 5344 | yes |
| 3 | #6C6C56 | #706B57 | 3383 | yes |
| 4 | #A64017 | #766912 | 4969 | yes |
| 5 | #619DED | #6995EB | 5919 | yes |
| 6 | #4EB5B3 | #9AA0B4 | 3083 | yes |
| 7 | #D17873 | #A19871 | 4086 | yes |
| 8 | #B39A35 | #B09F3B | 5197 | yes |

Adjacent CIEDE2000 after simulation: min 11.72; all-pairs min 11.72.

## cvd-protanopia.png

Size: 1680x1160 px. Sampling every 2nd pixel on both axes.

| series | original | simulated | sampled pixels | visible |
| --- | --- | --- | --- | --- |
| 1 | #285EA6 | #3A64A9 | 4551 | yes |
| 2 | #007578 | #6C6F78 | 5344 | yes |
| 3 | #6C6C56 | #706A55 | 3383 | yes |
| 4 | #A64017 | #5D5210 | 4969 | yes |
| 5 | #619DED | #7BA2F0 | 5919 | yes |
| 6 | #4EB5B3 | #ABADB3 | 3083 | yes |
| 7 | #D17873 | #8B8672 | 4086 | yes |
| 8 | #B39A35 | #AA9727 | 5197 | yes |

Adjacent CIEDE2000 after simulation: min 14.62; all-pairs min 11.06.

