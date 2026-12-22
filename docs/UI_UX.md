# Interface requirements

Use live balances, saved colors, shared component dimensions and the interface typeface throughout. The [scope review](ROADMAP.md#personal-mvp-scope-review) governs release timing for the designs below. In the MVP use account and envelope cards, standard group ordering, temporary collapse state and manual warning navigation. Version 1.0 adds alternate views, manual ordering, saved collapsed groups, tags, transaction templates, tips, automatic rotation, savings comparison links, the spending donut chart and previous-month comparisons.

## Visual direction

**Baksik turnaround (Q926–Q946).** Retain the approved proportions, darker markings and mint tail stripe. Use a neutral expression with relaxed, symmetrical eyebrows on the model sheet. Make one forehead spot slightly smaller than the other. Keep the pair consistent as the head turns, allowing for occlusion in profile. Mix irregular open rosettes of different sizes with small solid flecks. Avoid perfect circles, large bean-shaped patches, even rows and mirrored patterns. Curve the tail to the side in the rear view to expose the back. Keep the limbs and tail distinct from the torso in each pose. Q944 approved the palette and coat pattern. Use soft, tapered contours to separate the forelimbs from the torso. In profile, keep the arm slim and let the shoulder blend into the torso without an enclosing arc. Use the [approved turnaround](design/baksik-turnaround-v10.png) for future illustrations.

**Baksik expressions (Q947–Q955).** Show heads only, facing forward, with expressive but restrained features. The [approved expression sheet](design/baksik-expressions-v1.png) follows the approved sequence — 01 neutral, 02 friendly smile, 03 delight, 04 pride, 05 surprise, 06 thoughtfulness, 07 curiosity, 08 shyness, 09 worry, 10 sadness, 11 concentration and 12 wink. Use all twelve drawings as approved, including 04 and 11.

**Baksik details (Q956–Q964).** Use pink paw pads. Let the tail pose reinforce the emotion. Keep the base character unclothed and add accessories only when the scene calls for them. The [approved paw study](design/baksik-paws-v1.png) shows an open paw, a fist, a pointing gesture and a grip on a coin and envelope.

**Tail poses (Q965–Q970).** The [approved tail sheet](design/baksik-tail-v1.png) shows neutral, delighted, curious, thoughtful, worried and sad poses. Use the approved turnaround for proportions and the expression sheet for faces.

Combine a modern financial dashboard with a friendly character. The [approved app icon](design/baksik-app-icon-v1.png) keeps the diagonal composition of the [original](../Baks-icon-diagonal.png) and updates Baksik to match the approved character. Pair a Nvelope wordmark with a graphic mark. Keep amounts easy to scan. Use concise neutral Russian labels and friendly informal singular phrasing in mascot tips.

**Baksik (Q919–Q925).** Follow the [MVP illustration inventory](ROADMAP.md#dedicated-interview-round--baksik-illustrations). Use the same transparent illustration in both themes. Use one shared neutral Baksik for all event and reaction artwork in the MVP. Convey each outcome through the message and available actions. Omit the mascot from routine creation, editing, deletion and confirmation dialogs. Expressions and messages must remain kind and nonjudgmental, including during deficits and overspending.

Offer manual switching between light and dark themes. Use balanced spacing and compact planning and history tables. Use folded-paper cards in the MVP. Version 1.0 adds switching between lists and cards.

Use consistent 1 px card outlines and matching corner radii across all pages, including Home. Use pale blue outlines with soft shadows in light mode and muted teal outlines with minimal shadows in dark mode.

Keep Baksik at the right of the daily allowance banner at the scale of the first concept. Retain the folded-paper envelope design. Increase margins and spacing between sections. Show each new Baksik scene directly in the approved interface mockup (Q973). The [Home preview](design/home-baksik-v2.png) shows Baksik dropping a gold coin into a mint envelope. The revised grip in the Home preview was accepted.

Let users choose three to six favorite envelopes for Home. Provide a link to the full collection. Increase spacing between panels while preserving the amount of information shown.

Use light variant B (Petrol with Marine accents). Pair mint navigation and navy text with a light off-white page background. Use soft gradients that echo the envelope colors, such as mint to sky blue on Baksik's banner. Keep tables and forms on solid backgrounds.

The [approved light palette](design/berry-pastel-light.png) uses a cool off-white page background (approximately `#F0F4F8`) and a pastel berry Leisure envelope with navy text. Approval covers colors only. Review the logo and alternative layouts separately.

Use a slate navy background, deep petrol navigation and mint highlights in dark mode. Preserve the banner gradient. Keep envelope fills subdued and balances legible. Use muted raspberry with white text for the sample Leisure envelope in dark mode.

Use berry for expense amounts. Each envelope color has a pastel light variant and a deeper dark variant. Switch shades automatically with the theme while retaining the user's color selection.

Use the [revised dark palette](design/berry-revised-dark.png) as the working reference. Verify expense text contrast at actual sizes during implementation and adjust shades as needed. Avoid pale pink amounts.

Keep both palettes shown in the [interactive comparison](design/theme-review.html) as the working colors until the owner reviews them in the application (D232). Open the local HTML file in a browser to compare both themes or inspect one at a time. It reads the [shared CSS](../static/shared/theme.css) directly. Light is the default. Set `data-theme="dark"` to switch. Expense text and envelope fills have independent colors. The Leisure swatch illustrates the palette only. The sample data, layout and theme switch are confined to the preview.

### Desktop shell (D233)

The [approved desktop layout](design/desktop-shell-v1.png) places the logo before eight horizontal links: Главная, Счета, Конверты, Операции, Планирование, Накопления, Аналитика and Настройки. Highlight the current section. On Home, place the title and month selector on the left of the second row, with the theme switch and notifications on the right. The sample financial content is illustrative.

### Mobile navigation (D234)

Use [option Б, the center preview](design/mobile-navigation-options-v1.png). Keep a fixed bottom bar with icons above the labels Главная, Счета, Конверты, Операции and Ещё. Highlight the active section. “Ещё” opens Планирование, Накопления, Аналитика and Настройки.

### Shell review scope (stages 3.3–3.4)

The [shared template](../templates/shared/shell.html) uses the [theme variables](../static/shared/theme.css) and local Manrope and Fredoka fonts. At widths below 1140 CSS pixels the navigation moves to the bottom. The Home month selector resets on navigation or reload. Each section renders the signed-in user's saved theme on page load. Changes on another device appear on the next page load. The bell opens an empty notification panel.

Home and Settings retain the temporary profile actions. The other six protected sections show placeholders. No sample financial data is created.

### Shared controls (D237)

Use the [approved light and dark reference](design/shared-controls-v1.png) for buttons, inputs, selects, checkboxes, radio buttons and switches. Use filled primary buttons, outlined secondary buttons, berry outlines for deletion and muted disabled states. Place labels above fields and errors below them. Highlight focus and right-align monetary amounts. Keep logo 14B in both themes.

Stage 3.5 uses a 44 px minimum height for buttons and fields, 12 px corners, 16 px base text and 14 px labels and errors at default zoom. The owner accepted the button appearance during the stage 3.5 browser review.

Load [controls.css](../static/shared/controls.css) after the theme variables. Use `.btn` for primary actions and add `.btn-secondary` or `.btn-danger` for variants. Wrap a native checkbox or radio and its label text in `label.choice`. Set `role="switch"` on a checkbox for an on/off setting.

Pass a bound Django field to [shared/field.html](../templates/shared/field.html). The optional `icon` names a symbol from [shared/icons.html](../templates/shared/icons.html). For ruble fields, `money=True` aligns the input and displays ₽ outside the submitted value. The form defines parsing and validation. Sign-in uses the light palette. Password changes use the signed-in user's theme.

### Approved logo

Keep the approved [concept 14 silhouette](design/logo-concepts-04.png), combining the gold coin from [11 and the envelope from 13](design/logo-concepts-03.png). Favor petrol and darken the pale mint envelope in dark mode.

Use [14B, bottom row](design/logo-14-comparison.png) in both themes. Keep the subtle gradient, diagonal paper folds, darker teal in dark mode and gold coin. Verify the mark at actual navigation size during implementation.

Set the Nvelope wordmark in Fredoka 700 at normal width (100), paired with mark 14B in both themes. See row B of the [font specimen](design/logo-font-specimen.png) for the actual lettering. The [sidebar comparison](design/logo-sidebar-01-fredoka.png) approximates it. Use Manrope as the provisional interface typeface (D231). Review sizes and weights at actual scale on desktop and mobile.

### Desktop Home

Use two columns on wide screens with generous spacing. Place all eight sections in a full-width top bar with an icon beside each label. Show the five latest transactions and a “Все операции” button opening the full history. Limit row text to the category and amount. Omit dates and account names on Home. The Operations section will carry the details.

Use the [approved combined layout](design/home-combined.png). Place the daily allowance and quick actions beside the monthly summary. Run one row of favorites across both columns. Below it, place recent activity and savings on the left and upcoming payments on the right. Place a shortfall warning directly above payments when applicable.

Let users select up to three savings goals for Home and open “Все накопления”. With fewer than three selected goals, show only the selected goals and an “Добавить цель” button below them. Omit empty goal cards. See the [dark Home preview](design/home-dark.png) for two goals. Show up to five upcoming payments, earliest due first, and link to “Все платежи”.

Use one shared grid with two equal-width columns, consistent outer edges and the same column gap in every row. The favorites panel spans both columns. The daily allowance card including its quick actions and the monthly summary must share top and bottom edges. Keep the approved generous vertical spacing.

Gear buttons beside favorites and savings open their selection dialogs. Allow adding, removing and replacing favorites and choosing which goals appear. Enable drag-and-drop only while editing the corresponding group.

Use six fixed slots. Each unused slot shows a neutral envelope with a centered plus and no visible label, as in the [five-favorite preview](design/home-five-favorites.png). Give the control an accessible name. The plus opens a [searchable picker](design/home-dark-picker.png) of envelopes outside favorites with a “Создать конверт” action.

Selecting a filled envelope opens a [centered details dialog](design/home-dark-details.png) over the entire page, including navigation. Show the balance, linked transaction history and actions “Пополнить”, “Перераспределить” and “Добавить расход”.

The [light](design/home-five-favorites.png) and [dark](design/home-dark.png) Home designs are approved. The [dark Home warning](design/home-dark-amber.png) is approved (Q1018). It uses a dark surface with an amber icon and left stripe. The approved 14B mark takes precedence over logo variations in previews.

### Modal dialogs

Keep the mint outline and dim the full page, including navigation. Support dismissal via the close button, a backdrop click or Escape. If there are unsaved changes, ask before discarding them. Canceling dismissal preserves the open dialog and all edits.

**Q1011–Q1020.** Center dialogs and size them to their content. In long forms, pin the header and footer and scroll only the body. Put “Отмена” on the left and the primary action on the right. Use a deep berry fill (`#983054`) with white text for the final delete confirmation.

Follow the approved [dialogs](design/shared-dialogs-berry.png) and [feedback](design/shared-feedback-berry.png) for component styling only (D238). Keep the existing navigation. Show validation messages below affected fields. Use berry for error text, invalid field outlines and deletion icons (`#9C305A` in light mode, `#FF658F` in dark mode). While saving, disable repeat submission and show a loading indicator. On failure, keep the form open with all entries intact and allow retry.

Show success feedback in the bottom right for three seconds. Use green for success, amber for warnings and berry for errors. Keep contextual financial warnings on the relevant page until the underlying issue is resolved, even after a successful action. Retain the specific envelope status colors.

The first use of the [shared dialog](../templates/shared/dialog.html) is password change on Home and Settings. The link still opens a standalone form without JavaScript. Canceling the [discard confirmation](../templates/shared/confirm.html) keeps the draft. Discarding or successfully saving clears the fields. On mobile, position the three-second success notice above the bottom navigation. Destructive confirmations and financial warnings are exercised with test data until their features ship.

### Envelopes

Group envelopes under collapsible headings for required, everyday, discretionary, savings and reserve envelopes. Default to cards and remember the user's last choice of cards or list. Show total allocated, unallocated funds, required top-up against the plan and funds in savings. Offer “Создать конверт”, “Распределить” and “Перераспределить”.

Show the icon, name, prominent current balance, monthly plan, spending to date, spending progress and a favorite star on spending cards. Search by name, filter by type, tags, favorites and balance status, and sort by name, balance or custom order.

Prefer compact cards with small envelope icons. Keep the count and total balance visible in each group heading even when collapsed. Combine savings and reserves in one summary line while showing separate balances in the sidebar. Place Baksik beside prioritized warnings in the summary. Version 1.0 adds optional tips. Both views share the same favorites.

Spending percentages show the share of the monthly plan spent. Goal progress shows how much has been saved toward a target. Opening an envelope here extends the Home dialog with editing, archiving and full movement history.

Keep the [grouped table](design/envelopes-list-v2.png) with numeric spending percentages and progress bars for targets. Use the intermediate card layout with compact spending text in [light](design/envelopes-light.png) and [dark](design/envelopes-dark.png) themes. Keep the balance prominent. Under the name show “Потрачено 0 из 5 000 ₽ · 0%”. Without a monthly plan, show only the balance and spent amount, e.g. “Потрачено 0 ₽”. Omit the denominator and percentage.

For the full overview, stack groups vertically with three equal columns on wide screens. Additional envelopes add rows. Keep incomplete rows left aligned and preserve the size and shape of the shared envelope icon across cards. Use a soft gradient behind Baksik.

Use the [approved group sidebar and cards](design/envelopes-sidebar-v2.png) below the full-width banner. Keep the main navigation at the top. Show “Все” and five groups with balances. Keep group collapse controls in the full overview. Reuse the [Home](design/home-five-favorites.png) banner gradient and spacing between panels. Preserve the existing Envelopes banner height. Use white pictograms on uniform envelope icons and label the combined savings and reserve balance “Отложено”.

The [savings presentation](design/envelopes-savings.png) and [dark everyday cards](design/envelopes-everyday-dark.png) are approved. Keep the thin dark-theme outlines. Both views share the banner, sticky group sidebar and toolbar. Switching views preserves the selected group, search query, filters, sort order and favorites. Preserve each envelope's chosen icon and color across views despite illustration differences.

Keep group backgrounds and equal card dimensions across groups at a given viewport size. Avoid an empty row for optional statuses. The [approved card layout](design/envelopes-inline.png) places status beside the balance and progress beside the target. The two-column detail illustrates card contents only. Retain three columns on wide screens.

Use the approved [light](design/envelopes-overview-light.png) and [dark](design/envelopes-overview-dark.png) overviews as the current references. Wrap names to two lines, then use an ellipsis. Reveal the full name on hover and in details. Show the full amount, reducing its type size only within readable limits. If the warning cannot fit beside the amount, replace its text with a colored icon. Show the explanation on hover or activation.

Use the [approved list spacing](design/envelopes-list-v4.png) with separate spending and goal column headings. The list uses dashes for missing plan and percentage values and keeps actual spending visible.

With multiple warnings, advance every eight seconds, pause on hover and offer manual navigation and pause. Hide rotation controls for a single message.

Offer one action to collapse or expand all five fixed groups. Empty groups retain their heading, zero total and “Создать конверт” action. Use tags for custom groupings.

Baksik shows one message. Prioritize negative balances, then shortfalls for upcoming required payments, spending above plan, unallocated funds and finally tips or achievements. Automatically rotate multiple warnings in priority order in the same space. Omit the “Все предупреждения” link.

Remember each group's collapsed state across visits. In edit mode, allow dragging whole groups and reordering envelopes within their own groups. Keep active envelopes with zero balances visible. Omit a hide-zero filter. When a user tries to add a seventh favorite, open a dialog listing the six current favorites and let the user choose which to replace. Canceling keeps the selection intact.

Use the [four approved statuses](design/envelopes-states.png) with icons and labels. Amber indicates a funding gap, berry indicates spending above plan, red indicates a negative balance and green indicates a reached goal. When both overspending and a negative balance apply, prioritize the deficit on the card and show both in details.

Use Baksik with a calculator on Envelopes. The [updated scene](design/envelopes-baksik-v1.png) is an illustration reference only. Use the approved group sidebar and combined “Отложено” total for the actual layout. With no warnings, show only the illustration in the MVP. Version 1.0 may show a brief tip when enabled. Turning off tips keeps Baksik and important financial warnings visible. Track artwork in the [dedicated interview round](ROADMAP.md#dedicated-interview-round--baksik-illustrations).

### Create and edit envelopes

Open a centered dialog above the dimmed page. Require a name, type, icon and color. Briefly explain each type and preselect the originating group when applicable. Start with no icon or color selected. Offer a broad curated palette without custom colors. Generate the folded envelope gradient and theme variants from the chosen color. Update the preview as the user edits.

Offer optional linked categories, tags, description and favorite status. Keep monthly planning separate. For savings goals require the target amount and offer a deadline. Follow the [creation and editing rules](BUSINESS_LOGIC.md#envelope-creation-and-editing) for conflicts and type changes. Offer “Создать” and “Создать и пополнить”.

Use two columns with fields on the left and appearance and preview on the right. Group all 80 colors by hue. Different envelopes may share an icon and color. Disable both creation actions until all required fields are complete and explain what is missing. Reuse the overview card component in the preview, including its rectangular envelope, proportions, pictogram, gradient, spacing and inline goal progress.

Keep all [40 original colors](design/envelope-palette.md), their saturation, eight groups and automatic theme variants. Add new shades without replacing existing ones.

**Q804–Q808.** Keep the ten warm and pastel additions. Share the expanded palette across envelopes, accounts, expense categories and income sources. Use the same pictogram style for every color in both themes.

Use the [shared palette](design/envelope-palette.md) and a consistent thin dark outline around white pictograms. Show all 80 colors in 10 columns and 8 rows on desktop. Show names on hover and keyboard focus. Omit printed labels, numbers and hex codes. The [light](design/create-palette-80-light.png) and [dark](design/create-palette-80-dark.png) mockups show a manual selection. The six icon shortcuts are illustrative.

**Q814–Q817, Q819–Q823.** Share the full icon library across envelopes, accounts, expense categories and income sources. Scroll through 15 named groups in the MVP. Defer keyword and synonym search until after the MVP. Use uniform rounded strokes in the theme’s foreground color in the library. On colored envelopes use white strokes with the approved dark outline. Omit visible names and numbers for individual icons. Give each control an accessible name.

**Group order.** Home and housing, food and drink, transport, health and medicine, beauty and personal care, clothing and accessories, family and children, pets, entertainment and hobbies, travel, education and work, technology and communications, finance and banking, gifts and celebrations, nature and sports.

**Q818 resolved by Q916.** Use a single “Выбрать иконку” control that displays the confirmed icon. Omit recent shortcuts.

**Q824–Q826.** Number and label icons on review sheets only. Keep the product picker free of visible per-icon names and numbers. Choose the size of each group separately.

**Group 1 · Home and housing approved (Q827).** All 24 icons, including the revised chair, are approved. [Light](design/icons-home-review-light.png) and [dark](design/icons-home-review-dark.png) sheets. [SVG symbols](design/icons-home.svg).

**Group 2 · Food and drink (Q828–Q833, Q838).** All 40 approved. Slot 39 uses the packet of chips (39A).

| Food and drink | Light | Dark |
| --- | --- | --- |
| 01–40 [SVG symbols](design/icons-food.svg) | [Light](design/icons-food-approved-light.png) | [Dark](design/icons-food-approved-dark.png) |


**Group 3 · Transport (Q834–Q836, Q839).** All 29 [SVG symbols](design/icons-transport.svg) approved.

| Transport | Light | Dark |
| --- | --- | --- |
| 01–12 Vehicles and car costs | [Light](design/icons-transport-1-light.png) | [Dark](design/icons-transport-1-dark.png) |
| 13–24 Public transport and other modes | [Light](design/icons-transport-2-light.png) | [Dark](design/icons-transport-2-dark.png) |
| 25–29 Car sharing, car insurance, fine, tow truck and garage | [Light](design/icons-transport-3-light.png) | [Dark](design/icons-transport-3-dark.png) |

**Group 4 · Health and medicine (Q837, Q840–Q842, Q844, Q849).** All 32 [SVG symbols](design/icons-health.svg) approved, including the revised contact lens, braces and massage drawings.

| Health and medicine | Light | Dark |
| --- | --- | --- |
| 01–12 | [Light](design/icons-health-1-light.png) | [Dark](design/icons-health-1-dark.png) |
| 13–24 | [Light](design/icons-health-2-light.png) | [Dark](design/icons-health-2-dark.png) |
| 25–32 | [Light](design/icons-health-3-v2-light.png) | [Dark](design/icons-health-3-v2-dark.png) |
| Revised 25–27 | [Light](design/icons-health-review-light.png) | [Dark](design/icons-health-review-dark.png) |

**Group 5 · Beauty and personal care (Q843, Q845–Q847, Q850–Q851, Q856).** All 29 remaining [SVG symbols](design/icons-beauty.svg) approved. Review numbers 29, 31 and 32 were removed. Deodorant retains review number 30.

| Beauty and personal care | Light | Dark |
| --- | --- | --- |
| 01–12 Hair, shaving and makeup | [Light](design/icons-beauty-1-v2-light.png) | [Dark](design/icons-beauty-1-v2-dark.png) |
| 13–24 Nails, fragrance, skin and body care | [Light](design/icons-beauty-2-v3-light.png) | [Dark](design/icons-beauty-2-v3-dark.png) |
| 25–28 and 30 | [Light](design/icons-beauty-final-additions-light.png) | [Dark](design/icons-beauty-final-additions-dark.png) |


**Group 6 · Clothing and accessories (Q848, Q852–Q854, Q857, Q862).** All 36 [SVG symbols](design/icons-clothing.svg) approved.

| Clothing and accessories | Light | Dark |
| --- | --- | --- |
| 01–12 Clothing | [Light](design/icons-clothing-1-light.png) | [Dark](design/icons-clothing-1-dark.png) |
| 13–24 Footwear and accessories | [Light](design/icons-clothing-2-light.png) | [Dark](design/icons-clothing-2-dark.png) |
| 25–36 Additions | [Light](design/icons-clothing-3-v2-light.png) | [Dark](design/icons-clothing-3-v2-dark.png) |
| Revised 25, 30, 32, 33 and 36 | [Light](design/icons-clothing-review-light.png) | [Dark](design/icons-clothing-review-dark.png) |

**Group 7 · Family and children (Q855, Q858–Q860, Q863).** All 32 [SVG symbols](design/icons-family.svg) approved.

| Family and children | Light | Dark |
| --- | --- | --- |
| 01–12 Family and baby care | [Light](design/icons-family-1-light.png) | [Dark](design/icons-family-1-dark.png) |
| 13–24 Play, school and pocket money | [Light](design/icons-family-2-light.png) | [Dark](design/icons-family-2-dark.png) |
| 25–32 Additions | [Light](design/icons-family-3-light.png) | [Dark](design/icons-family-3-dark.png) |

**Group 8 · Pets (Q861, Q864–Q866, Q868–Q869).** All 32 [SVG symbols](design/icons-pets.svg) approved. Slot 01 uses paw 01A.

| Pets | Light | Dark |
| --- | --- | --- |
| 01–12 Animals | [Light](design/icons-pets-1-v2-light.png) | [Dark](design/icons-pets-1-v2-dark.png) |
| 13–24 Care and supplies | [Light](design/icons-pets-2-light.png) | [Dark](design/icons-pets-2-dark.png) |
| 25–32 Additions | [Light](design/icons-pets-3-light.png) | [Dark](design/icons-pets-3-dark.png) |


**Group 9 · Entertainment and hobbies (Q867, Q870–Q872, Q874, Q879).** All 33 remaining [SVG symbols](design/icons-hobbies.svg) approved. Removed review numbers 27, 30 and 31. Embroidery retains number 32.

| Entertainment and hobbies | Light | Dark |
| --- | --- | --- |
| 01–12 Entertainment | [Light](design/icons-hobbies-1-light.png) | [Dark](design/icons-hobbies-1-dark.png) |
| 13–24 Hobbies | [Light](design/icons-hobbies-2-light.png) | [Dark](design/icons-hobbies-2-dark.png) |
| 25–26, 28–29 and 32–36 | [Light](design/icons-hobbies-final-light.png) | [Dark](design/icons-hobbies-final-dark.png) |


**Group 10 · Travel (Q873, Q875–Q877, Q880, Q885).** All 32 [SVG symbols](design/icons-travel.svg) approved. Slot 27 uses skier 27A.

| Travel | Light | Dark |
| --- | --- | --- |
| 01–12 Documents, luggage and navigation | [Light](design/icons-travel-1-light.png) | [Dark](design/icons-travel-1-dark.png) |
| 13–24 Accommodation and activities | [Light](design/icons-travel-2-light.png) | [Dark](design/icons-travel-2-dark.png) |
| 25–32 Additions | [Light](design/icons-travel-3-v2-light.png) | [Dark](design/icons-travel-3-v2-dark.png) |


**Group 11 · Education and work (Q878, Q881–Q883, Q886).** All 31 [SVG symbols](design/icons-education.svg) approved. Keep children’s activities in Family and children.

| Education and work | Light | Dark |
| --- | --- | --- |
| 01–12 Education | [Light](design/icons-education-1-light.png) | [Dark](design/icons-education-1-dark.png) |
| 13–24 Work | [Light](design/icons-education-2-light.png) | [Dark](design/icons-education-2-dark.png) |
| 25–31 Additions | [Light](design/icons-education-3-light.png) | [Dark](design/icons-education-3-dark.png) |

**Group 12 · Technology and communications (Q884, Q887–Q889, Q891, Q896).** All 32 [SVG symbols](design/icons-tech.svg) approved, including the revised e-reader and smart speaker.

| Technology and communications | Light | Dark |
| --- | --- | --- |
| 01–12 Devices | [Light](design/icons-tech-1-light.png) | [Dark](design/icons-tech-1-dark.png) |
| 13–24 Connectivity, services and accessories | [Light](design/icons-tech-2-light.png) | [Dark](design/icons-tech-2-dark.png) |
| 25–32 Additions | [Light](design/icons-tech-3-v2-light.png) | [Dark](design/icons-tech-3-v2-dark.png) |
| Revised 28 and 29 with Finance 21 | [Light](design/icons-tech-finance-review-light.png) | [Dark](design/icons-tech-finance-review-dark.png) |

**Group 13 · Finance and banking (Q890, Q892–Q894, Q896–Q897, Q902).** All 32 [SVG symbols](design/icons-finance.svg) approved. Slot 31 uses the ruble on a cushion (31B).

| Finance and banking | Light | Dark |
| --- | --- | --- |
| 01–12 Money and payments | [Light](design/icons-finance-1-light.png) | [Dark](design/icons-finance-1-dark.png) |
| 13–24 Savings, borrowing and bills | [Light](design/icons-finance-2-v2-light.png) | [Dark](design/icons-finance-2-v2-dark.png) |
| Revised 21 with Technology 28 and 29 | [Light](design/icons-tech-finance-review-light.png) | [Dark](design/icons-tech-finance-review-dark.png) |
| 25–32 Additions | [Light](design/icons-finance-3-v2-light.png) | [Dark](design/icons-finance-3-v2-dark.png) |


**Group 14 · Gifts and celebrations (Q895, Q898–Q900, Q903–Q904).** All 32 [SVG symbols](design/icons-gifts.svg) approved, including the revised surprise and balloons.

| Gifts and celebrations | Light | Dark |
| --- | --- | --- |
| 01–12 Gifts | [Light](design/icons-gifts-1-v2-light.png) | [Dark](design/icons-gifts-1-v2-dark.png) |
| 13–24 Celebrations | [Light](design/icons-gifts-2-v2-light.png) | [Dark](design/icons-gifts-2-v2-dark.png) |
| Revised 12 and 14 | [Light](design/icons-gifts-review-light.png) | [Dark](design/icons-gifts-review-dark.png) |
| 25–32 Additions | [Light](design/icons-gifts-3-light.png) | [Dark](design/icons-gifts-3-dark.png) |

**Group 15 · Nature and sports (Q901, Q905–Q907, Q909).** All 36 [SVG symbols](design/icons-nature.svg) approved.

| Nature and sports | Light | Dark |
| --- | --- | --- |
| 01–12 Nature and outdoor activities | [Light](design/icons-nature-1-light.png) | [Dark](design/icons-nature-1-dark.png) |
| 13–24 Sports | [Light](design/icons-nature-2-light.png) | [Dark](design/icons-nature-2-dark.png) |
| 25–36 Additions | [Light](design/icons-nature-3-light.png) | [Dark](design/icons-nature-3-dark.png) |

**Desktop icon picker (Q909–Q917).** All 482 icons in 15 groups are approved. Use layout A. Keep the title, left navigation and bottom actions fixed while the continuous eight-column grid scrolls. Selecting a group scrolls to its heading.

| Desktop layout | Light | Dark |
| --- | --- | --- |
| Approved layout A | [Light](design/icons-layout-wide-light.png) | [Dark](design/icons-layout-wide-dark.png) |

**Mobile icon picker (provisionally approved, stage 3.8).** Use five columns and a group dropdown above the grid. Selecting a group scrolls to its heading. Keep the title, dropdown and actions fixed while the icon list scrolls. Use the same selection and confirmation behavior as on desktop. Revisit the layout after testing it in the application.


Highlight the pending selection with a mint background, outline and checkmark. Apply it only on “Выбрать”. Cancel discards the pending change. Reopening scrolls to the confirmed icon and highlights it.

Use [IconField](../shared/icons.py) on a Django form, render the field with its label and include `{{ form.media }}` after the theme stylesheet. Set the initial value to the saved symbol ID when editing. The [catalogue](../shared/icons.json) supplies the group, accessible name and SVG path. Use the validated ID to look up the symbol in `ICONS_BY_ID`. A group change only navigates the list. Only a confirmed icon change marks the parent dialog as edited.

Required, everyday and discretionary envelopes can link multiple scheduled payments, including new ones created from this flow.

Light references include [icon picker](design/picker-icons.png), [categories](design/picker-categories.png) and [payments](design/picker-payments.png). The MVP omits the search field in both icon picker references.

**Approved dark dialogs.** See [everyday](design/create-everyday-dark.png), [required](design/create-required-dark.png), [savings](design/create-savings-dark.png), [icons](design/picker-icons-dark.png), [categories](design/picker-categories-dark.png) and [payments](design/picker-payments-dark.png).

Show current envelope assignments in the category picker. Select all children when selecting a parent and allow individual exclusions. Show a partial selection when appropriate. Use “Платежи” with a selected count and monthly total. List one-time payments separately. Preserve the draft during payment creation and return to the picker with the new payment selected. If creation of the envelope is canceled, ask whether to retain the new payment without a link.

### Editing and archive review

Prefill the creation form for editing. Show actual spending and the read-only balance in the preview. Offer “Отмена” and “Сохранить изменения”. Confirm [type changes](BUSINESS_LOGIC.md#envelope-creation-and-editing) before applying them. Hide deletion unless the envelope qualifies under [archiving rules](BUSINESS_LOGIC.md#archiving).

Before a type change show today's available amount before and after the change. For an eligible deletion require a short confirmation explaining that deletion is irreversible.

Keep “Архив” and its count at the bottom of the sidebar even at zero. Use a searchable table with archive dates and a restore action. Opening a row shows movement history with filters and links to transaction details. Show a name warning and replacement field only on conflict. In the empty state show “Здесь будут храниться архивные конверты” without artwork in the MVP.

Offer unallocated funds, a single envelope or a split across multiple envelopes for a positive balance. Confirm the full reallocation and archive together. Show the allowance before and after reallocation.

| Q333 design references | Light | Dark |
| --- | --- | --- |
| Edit | [Light](design/envelope-edit-light.png) | [Dark](design/envelope-edit-dark.png) |
| Type change | [Light](design/envelope-change-light.png) | [Dark](design/envelope-change-dark.png) |
| Remaining funds | [Light](design/envelope-archive-funds-light.png) | [Dark](design/envelope-archive-funds-dark.png) |
| Archive | [Light](design/envelope-archive-light.png) | [Dark](design/envelope-archive-dark.png) |
| Restore | [Light](design/envelope-restore-light.png) | [Dark](design/envelope-restore-dark.png) |

Use the same saved pictogram throughout. Progress fills must match their numeric labels even where the illustrations differ.

## Personal MVP

Use Russian labels, dates in DD.MM.YYYY format and RUB amounts such as 125 000,50 ₽. The eight sections are Home, Accounts, Envelopes, Transactions, Planning, Savings, Analytics and Settings. Place commitments under Planning and categories under Settings.

Home shows total account funds, monthly income and expenses, today's allowance and usage, upcoming payments and warnings, envelope balances, savings progress and recent transactions. Provide quick actions for expense, income, transfer and allocation.

The following views span multiple releases. See the [MVP requirements](PRD.md) for the initial scope.

## What the user needs to see

| View | Key information and actions |
| --- | --- |
| Dashboard | Total funds in accounts, period income and expenses, available budget, savings progress, recent transactions and upcoming bills. |
| Accounts | Drag to reorder within type groups, toggle balance visibility and choose a default account for new transactions. Support cards and list views, both grouped by account type. Show per-account history and a balance chart in details. |
| Today | One shared daily allowance, spent amount, remaining amount, progress and remaining days. Show the excess as a negative balance with a text warning. |
| Monthly plan | Income by source and expenses by category with plan, actual and variance columns. Show potential savings and a separate contribution plan. |
| Envelopes | Show the monthly plan, spending to date, current balance and suggested top-up during allocation. Support manual reallocation and overspending alerts. |
| Goals | Opening balance, contribution plan, actual deposits, withdrawals, closing balance, target and progress. Include a history and optional deadline. |
| Analytics | Period comparisons, annual overview, spending breakdown, income and savings trends. |
| Notifications | Spending warnings, commitment reminders, shortfalls and suggested actions. |

## Savings overview

Keep both top cards pinned while scrolling. The left card shows total savings, the goal and reserve subtotals and Baksik. The right card shows monthly contributions, usage, net growth and plan fulfillment. Show the designated emergency fund in its own full-width card. Omit the card when none is designated. Show the deadline and recommended monthly contribution for dated goals. Use compact rows for reserves without targets and progress bars for reserves with targets.

[Light](design/savings-overview-light-v3.png) and [dark](design/savings-overview-dark-v2.png) layouts with the shared “Добавить” action. The [approved Savings preview](design/savings-baksik-v1.png) shows Baksik putting a coin into a piggy bank. For a past month show closing balances and that month’s results. Cap the bar fill at 100% and retain the actual percentage above 100%. Without a plan, hide the bar and keep the three monthly figures. Show negative net growth in red with a minus sign and leave the bar empty when a plan exists.

Show “Всего накоплено”, “На накопительных целях”, “В резервах”, “Внесено за месяц” and “Использовано за месяц” above a single page. Display “Финансовая подушка” first when designated, followed by “Накопительные цели” and “Остальные резервы”. Follow the [savings and reserve rules](BUSINESS_LOGIC.md#savings-and-reserves).

Offer a goal or reserve under “Добавить” and reuse the corresponding envelope form. Show the resulting envelope in both views. Allow the user to designate a reserve as the emergency fund. “Пополнить” preselects the destination in the existing allocation or reallocation flow.

Show “Чистый прирост” alongside monthly contributions and usage. Compare net growth with the monthly plan under the [savings rules](BUSINESS_LOGIC.md#savings-and-reserves). Before spending or reallocating emergency funds, require an additional confirmation showing the amount taken, balance afterward and revised percentage of the target reached.

Show each goal's net monthly growth as its actual result against plan, including progress above 100%. In allocation, keep “Внесено за месяц” as gross contributions and calculate “К пополнению” from the [remaining individual shortfall](BUSINESS_LOGIC.md#suggested-envelope-funding).

## Monthly planning

**Q740–Q745.** Keep the three stacked tables from the [first draft](design/planning-draft-light.png). The five-column summary was too dense. Expand spending groups by default. Keep borders around plan amounts, including calculated totals. Name the previous month in the copy action, for example “Скопировать апрель”. In savings show “Накоплено”, “Цель”, “Рекомендация” and “План”. Add “Факт” once the month starts.

**Q746–Q750.** Reserve a full banner for Baksik. Omit “Как рассчитано”. Keep the section totals beside their headings and provisionally retain the row spacing and hierarchy from the [second draft](design/planning-draft-light-v2.png). Selecting an outlined spending group subtotal reveals its categories for manual edits. Recalculate the subtotal from those edits without redistributing amounts automatically.

Keep the banner with Baksik pinned while the tables scroll. Show “Остаток по плану” on the left and “Можно отложить” for planned savings capacity. When the planned remainder is negative, change the left label to “Дефицит по плану” and show its amount in red. The [updated light draft](design/planning-draft-light-v4.png) uses the approved labels. The [approved Planning preview](design/planning-baksik-v1.png) shows Baksik marking a desk calendar with a pencil.

[Dark planning draft](design/planning-draft-dark.png). Keep the same layout after approval and show “Утверждён”. Keep the approved plan figures in the banner throughout the month. Display zero for “Можно отложить” if planned expenses exceed expected income. Remove input outlines from locked plan amounts when the 48-hour correction window ends. Keep the actuals and variances in the tables.

The [revised current month](design/planning-approved-light-v2.png) shows the plan after corrections close. Use “План”, “Факт” and “Разница” for income. Show excess income in green and leave a shortfall neutral during the month. Highlight each overspent category in red even if its group has funds left. Show “Можно изменить до 3 мая, 14:30” with the actual deadline beside “Утверждён” during the correction window. At expiry hide the deadline and the savings recommendation column.

Keep the month's plan and payment management on one screen without separate tabs. Refresh both banner figures and the income, expense and savings totals in the table headings as the draft changes. Use the [planning rules](BUSINESS_LOGIC.md#planning-and-savings).

Stack income by source, expenses by category and savings contributions by goal in that order. Group expenses into “Обязательные”, “Повседневные” and “Необязательные” with subtotals. Allow entry at category level or by subcategory. Include the month's scheduled payments automatically. Save draft edits across visits. Show a shortfall warning at approval and allow the user to proceed.

On a blank plan show all active expense categories with empty amount fields and include existing scheduled payments. Expand a category to create, edit and confirm payments with due dates. Keep the entered category target visible when scheduled amounts exceed it. Use the parent category directly when no subcategory is selected. Omit a synthetic “Без детализации” row.

Expand income sources to show dated payouts with planned and received amounts. Support monthly estimates for sources without dated payouts. Include all active savings and reserve envelopes in the savings table. Show current savings, target where applicable, planned and actual monthly contributions and a recommended monthly contribution for goals with a deadline. Use net growth for the overall monthly savings plan comparison.

When copying into a draft, populate blank fields and retain explicit zeros. Show calculated totals for categories planned by subcategory and sources planned by dated payout. Use manual amounts for undetailed categories and unscheduled income. Show “Черновик” until approval and keep transaction entry and allocation available. Use “Нераспределено” for funds available now. Follow the [planning rules](BUSINESS_LOGIC.md#planning-and-savings) for recommendations and the planned remainder.

Once the month starts, display planned and actual amounts with the corresponding variance in the same tables. Calculate actuals from recorded activity. Show “План”, “Факт” and “Остаток” for expenses and highlight overspending in red.

## Plan approval and allowance settings

Allow skipping income setup. For each source, ask for a name and frequency. Make expected amounts optional. Recommend a mode using the [daily allowance rules](BUSINESS_LOGIC.md). Daily and irregular earners can enter receipts later with the original date. Do not prompt them to fill days without entries.

Offer explicit approval from the draft with a warning and show the correction deadline. After approval, use Home or Transactions for one-time expense entry. Omit “+ Расход” from Planning. Show the unplanned total and mark newly encountered spending categories as outside the plan.

Offer month-end and payday modes at first use. Calendar mode needs no payout dates. In payday mode start with one date, offer additional payouts and let users select which affect the allowance. Group salary and advance under one source by default. In Settings allow a change effective today, next month or on a chosen date. Show today's available amount in whole rubles on Home and kopecks in details. Show overspending separately when available funds are exhausted.

## Funding suggestions

After an eligible receipt at or above 1,000 RUB (configurable in version 1.0), show the receipt, previous unallocated funds, combined available amount and required top-up. Offer “Распределить сейчас” and “Позже”.

Use a dedicated page under Envelopes with top navigation, a return link and a table with collapsible groups. Show envelope, monthly plan, spending, current balance, suggested top-up, editable allocation and projected balance. Offer “Заполнить обязательные”. Version 1.0 adds per-group “Заполнить по плану”. Show how much an override exceeds the suggestion.

Update available funds, draft allocations, remainder, mandatory funding gap, estimated savings capacity and today's available amount before and after the draft. Follow the [financial rules](BUSINESS_LOGIC.md#suggested-envelope-funding).

**Q355 initial previews.** [Receipt](design/allocation-income.png), [initial table](design/allocation-start.png), [required payments](design/allocation-required.png), [complete draft](design/allocation-full.png), [shortfall](design/allocation-shortfall.png) and [confirmation](design/allocation-review.png). Baksik with the calculator is temporary.

**Q356–Q366 accepted behavior.** Use the approved general layout and adjust spacing if necessary during implementation. For spending groups use “Конверт”, “План на месяц”, “Потрачено”, “Сейчас”, “К пополнению”, “Распределить” and “После распределения”. For savings use “План взноса” and “Внесено за месяц” in the plan and activity columns. Omit favorite controls on this page. Suggestions are informational. Users enter amounts manually or trigger group fills. Allow clearing an individual field, resetting a group and resetting all with confirmation. Group fills preserve manually entered values, including explicit zeros, unless the user explicitly chooses to overwrite them.

Keep the available, allocated and remaining totals visible in a compact pinned summary without Baksik as the user scrolls. Highlight a negative draft remainder and the excess in berry and disable the review action. On review, summarize the totals per group. Leaving the page ends the MVP draft. Version 1.0 saves entries on departure, rechecks balances on return and offers to resume or start over.

**Q368–Q372 approved previews.** [Light theme](design/allocation-light-v2.png), [over-allocation](design/allocation-overage.png), [pinned summary](design/allocation-sticky.png) and [dark theme](design/allocation-dark.png). Confirm distribution using group totals without expandable lists. Use the shared palette, icons and spacing. The [approved distribution scene](design/allocation-baksik-v1.png) shows Baksik sorting coins into three envelopes. Omit the saved-draft indicator in the MVP. Only required-payment autofill is available until 1.0.

Group planned expenses without envelopes in a separate list. Offer to create an envelope, link an existing one or leave the category unlinked. Show a dash for an envelope without a plan and zero for a fully funded plan. Keep manual funding available in both cases.

For savings, show the existing balance, monthly contribution plan, contributions this month and remaining contribution. See [funding calculations](BUSINESS_LOGIC.md).

## Manual envelope reallocation

Open a centered modal above the dimmed page from “Перераспределить” in the Envelopes toolbar or a specific envelope's details. Preselect the source when launched from its details. Present a searchable envelope selector with five type groups, icons, names and current balances. Allow a positive source envelope to fund one or several destination envelopes or return funds to “Нераспределённые”.

Show an editable amount and “Вся сумма” shortcut, with the amount available for the selected destination accounting for other entered amounts. Provide a control to add a destination and show the total to redistribute. Show current and projected balances for all participants. Preview today's available amount when affected. Use the existing berry feedback and disable confirmation if the total exceeds the source balance. Show required payment due dates and projected shortfalls before confirmation, and changes to savings-goal progress when funds are withdrawn. Use an optional comment and one confirmation for the whole movement. See the [rules](BUSINESS_LOGIC.md#manual-envelope-reallocation).

**Q384–Q388 approved layout and behavior.** Use the single-destination and split-destination compositions in both themes. Render the same form structure in each theme, including the current balance in each selected recipient row, aligned inputs, the same balance preview and totals, and consistent control placement. Place the amber warning and its acknowledgement immediately after the balance and allowance totals and before the comment. The acknowledgement starts unchecked and confirmation remains disabled until selected when required. For many recipients, scroll the content within the modal and keep the total and footer buttons pinned.

Single-destination references in [light](design/reallocation-single-light.png) and [dark](design/reallocation-single-dark.png), split destinations in [light](design/reallocation-split-light.png) and [dark](design/reallocation-split-dark.png). Background amounts and envelope color variations are illustrative.

The warning previews in [light](design/reallocation-warning-light-v2.png) and [dark](design/reallocation-warning-dark-v2.png) use the same field order and show the initial unchecked acknowledgement with disabled confirmation. Both are approximations of the shared component's exact geometry.

## Overspending and month-end review

Show the shortfall and funding choices immediately when an expense exceeds its envelope balance. Keep this prompt distinct from the warning for an overdrawn account.

**Envelope deficit coverage (Q389–Q402).** Open a centered “Покрыть дефицит” modal using the shared reallocation form style. When recording an expense, show the affected envelope, expense amount, balance before the expense and amount requiring coverage. Display funding sources in priority order with their saved icons, names, current available amounts and editable contribution inputs. Show savings, reserves and required envelopes under “Другие источники”, with applicable protection and shortfall warnings. Offer “Предложить распределение” to populate a user-editable proposal according to the existing [coverage rules](BUSINESS_LOGIC.md#envelopes-and-commitments). Show the amount covered, remaining deficit and projected balance. Allow partial coverage and provide “Сохранить” and “Покрыть позже” actions during expense entry. Use “Сохранить” for both full and partial coverage. Closing with the X returns to the expense form with its entered data intact.

When one expense affects several negative envelopes, show one dialog with a separate coverage block for each. Provide a direct entry point from Baksik's deficit warning and the affected envelope details to cover an already recorded deficit. In that case the modal displays the current deficit and confirms reallocation only.

**Q398–Q402 approved previews.** Full coverage in [light](design/deficit-full-light.png) and [dark](design/deficit-full-dark.png), partial coverage in [light](design/deficit-partial-light.png) and [dark](design/deficit-partial-dark.png), and three funding sources in [light](design/deficit-multi-light.png) and [dark](design/deficit-multi-dark.png). All states use the same component structure. Use the approved “Сохранить” text in place of “Сохранить с покрытием” shown in the previews. Actual envelope icons, colors, balances and geometry follow the shared components during implementation. The example uses a 3,000 RUB expense, 1,000 RUB envelope balance and 2,000 RUB deficit. Partial coverage applies 1,500 RUB and leaves a 500 RUB deficit.

### Upcoming payment funding (Q403–Q410)

The upcoming payment warning identifies the payment, days remaining, payment amount and unfunded amount. Offer “Пополнить” to open a centered modal using the deficit-coverage layout. Show the linked envelope, due date, payment amount, funds reserved for that payment and the remaining top-up in amber. Reuse the source picker, editable priority-based proposal, additional protected sources and partial funding behavior. Show the projected shortfall, projected envelope balance and change in today's allowance. Keep warnings visible until fully funded. For an unlinked occurrence, show the amount to reserve and offer an optional existing envelope link. If estimated income has a date before the due date, show the expected amount and date in a separate informational area. See the [funding rules](BUSINESS_LOGIC.md#funding-upcoming-payments).

**Q412–Q415 approved previews.** [Light theme](design/payment-funding-light.png) and [dark theme](design/payment-funding-dark.png) use identical form structure. The fictional example shows a mortgage due in five days and a 3,000 RUB funding gap; an earlier estimated salary is shown separately. If several dated receipts are expected before the payment, list them compactly in date order. Hide the informational area when there are none. For an overdue payment, display the elapsed number of days in red, e.g. “Просрочено на 2 дня”. The preview funds the full gap from unallocated money and demonstrates that today's allowance is unchanged when the shortfall was already deducted.

Offer review now or later when a month ends. Show income, planned and actual spending, spending variance, income less spending and actual savings contributions. Let users review remaining funds and confirm reallocations. Version 1.0 adds category highlights, savings plan performance, daily overrun counts, outstanding commitments and previous-month trends to this summary.

## Accounts overview

**Q421–Q430 approved behavior.** Provide “Создать счёт”, “Перевести средства” and “Сверить балансы” at the top. Keep the mint-to-blue gradient banner. Retain the [Accounts scene with a bank card](design/accounts-baksik-v1.png) provisionally. Show “Всего на счетах” for the headline account total and “Средства в бюджете” for allocation-eligible funds. These are independently configured totals. See [account reporting](PRD.md#account-reporting).

Offer card and table layouts and remember the chosen mode. Group accounts by their type in both modes. Show account name, saved icon and color, current balance, optional bank, account type and a default-account marker where applicable. Use a distinct account card style with shared gradients, corners and outlines. Omit favorite controls and all card-number digits. Let the user conceal balances globally or for an individual account. Concealment is a visual preference independent of account inclusion settings. Show current balances on the overview and place dated balance history and trends in account details.

**Q430 original layout concepts.** [A — ungrouped cards](design/accounts-concept-a.png), [B — grouped cards](design/accounts-concept-b.png), and [C — bank-grouped table](design/accounts-concept-c.png).

**Q431–Q437 approved composition.** Adopt the two-column account cards from B and table structure from C. Group all accounts by type in either view and remove the grouping selector. Show the number of accounts and sum of balances in each group heading. Keep one global balance-visibility eye next to the page title, individual visibility controls, “По умолчанию” and “Вне бюджета” labels. Use fictional accounts with headline funds of 205,000 RUB and budget-eligible funds of 165,000 RUB. Preserve the same saved account icon colors across presentation modes.

**Q438–Q444 approved previews.** MVP cards in [light](design/accounts-cards-light.png) and [dark](design/accounts-cards-dark.png), version 1.0 type-grouped table in [light](design/accounts-list-light.png) and [dark](design/accounts-list-dark.png). All four show the same three groups and their sums. Align spacing and typography with the approved shared components during implementation.

Use cards on the first visit and remember the selected display mode thereafter. Display groups only when they contain at least one active account. Users may collapse a type group during the current visit, with all groups expanded on the next visit. Keep the “Архив” link at the bottom with the archived account count. The global visibility control conceals all monetary amounts on the overview, including both headline amounts, group totals and individual account balances. The individual controls affect the selected account's displayed balance only.

## Account creation

Explain the difference between correcting the opening balance and adjusting today's balance.

**Q445–Q455 and Q457–Q463 approved behavior.** Use a centered two-column modal, with account data and inclusion settings on the left and shared icon and palette pickers and a live account-card preview on the right. Require a unique active name and show duplicate-name feedback directly below the name field. Show a brief explanation of the selected type. Bank name is optional, with suggestions from the user's previously entered banks, and is omitted for cash accounts. Start the opening balance at zero and allow the user to enter its observed date today or in the past. The user manually chooses the icon and palette color. Disable creation until all required inputs are valid. Show a default-account switch and replace the previous default when a different account is selected. Require one default account whenever active accounts exist.

Provide separate switches “Учитывать в общей сумме на счетах” and “Использовать средства в бюджете”. Both default to enabled for ordinary accounts. For a newly created savings account, default the budget-inclusion switch to disabled while keeping headline inclusion enabled. The user may explicitly enable budget inclusion. Savings accounts may optionally be linked to savings envelopes. Borrowed funds always remain ineligible.

After creating a budget-eligible account with a positive opening balance, offer to distribute the funds through the existing allocation flow, with the option to defer. In the edit dialog prefill saved data, show the current balance in the live preview and offer a separate “Сверить баланс” action. Follow the [account balance rules](BUSINESS_LOGIC.md#accounts-and-reconciliation).

For a newly created budget-excluded savings account with a positive opening balance, offer a separate optional allocation to savings envelopes only. The funds remain outside the everyday budget and the user may defer assignment.

When editing an existing account's budget-inclusion setting, preview the impact on the ordinary budget, affected envelopes and savings assignments before saving. Keep the existing switches when changing account type. See [account inclusion rules](BUSINESS_LOGIC.md#changing-account-inclusion-and-type).

**Q457–Q458 approved previews.** Savings account creation in [light](design/account-create-light.png) and [dark](design/account-create-dark.png), debit account editing in [light](design/account-edit-light.png) and [dark](design/account-edit-dark.png). The creation example shows headline inclusion enabled and budget inclusion disabled by default; the edit example shows a read-only current balance with the reconciliation action. Preview card shape, swatches and icons follow the eventual shared components and curated palette. The dimmed account overview is illustrative.

Automatically mark the first active account as default. When the user deselects or archives the default, offer to select a replacement if another active account exists. If all accounts are archived, designate the next created account as default.

When the last account is archived, keep planning and history accessible. Offer “Создать счёт” or “Восстановить счёт” when the user tries to record a transaction.

## Account reconciliation, archive and details

**Q687–Q691 approved layout and behavior.** The approved [light](design/account-reconciliation-light-v2.png) and [dark](design/account-reconciliation-dark.png) previews show a 500 RUB shortfall and direct transaction entry.

In the MVP, “Сверить балансы” lets the user choose one account. Review and save that account individually. Settle the balance and replace scheduled references individually before archiving. Version 1.0 adds multi-account selection and review, the switch to all accounts, an embedded transfer and bulk replacement described below.

Show the recorded balance, observed input and last check date or “Ещё не сверялся”. Initially offer “Баланс верный” without retyping the balance. Show the live signed difference after entry. For a discrepancy show “Добавить операцию” and an adjustment preview with an optional comment. Keep transaction history in account details. Return from entry with the observed value intact and recalculate after saving. When balances match, hide the adjustment block and offer “Баланс верный”.

If unallocated funds cannot cover a negative adjustment on a budget-eligible account, reuse the deficit coverage source picker. Require the full remaining amount before confirming under the [reconciliation rules](BUSINESS_LOGIC.md#voluntary-reconciliation).

### Account archive

**Q697–Q701.** Sort by archive date, newest first. Show the account icon and name, bank, type, archive date and “Восстановить”. Omit the zero balance column and defer archive search beyond the MVP. The empty archive shows “Здесь будут храниться архивные счета” without artwork in the MVP.

Open the existing account details page in read-only mode from a row. Keep the chart and transaction history. Replace financial actions with “Восстановить”. From either entry point, confirm restoration in a small modal and show the new name field only if an active account already uses the name. Follow the [archive rules](BUSINESS_LOGIC.md#archiving).

**Q702 approved previews.** [Light](design/account-archive-light-v2.png) and [dark](design/account-archive-dark.png).

### Account details

Open a dedicated page from a card or table row. Show the account card, last check date, “Расход”, “Доход”, “Перевод” and “Сверить баланс”. Preselect the account. Put edit and archive in the secondary menu. Reuse searchable transaction history filtered to the account, with period selection, filters and the balance after each movement. Provide a line chart for seven days, one month, three months, one year or a custom range. Keep global and individual concealment temporary on the overview. Open details with visible amounts.

Default the chart to the last seven days and history to the current calendar month. Changing one period preserves the other. Show transfers in blue with a minus for outgoing and a plus for incoming amounts.

**Q692, Q694–Q695 approved behavior.** Place the card beside the chart above history. The [light layout](design/account-details-light-v2.png) and [matching dark preview](design/account-details-dark-v2.png) show “Поступило” and “Списано” in day headers. Omit zero amounts. Follow the [daily account totals rules](BUSINESS_LOGIC.md#history-and-corrections). The MVP shows running balances in history. Date and closing balance tooltips on hover or tap are deferred beyond the MVP.

## Return after inactivity (version 1.0)

Show elapsed inactivity and reconcile accounts first. For each savings and reserve envelope show its previous amount and require confirmation or correction. Preview the envelopes that will reset, combined savings and reserves and the remaining amount to distribute. Let the user retain unpaid bills and skip missed occurrences in bulk. Offer planning from today. Label missing and partially recorded periods separately.

## Account fields

Require a name, type, color and icon. Default the opening balance to zero. Offer bank name and a comment as optional fields. Omit payment card numbers. Provide independent switches for inclusion in total funds and availability for allocation.

For credit cards, show the credit limit, outstanding debt, own funds, available credit, minimum payment, payment due date and grace period end date.

## Transaction entry

Disable repeat submission while saving. On connection loss, keep the form populated, communicate the uncertain save status and offer a retry that checks the previous result. If another device changed the balance, show current figures and any new shortfall.

Offer income, expense and transfer in quick actions. Expose other event types in their relevant views. Version 1.0 adds reusable purchase templates.

### Quick expense entry

Show up to six named category tiles in one row. Give the selected tile a mint outline and subtle tint. Use branching arrows for “Разделить расход”. In “После покупки”, compare the paying account, affected envelopes and “Доступно сегодня” under “Сейчас” and “Будет”. Use the main text color for ordinary balances and red for negative values.

[Light](design/expense-entry-light-v2.png) and [dark](design/expense-entry-dark.png) expense forms.

With no envelopes, preselect unallocated funds for an eligible account and require category selection. If unallocated funds fall short, show the uncovered amount and require explicit envelope funding before saving. For an empty envelope, offer standard deficit coverage with unallocated funds first. Follow the [expense rules](BUSINESS_LOGIC.md#expense-details-and-tags).

**Q541–Q547.** Open a centered modal with keyboard focus on the largest field, the amount. Support numeric input with thousands separated by spaces and kopecks. Version 1.0 adds arithmetic expressions. Show category, account with current balance, funding source, date and optional comment directly. Default to the primary account or the account from which entry started. Default to today and the current time. Edit time with the clock button beside the date. Version 1.0 adds tags under additional details.

Show up to six frequent categories with icons and names alongside the full searchable list. Rank by purchase count over the last 90 days, breaking ties by most recent use. Fill unused slots with the user's most recently created active categories, skipping duplicates. With no history, show up to six such categories. Offer an optional subcategory only for a category with children. Allow saving with the parent category alone. A missing category shows “Выберите категорию” and blocks saving.

**Q548–Q550.** Require amount, category, paying account, funding source and date. Suggest the category's default envelope. When starting from an envelope, preselect it, prioritize its linked categories and preselect the only linked category if there is exactly one. Allow changes. If no funding source is supplied, require an explicit choice of envelope or unallocated funds. For unassigned funds in an outside-budget account, allow “Вне бюджета” as an explicit choice and show “Расход будет учтён в категории без списания из конверта”.

Show current and projected account balance, affected envelope balances and today's available amount. Refresh projections as the amount, account or funding changes. Follow the [expense rules](BUSINESS_LOGIC.md#expense-details-and-tags) and [daily allowance rules](BUSINESS_LOGIC.md#daily-allowance).

**Q551–Q553.** Start with one line. “Разделить расход” reveals amounts, categories and funding sources for each line and a live calculated total. After a successful ordinary save, close the modal, refresh affected values on the current page and briefly show “Расход добавлен”. After a successful “Сохранить и добавить ещё”, keep the form open with the account and date, clearing the amount, category, funding choice and comment.

### Split purchases and expense defaults

The [light split form](design/expense-split-light.png) places the shared account and date above editable rows and the calculated total beside “Добавить строку”. Both example envelopes count toward daily spending. For long receipts, scroll only the line items. Keep the total and footer actions visible.

Show each affected envelope once in “После покупки”, with its balance after all lines funded by that envelope. Keep individual purchase lines visible.

[Dark split form](design/expense-split-dark.png).

When the category changes, replace automatic suggestions with the new default if available. Preserve a manual funding choice and offer the new default as an option. On a future date, offer to create a scheduled payment.

“Разделить расход” opens two lines even when the amount is blank. Carry the original category and funding into the first line and preserve entered values. Allow more lines, including repeated categories with different envelopes. Use one shared comment. Warn before discarding filled lines when returning to simple entry. Keep the calculated total, account, date, comment and first line's category and funding. Follow the [expense rules](BUSINESS_LOGIC.md#expense-details-and-tags).

Show the calculated total for manual comparison with the receipt. Omit the separate receipt input, automatic receipt comparison and “Остаток” action in the MVP.

### Income entry

The [light income form](design/income-entry-light.png) uses named source tiles and a clock beside the date. Place “Связать с выплатой” below the tiles. Hide the entire row when the selected source has no open payout or no source is selected.

[Dark income form](design/income-entry-dark.png) and [inline partial payment](design/income-partial-light.png). The partial example shows the state after choosing “Жду остаток”. Initially neither option is selected.

Open a centered dialog with a large, focused amount field and green accent. Show the optional source, receiving account, date and optional comment. Default to the primary account or the account that opened the form. Preview current and projected account and unallocated balances. For excluded accounts show “Доход будет учтён в статистике, но не будет доступен для распределения по конвертам.”

Show up to six sources ranked by receipt count over the last 90 days, breaking ties by latest use. Fill remaining slots with the newest sources without duplicates. Allow inline creation by name alone. Users may set frequency and estimates later or record income without a source.

For a future date offer an expected payout in the plan. Show only the nearest open payout for the selected source with its date and expected amount if known. Preselect an exact date and amount match and allow removal. “Получено” in the plan opens the linked form with the source, expected amount if known and today's date. Allow matching and unlinking during edits. Follow the [receipt rules](BUSINESS_LOGIC.md#pay-schedules-and-receipts).

For a partial payment show the outstanding amount inline. Require a choice between “Жду остаток” and “Закрыть выплату”. Show the required date only for “Жду остаток”. For an excess show a single inline message such as “На 2 000 ₽ больше запланированного” without confirmation. Unchecking the link immediately hides the difference and remainder controls. Saving a new unlinked receipt leaves the payout open. After an early payment that changes the allowance horizon, show the revised period and today's updated allowance. For an overdue payout, Baksik offers “Получено”, “Перенести” and “Не поступит” on Home. Show the original and revised dates for a rescheduled occurrence.

Use one “Сохранить” action for income in the MVP. After a successful qualifying receipt show the [allocation prompt](#funding-suggestions). Keep “Сохранить и добавить ещё” for expense entry only.

### Transfer entry (Q483–Q491)

Use a centered modal with account selectors for sender and recipient, current account balances, editable amount, date, time and optional comment. Preselect the default account as sender, or the originating account when entered from account details. Offer an icon button to swap the two account selections. Select distinct active accounts. Allow the current or a past transfer date.

Offer optional commission entry. When a commission is present, let the user select the fee category and the applicable expense funding source. Suggest the category's default envelope when configured. Show current and projected balances for both accounts, including the fee. When a transfer crosses the budget-inclusion boundary, show the relevant choice of moving already assigned savings or other funds and any additional funding selections needed. Start the purpose choice unselected and require the user to select it where applicable. Support a mixed transfer with editable amounts for already assigned savings and other funds, with one saved transfer. When the account balance would become negative, warn the user and require explicit confirmation that the transfer already occurred. Follow the [transfer rules](BUSINESS_LOGIC.md#transfers-between-owned-accounts).

**Q493–Q498 approved previews and refinements.** Ordinary transfer in [light](design/transfer-normal-light.png) and [dark](design/transfer-normal-dark.png), transfer with a fee in [light](design/transfer-fee-light.png) and [dark](design/transfer-fee-dark.png), and transfer of existing savings in [light](design/transfer-savings-light.png) and [dark](design/transfer-savings-dark.png). All variants share the same selectors, amount and time fields, balance preview and footer. The fee example uses a fictional category and envelope label. The savings example shows a selected purpose after user interaction, lower budget-eligible account funds and unchanged savings envelope balances. Mixed-purpose transfer entry is approved and extends the previewed form.

## Sign-in and first use

**Q990–Q991 provisional layout.** Use this preview as the starting point for block 2. Refine the layout with the owner before final approval (D230). The [desktop sign-in preview](design/sign-in-baksik-v1.png) pairs a waving Baksik on the left with the sign-in form on the right.

Show the Nvelope logo, Baksik, username, password with a visibility toggle, “Запомнить меня” and “Войти”. Apply the [session rules](SECURITY.md). Explain the 30-day session and explicit sign-out beside the checkbox. Browser autofill is independent of this setting.

Offer an optional four-step setup on a dedicated page at first sign-in. Show progress as “Шаг 1 из 4”. Preserve entries when users go back. Allow skipping individual steps and finishing at any step with completed data saved. After skipping setup, leave further changes to the corresponding sections without automatically restarting setup.

1. Welcome the user and offer an optional display name.
2. Create the first account with its opening balance using the existing account form.
3. Choose an empty expense category list or select individual presets with checkboxes and a select-all option.
4. Configure optional income sources and choose the daily allowance mode.

Skipping the entire setup opens Home with an empty budget in calendar mode. Keep the usual Home layout with short prompts and relevant actions in empty sections. Hide the allowance amount and spending progress until an account exists. Users create their own envelopes. Show contextual empty states with “Создать первый счёт”, “Создать конверт”, “Добавить доход” and “Составить план месяца”. Baksik greets the user in the banner and suggests creating the first account.

**Approved layouts (Q1003, Q1006–Q1010).** Use the [welcome step](design/setup-welcome-v1.png) and [empty Home](design/home-empty-v1.png). Reuse existing forms for steps 2–4. If the user selects “Добавить доход” without an account, offer account creation and automatically return to income entry after saving the account. Restore the regular Home banner as soon as the first account exists. Populate other sections independently as data becomes available.

## Settings

The [light desktop layout](design/settings-light.png) places Profile and Budget above expense categories and income sources in two columns. Both top cards scroll with the page. Omit the temporary Profile illustration in the MVP. Show the allowance mode and today’s available amount in Budget. Show payout dates only in payday mode. Expand subcategories inline with an indent. Place a pencil at the right of each category and source row. Show each archive count in parentheses and expand the archive below its own list.

[Dark Settings layout](design/settings-dark.png).

Use four groups on one page. Apply simple preferences immediately. Preview the impact of financial changes and require explicit confirmation before saving. Keep Russian and RUB fixed in the MVP.

- “Профиль” shows the username, optional display name for the Home greeting, password change and sign-out.
- “Бюджет” covers the allowance mode and payout dates. Show the projected allowance and effective date before confirmation.
- “Категории расходов” uses an expandable category and subcategory list with icons, names and default envelopes. Offer creation, editing and archiving. Place the archive below the list.
- “Источники доходов” supports creation, editing, schedules and archiving. Offer cancellation or reassignment of future payouts before archiving.

Keep the sun and moon switch beside the bell in all eight sections (D235). On desktop, align both controls to the right of the page title row. On mobile, keep both beside the logo. Show the month selector only on [Home](design/home-five-favorites.png). Default to light, apply changes immediately and store the preference in the user profile across devices. Omit a separate appearance group in Settings.

## Categories

Start with an editable preset or an empty list. Presets cover housing, food, transport, health, beauty, clothing, home, pets, leisure, education, communication, subscriptions, gifts, debt payments and other expenses. Income sources include salary, advances, bonuses, cashback, interest, side work, gifts and other income.

Allow two levels. Support creating categories during entry, editing names, icons and colors, reordering, choosing default envelopes, archiving, merging and moving transactions between categories. Apply the same controls to presets.

## History

The [light Transactions layout](design/transactions-light.png) shows a monthly summary above search and filters. A bracket and link icon connect lines of one purchase. General history shows a blue unsigned transfer amount with the direction between account names. Account details retain signed transfers. “Фильтры” expands a panel between search and the table with type, account, category, envelope, minimum and maximum amounts and “Сбросить”.

The [revised dark layout](design/transactions-dark-v2.png) uses a solid mint “Расход” button. Defer the Transactions illustration beyond the MVP. The [expanded panel](design/transactions-filters-light.png) highlights active controls and shows their count on the toggle.

Refresh rows, daily totals and the period summary automatically when filters change. Preserve filters and scroll position while editing and on return from the editor. After leaving the section, ordinary navigation back to Transactions opens the current month with filters cleared. Links from Analytics open their specified period and filters.

**Transactions list (Q531–Q537, Q539–Q540).** Start on the current calendar month with previous and next month arrows and a custom date range. Place “Расход” as the primary action beside “Доход” and “Перевод”. Show period income, spending and their difference using the [history rules](BUSINESS_LOGIC.md#history-and-corrections).

Group entries newest first by day. Each header shows the date, income and spending. Show the category icon, category or income source, optional comment, account, envelope where applicable, time and amount. Show both accounts for transfers. Use green with a plus for income, primary text with a minus for expenses, blue for transfers and signed neutral gray for adjustments.

Combine period, type, account, category, envelope, amount range and comment search. Keep allocation and reallocation history in Envelopes without a toggle in Transactions. Load 50 entries initially and another 50 with “Показать ещё”. Preserve scroll position and continue the same date group across batches.

In the [light expense editor](design/expense-line-edit-light.png), replace the category tiles with a dropdown. For a split, show a link icon and the line count below the title. Use one “После изменения” table for the selected expense, purchase total and affected balances. Omit “Вся покупка” and the split subtitle for an ordinary expense.

[Dark editor](design/expense-line-edit-dark.png) and [initial deletion choice](design/expense-delete-light.png). Use saved amounts for deletion even when the editor has unsaved changes. Canceling returns to the editor with all draft changes intact.

Show one row per expense line, even when categories repeat. Use a small link icon and a shared vertical line on the left. In the MVP, selecting a row opens only that line for editing. Show “Счёт изменится для всей покупки” only while the selected account differs from the saved one. Explain below the date that date and time apply to every line. Label the shared comment “Комментарий к покупке”. Alongside projected balances, show old and new amounts for the line and the entire purchase.

Open a single dialog with no option selected. Offer “Удалить только этот расход” and “Удалить всю покупку” with their respective amounts. Preview the effect and require explicit confirmation in that same dialog. Remove the link icon and connecting line when one expense remains. After a successful edit or deletion show a brief notification without an undo action.

Keep “Удалить” disabled until a choice is made. Then turn it red and show “Сейчас / Будет” for the affected account, envelopes and today’s available amount in the same dialog. For ordinary expenses, show the amount and preview immediately with a single confirmation action.

In the MVP, record a missed item as a separate expense. Version 1.0 opens the full purchase, highlights the selected line and allows adding missing lines.

**Q538.1.** Selecting an editable transaction opens its creation form populated with the saved values. Show “Удалить”, “Отмена” and “Сохранить” in the footer. Confirm deletion and enforce the applicable [correction rules](BUSINESS_LOGIC.md#history-and-corrections). Version 1.0 adds a separate details dialog.

For an archived funding envelope, require restoration before an amount change or deletion. Allow a comment-only change without restoring the envelope. Display the saved archived category and list only active alternatives. Before a financial correction, identify the affected completed months and preview the impact. For a date move across months, name both months. After saving, offer to review changed results again and show any deficit blocking confirmation. Follow the [correction rules](BUSINESS_LOGIC.md#history-and-corrections).

Require restoration before editing or deleting an archived account's transactions. In income edits allow a different receiving account and preview budget effects. For a reduction on an excluded account, request savings sources for any uncovered portion. Reuse the transfer form to edit both accounts, amount, fee, date, time and comment. Preview affected balances before saving and include any linked fee in deletion confirmation.

### History controls across releases

Search comments. Filter by period, amount, account, category, envelope, transaction type and tags. Sort by date or amount, group by day, week or month and show filtered totals. Support bulk recategorization and export of selected records to Excel or CSV.

Allow editing the amount, date, time, account, category, envelope and comment. Offer the new default envelope when changing categories. Confirm expense deletion. Preview before-and-after values for negative balances, completed periods, affected reserves and linked financial movements. Keep comment edits simple. Version 1.0 adds duplication and 30-day recovery.

## Monthly analytics

Pin both top panels. In the cash flow panel show income in green, spending in the main text color and a negative difference in red. Use horizontal row separators only. End all three tables with “Итого”. Keep linked actual amounts in the main text color and underline them on hover so users can inspect the contributing transactions.

[Light](design/analytics-light-v3.png) and [dark](design/analytics-dark-v2.png) layouts. Use percentages alone in “Доля”. Give all three “Итого” rows bold text and subtle shading without icons or bars. The [approved Analytics preview](design/analytics-baksik-v1.png) shows Baksik pointing to a chart on paper. The chart is decorative.

When returning from Transactions opened through Analytics, restore the selected report month and scroll position.

Use a single page with month navigation. Start with actual income, actual spending, their difference, net savings growth and the savings rate. Follow the [analytics rules](BUSINESS_LOGIC.md#analytics).

1. Expenses show category, plan, actual, variance and share of spending. Sort by actual spending descending by default. Expand a category to inspect subcategories. Retain categories with either a plan or actual activity, including purchases recorded without a category budget.
2. Income shows source, plan, actual, variance and share of income.
3. Savings shows each goal and reserve with plan, contributions, amounts used, net growth and plan fulfillment. Include combined totals under the [savings rules](BUSINESS_LOGIC.md#savings-and-reserves). Select a goal's or reserve's contribution or usage amount to open that envelope's movement history for the selected month. Show “Перераспределено” between usage and net growth only in months with internal reallocations among savings and reserve envelopes. Show signed net amounts by row and zero in the total.

For a month without a plan, omit plan, variance and plan fulfillment columns. Keep actuals and applicable shares. Selecting an actual expense or income amount opens Transactions filtered by month, type and the corresponding category or source. Use matching split lines.

## Reports and calendar

The following expanded report controls span later releases. See the [release scope](ROADMAP.md#personal-mvp-scope-review).

Offer Overview, Expenses, Income, Plan vs Actual, Savings, Comparison, Habits and Annual Report tabs. Default to the current budget period. Offer today, yesterday, current and previous weeks, previous budget period, trailing three or six months, current and previous years, all time and custom dates.

Compare adjacent months, the same month across years, quarters, years, arbitrary ranges or multiple months. Show explicit dates. Default to the full previous month and offer a switch to equivalent elapsed dates.

The expense table shows category, amount, share of spending, change in currency and percentage change. Let users hide both change columns. Offer Excel and CSV when report export launches, followed by PDF reports and PNG charts.

Use donut charts for composition, bars for comparisons, lines for trends, cumulative savings charts, daily heatmaps and progress bars. Offer tables alongside charts where useful.

Group the annual report by income source, expense category and goal. Show monthly columns, totals and averages. Allow collapsing groups, switching between plan, actual and variance, highlighting overspending, opening cell transactions and exporting to Excel.

Each tag page shows linked envelopes, savings, spending by category, transactions and dates of use. A separate calendar offers week and month views with planned and actual income and spending, commitments, daily allowances, overspending and zero-spend days. Selecting a day opens its details.

## Example labels

For the [grocery scenario](BUSINESS_LOGIC.md), display “Available in groceries · 3,000 RUB” in the envelope and “Below plan · 8,000 RUB” in the monthly report.

Check [responsive layouts](ROADMAP.md#dedicated-interview-round--responsive-design) during development.
