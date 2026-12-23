# Shared palette for envelopes, accounts, expense categories and income sources

The [runtime catalogue](../../shared/palette.json) follows the approved visual order below. Use [PaletteField](../../shared/palette.py) on a Django form and include `{{ form.media }}` after the theme stylesheet. Render the radio group in a fieldset with a visible legend. Pass the two-digit color ID as the initial value when editing. Start with no color selected for manually created accounts, envelopes and top-level expense categories. Preset categories supply a color. Subcategories always inherit the current parent color. For new income sources, suggest the matching catalogue color or the fallback and allow an override. Preserve saved styling on rename (D248, D252, D253). Use the ID from the validated form to look up the theme shades in `COLORS_BY_ID`.

The [widget](../../shared/templates/shared/palette.html) uses the front shade for each swatch. The [stylesheet](../../static/shared/palette.css) switches to six columns with four visible rows and internal vertical scrolling when the available width is below 400 CSS pixels. On opening, scroll to the saved selection if present. Theme changes replace the shade without changing the selected radio value.

**Q804–Q808 approved.** Use the same pictogram treatment throughout both themes. Earlier sheets illustrate color selection only.

**Q809–Q813 approved.** Compare all 80 in [light](envelope-palette-80-light.png) and [dark](envelope-palette-80-dark.png) themes. All samples use a white 3 px stroke over a 6 px stroke in `#27354A`, leaving a 1.5 px outline on each side.

The [light form](create-palette-80-light.png) and [dark form](create-palette-80-dark.png) show Sunshine selected after user input. Sample IDs in visual order follow. IDs stay stable independently of their position.

```
46 52 01 51 02 03 04 05 76 10
45 41 54 42 43 06 53 44 07 08
50 55 11 15 12 13 14 56 17 78
57 16 18 58 19 20 72 71 73 25
49 59 21 22 60 23 24 26 74 79
70 48 61 27 62 28 29 30 75 80
66 47 33 64 65 34 32 31 63 35
68 67 36 09 37 77 69 38 39 40
```

**Approved Q798–Q803.** Preserve all 40 original shades and their theme variants, including Wine and Olive. IDs, names and hexadecimal values are review labels only. The product grid follows the [overview layout](../UI_UX.md#envelopes).

Each theme lists the flap, front and shadow colors in that order. The samples show the front value beside the icon. The side gradient runs from flap to shadow. The pictogram is white. Check the final icons again at their rendered sizes.

| ID | Color | Light | Dark |
| --- | --- | --- | --- |
| 01 | Coral | #E27164 · #DC6054 · #B24E44 | #DD7267 · #D76257 · #AE4F46 |
| 02 | Scarlet | #F15256 · #EA3E42 · #BE3235 | #DC5156 · #D83F44 · #AF3337 |
| 03 | Garnet | #C74255 · #C12E43 · #9C2536 | #B74355 · #AF2F43 · #8E2636 |
| 04 | Cherry | #A73454 · #9E1F42 · #801935 | #9A3754 · #902242 · #751C35 |
| 05 | Wine | #873D55 · #7A2843 · #632036 | #7D3E55 · #6F2943 · #5A2136 |
| 06 | Amber | #B68C24 · #AC8014 · #8B6810 | #B58E2B · #AC8116 · #8B6812 |
| 07 | Tangerine | #D57E2A · #C97014 · #A35B10 | #CF7E31 · #C8721C · #A25C17 |
| 08 | Orange | #EC6D2A · #E35C14 · #B84B10 | #E46F31 · #E15F1C · #B64D17 |
| 09 | Terracotta | #D4694C · #CF5939 · #A8482E | #C2654D · #BC553A · #98452F |
| 10 | Cinnamon | #AB5C43 · #A24B2F · #833D26 | #9D5A45 · #934832 · #773A29 |
| 11 | Lime | #7C9E2D · #719218 · #5C7613 | #799D34 · #6C901F · #577519 |
| 12 | Grass | #5AA343 · #4A9A31 · #3C7D28 | #59A246 · #499734 · #3B7A2A |
| 13 | Clover | #2FA758 · #199C46 · #147E39 | #32A65D · #1C994B · #177C3D |
| 14 | Forest | #378A60 · #227E4F · #1C6640 | #36835F · #21764E · #1B603F |
| 15 | Olive | #696F20 · #606611 · #49500D | #757A30 · #686D21 · #53571B |
| 16 | Mint | #25A479 · #149A6D · #107D58 | #29A57C · #14996F · #107C5A |
| 17 | Emerald | #057950 · #006E47 · #005638 | #0A825E · #057655 · #045E44 |
| 18 | Turquoise | #1EA2A2 · #0D9898 · #0B7B7B | #23A3A5 · #109698 · #0D7A7B |
| 19 | Lagoon | #2698A6 · #0F8D9D · #0C727F | #278F9E · #108394 · #0D6A78 |
| 20 | Pine | #2B7775 · #156966 · #115553 | #2C7271 · #166362 · #12504F |
| 21 | Sky | #1A9DD1 · #0991C8 · #0775A2 | #1E9CCD · #0C8FC5 · #0A74A0 |
| 22 | Azure | #2496EE · #0D88E6 · #0B6EBA | #258DDD · #0E81DA · #0B68B1 |
| 23 | Cobalt | #4472EB · #3063E9 · #2750BD | #426EDB · #2E5ED7 · #254CAE |
| 24 | Sapphire | #3F56BC · #2B44B5 · #233793 | #3E55B1 · #2943A9 · #213689 |
| 25 | Storm | #40688A · #2C587E · #244766 | #3E6484 · #2A5477 · #224460 |
| 26 | Indigo | #695DDD · #594CDA · #483EB1 | #625BCF · #5249CA · #423BA4 |
| 27 | Lilac | #9B81EC · #9175EC · #755FBF | #9580E5 · #8A72E2 · #705CB7 |
| 28 | Violet | #924AF0 · #8637EE · #6D2DC1 | #874ADE · #7B37DB · #642DB1 |
| 29 | Amethyst | #B159D0 · #A947CB · #893AA4 | #A357C2 · #9945BC · #7C3898 |
| 30 | Plum | #7E4394 · #702F89 · #5B266F | #75448D · #673081 · #532768 |
| 31 | Orchid | #DD51D4 · #D43DCA · #AC31A4 | #CA50C6 · #C43EC0 · #9F329C |
| 32 | Fuchsia | #E63CA6 · #DD2699 · #B31F7C | #D23E9E · #CD2994 · #A62178 |
| 33 | Rose | #DD6EA0 · #D65D93 · #AD4B77 | #DB70A3 · #D76198 · #AE4F7B |
| 34 | Raspberry | #EA3F7A · #E12A69 · #B62255 | #D54075 · #D02C67 · #A82453 |
| 35 | Berry | #B1337F · #A91E71 · #89185C | #A3367B · #99216D · #7C1B58 |
| 36 | Sand | #AC8F68 · #A48258 · #856947 | #A98D69 · #A0815B · #82684A |
| 37 | Cocoa | #A47E68 · #9A7058 · #7D5B47 | #977866 · #8C6A56 · #715646 |
| 38 | Steel | #8494A1 · #798796 · #626D7A | #8595A5 · #7A8B9C · #63717E |
| 39 | Slate | #6B7D8F · #5B6F83 · #4A5A6A | #657789 · #55697D · #455565 |
| 40 | Graphite | #545662 · #424452 · #353742 | #505561 · #3D4350 · #313641 |

## Approved colors 41–50

Q805–Q806 approved the warm and pastel shades. Q807 supersedes the earlier mixed outline treatment.

| ID | Color | Light | Dark |
| --- | --- | --- | --- |
| 41 | Lemon | #EEF064 · #E9EC38 · #BABC27 | #EAED44 · #D3D938 · #A8AB21 |
| 42 | Sunshine | #FFE448 · #FFDC14 · #CFAC0F | #FFDE22 · #E7CA18 · #BE9B0D |
| 43 | Honey | #F8C238 · #F6B100 · #CB8C00 | #F7B60F · #DFA406 · #BA7F00 |
| 44 | Mango | #FFAB61 · #FF9335 · #D57427 | #FF9941 · #E78936 · #C56922 |
| 45 | Vanilla | #FFECAF · #FFE799 · #CEB574 | #FFE89F · #E7D490 · #BCA267 |
| 46 | Peach | #FFCAB0 · #FFBB9A · #D99275 | #FFBFA0 · #E7AD91 · #CA8367 |
| 47 | Sakura | #F9BDD8 · #F7ABCD · #D382A8 | #F7B0D0 · #E09EBF · #C5739B |
| 48 | Lavender | #D0C3FF · #C3B2FF · #A08DDA | #C7B7FF · #B1A5EC · #937FCC |
| 49 | Ice | #AFE4FF · #98DCFF · #6FB0D6 | #9EDEFF · #8ACAEC · #5FA0C6 |
| 50 | Pistachio | #CDECB0 · #BFE69A · #92BA72 | #C3E8A0 · #AED391 · #81AA63 |

## Approved colors 51–80

See the full [light](envelope-palette-80-light.png) and [dark](envelope-palette-80-dark.png) sheets for these colors.

| ID | Color | Light | Dark |
| --- | --- | --- | --- |
| 51 | Watermelon | #FF7089 · #FF516F · #C6435F | #FF627D · #E94E6A · #B7405B |
| 52 | Papaya | #FF8F74 · #FF7755 · #C6604B | #FF8566 · #E97053 · #B75B48 |
| 53 | Apricot | #FFC483 · #FFB768 · #C69159 | #FFBE77 · #E9AA64 · #B78756 |
| 54 | Citron | #CFF561 · #C4F33E · #99BE39 | #CAF451 · #B4E13E · #8EB138 |
| 55 | Kiwi | #90E96D · #78E44D · #5FB345 | #86E75F · #6FD34B · #59A743 |
| 56 | Jade | #4BE0A6 · #24D992 · #1FAB79 | #3ADD9D · #22C98A · #1E9F73 |
| 57 | Aquamarine | #72EFDB · #53ECD3 · #43B9AB | #64EED7 · #4DDBC5 · #3FACA1 |
| 58 | Cyan | #38DFF3 · #0CD8F0 · #0DAAC1 | #24DCF2 · #0CC8E0 · #0D9EB5 |
| 59 | Surf | #67C5EF · #46B8EC · #3992BE | #59BFEE · #41ABDC · #3688B2 |
| 60 | Cornflower | #91ADFF · #799BFF · #607CCC | #86A5FF · #7091ED · #5974BF |
| 61 | Periwinkle | #A6A7F8 · #9394F7 · #7476C6 | #9E9FF8 · #878BE6 · #6C6FBA |
| 62 | Wisteria | #CB9BFF · #C085FF · #966BCC | #C691FF · #B07DED · #8B64BF |
| 63 | Hydrangea | #E7ADF2 · #E29BEF · #B07CC0 | #E5A5F1 · #CF91DF · #A374B4 |
| 64 | Peony | #FF8FCF · #FF76C4 · #C65F9F | #FF84CA · #E96FB8 · #B75A96 |
| 65 | Azalea | #FF59A9 · #FF3496 · #C62D7C | #FF48A1 · #E9338E · #B72C76 |
| 66 | Powder | #EEC5C6 · #EAB8BA · #B69298 | #ECBFC1 · #D6ABAF · #A9888F |
| 67 | Seashell | #F7DCC6 · #F5D4BA · #BEA798 | #F6D8C1 · #E0C5AF · #B09C8F |
| 68 | Pearl | #EBE7DD · #E7E2D6 · #B3B2AD | #E9E5DA · #D4D2C8 · #A7A5A3 |
| 69 | Frost | #DDEEF4 · #D5EAF2 · #A6B8C2 | #D9ECF3 · #C3D9E2 · #9AABB6 |
| 70 | Cloud | #D9D6F1 · #D1CDEE · #A3A2BF | #D6D2F0 · #C0BEDE · #9797B4 |
| 71 | Sage | #AFC3AB · #9EB698 · #7C907E | #A8BDA2 · #91A990 · #738777 |
| 72 | Eucalyptus | #83B8A9 · #68A996 · #53867C | #77B2A1 · #609E8E · #4E7E76 |
| 73 | Monsoon | #83ACB8 · #689AA9 · #537B8B | #77A4B2 · #60909F · #4E7383 |
| 74 | Denim | #7D8FB2 · #6076A1 · #4D5F85 | #7084AA · #596F98 · #485A7E |
| 75 | Heather | #AB96BC · #997FAD · #78668E | #A38CB5 · #8D77A3 · #706086 |
| 76 | Brick | #AB5F59 · #993C34 · #783332 | #A35048 · #8D3A35 · #703131 |
| 77 | Coffee | #775D55 · #593930 · #47312F | #6A4D45 · #523831 · #432F2E |
| 78 | Malachite | #3B6A5C · #104938 · #103D35 | #285B4C · #104638 · #103A34 |
| 79 | Midnight | #415072 · #172953 · #152549 | #2E3E64 · #162951 · #152447 |
| 80 | Aubergine | #6C4B6E · #4C234E · #3E2046 | #5E3960 · #47244C · #3A2044 |
