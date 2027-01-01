# Interface requirements

**Project-wide rule (D246).** Keep controls for unimplemented features visible in their intended positions. Make them visibly and semantically disabled, with no tooltips or activation messages. Keep working navigation available.

Use live balances, saved colors, shared component dimensions and the interface typeface throughout. The [scope review](ROADMAP.md#personal-mvp-scope-review) governs release timing for the designs below. In the MVP use account and envelope cards, standard group ordering, temporary collapse state and manual warning navigation. Version 1.0 adds alternate views, manual ordering, saved collapsed groups, tags, transaction templates, tips, automatic rotation, savings comparison links, the spending donut chart and previous-month comparisons.

## Reading the designs

- Shared interface. Start with [visual direction](#visual-direction), [controls](#shared-controls-d237), [dialogs](#modal-dialogs), [colors](#shared-palette) and [icons](#icon-picker).
- Block 4. Review [Accounts](#accounts-overview), [creation](#account-creation), [stale forms](#stale-forms), [field limits](#block-4-text-fields), [Settings](#settings) and [categories](#categories). Check the [stage plan](DEVELOPMENT_PLAN.md#block-4-stages) before implementing controls shown in later designs.
- Design history. Interview numbers identify earlier reviews. Use the [decision log](DECISIONS.md) to trace revisions. A preview can show features from several releases.

## Visual direction

**Baksik turnaround (Q926–Q946).** Retain the approved proportions, darker markings and mint tail stripe. Use a neutral expression with relaxed, symmetrical eyebrows on the model sheet. Make one forehead spot slightly smaller than the other. Keep the pair consistent as the head turns, allowing for occlusion in profile. Mix irregular open rosettes of different sizes with small solid flecks. Avoid perfect circles, large bean-shaped patches, even rows and mirrored patterns. Curve the tail to the side in the rear view to expose the back. Keep the limbs and tail distinct from the torso in each pose. Q944 approved the palette and coat pattern. Use soft, tapered contours to separate the forelimbs from the torso. In profile, keep the arm slim and let the shoulder blend into the torso without an enclosing arc. Use the [approved turnaround](design/baksik-turnaround-v10.png) for future illustrations.

**Baksik expressions (Q947–Q955).** Show heads only, facing forward, with expressive but restrained features. The [approved expression sheet](design/baksik-expressions-v1.png) follows the approved sequence — 01 neutral, 02 friendly smile, 03 delight, 04 pride, 05 surprise, 06 thoughtfulness, 07 curiosity, 08 shyness, 09 worry, 10 sadness, 11 concentration and 12 wink. Use all twelve drawings as approved, including 04 and 11.

**Baksik details (Q956–Q964).** Use pink paw pads. Let the tail pose reinforce the emotion. Keep the base character unclothed and add accessories only when the scene calls for them. The [approved paw study](design/baksik-paws-v1.png) shows an open paw, a fist, a pointing gesture and a grip on a coin and envelope.

**Tail poses (Q965–Q970).** The [approved tail sheet](design/baksik-tail-v1.png) shows neutral, delighted, curious, thoughtful, worried and sad poses. Use the approved turnaround for proportions and the expression sheet for faces.

Combine a modern financial dashboard with a friendly character. The [approved app icon](design/baksik-app-icon-v1.png) keeps the diagonal composition of the [original](../Baks-icon-diagonal.png) and updates Baksik to match the approved character. Pair a Nvelope wordmark with a graphic mark. Keep amounts easy to scan. Use concise neutral Russian labels and friendly informal singular phrasing in mascot tips.

**Baksik (Q919–Q925).** Follow the [MVP illustration inventory](ROADMAP.md#baksik-illustrations). Use the same transparent illustration in both themes. Use one shared neutral Baksik for all event and reaction artwork in the MVP. Convey each outcome through the message and available actions. Omit the mascot from routine creation, editing, deletion and confirmation dialogs. Expressions and messages must remain kind and nonjudgmental, including during deficits and overspending.

Use one pill-shaped theme selector throughout the shared header. A single highlight slides between the sun and moon. Skip the animation when users prefer reduced motion. Use balanced spacing and compact planning and history tables. Use folded-paper cards in the MVP. Version 1.0 adds switching between lists and cards.

Use consistent 1 px card outlines and matching corner radii across all pages, including Home. Use pale blue outlines with soft shadows in light mode and muted teal outlines with minimal shadows in dark mode.

Use the [shared spacing variables](../static/shared/theme.css) and [page shell](../static/shared/shell.css) across all sections. Leave 32 px between rows of panels and 20 px between columns. At viewport widths of 860 px or less, reduce the vertical gap to 18 px. Keep form controls and table rows compact.

Keep Baksik at the right of the daily allowance banner at the scale of the first concept. Retain the folded-paper envelope design. Show each new Baksik scene directly in the approved interface mockup (Q973). The [earlier Home preview](design/home-baksik-v2.png) is superseded by D306 for 0.2.0.

Let users choose up to six favorite envelopes for Home. Provide a link to the full collection. Increase spacing between panels while preserving the amount of information shown.

Use light variant B (Petrol with Marine accents). Pair mint navigation and navy text with a light off-white page background. Use soft gradients that echo the envelope colors, such as mint to sky blue on Baksik's banner. Keep tables and forms on solid backgrounds.

The [approved light palette](design/berry-pastel-light.png) uses a cool off-white page background (approximately `#F0F4F8`) and a pastel berry Leisure envelope with navy text. Approval covers colors only. Review the logo and alternative layouts separately.

Use a slate navy background, deep petrol navigation and mint highlights in dark mode. Preserve the banner gradient. Keep envelope fills subdued and balances legible. Use muted raspberry with white text for the sample Leisure envelope in dark mode.

Use berry for expense amounts. Each envelope color has a pastel light variant and a deeper dark variant. Switch shades automatically with the theme while retaining the user's color selection.

Use the [revised dark palette](design/berry-revised-dark.png) as the working reference. Verify expense text contrast at actual sizes during implementation and adjust shades as needed. Avoid pale pink amounts.

Keep both palettes shown in the [interactive comparison](design/theme-review.html) as the working colors until the owner reviews them in the application (D232). Open the local HTML file in a browser to compare both themes or inspect one at a time. It reads the [shared CSS](../static/shared/theme.css) directly. Light is the default. Set `data-theme="dark"` to switch. Expense text and envelope fills have independent colors. The Leisure swatch illustrates the palette only. The sample data, layout and theme switch are confined to the preview.

### Desktop shell (D233)

The [approved desktop layout](design/desktop-shell-v1.png) places the logo before eight horizontal links: Главная, Счета, Конверты, Операции, Планирование, Накопления, Аналитика and Настройки. Highlight the current section. On Home and Envelopes, place the title and month selector on the left of the second row, with the theme switch and notifications on the right. The sample financial content is illustrative.

### Mobile navigation (D234)

Use [option Б, the center preview](design/mobile-navigation-options-v1.png). Keep a fixed bottom bar with icons above the labels Главная, Счета, Конверты, Операции and Ещё. Highlight the active section. “Ещё” opens Планирование, Накопления, Аналитика and Настройки.

### Shell review scope (stages 3.3–3.4)

The [shared template](../templates/shared/shell.html) uses the [theme variables](../static/shared/theme.css) and local Manrope and Fredoka fonts. At widths below 1140 CSS pixels the navigation moves to the bottom. Home and Envelopes default to the current budget month. Their shared month selector sets the `month` query parameter so a reload preserves the selection. Each section renders the signed-in user's saved theme on page load. Changes on another device appear on the next page load. The bell opens an empty notification panel.

Use Settings for profile actions, password changes and sign-out. No sample financial data is created.

### Shared controls (D237)

Use the same quick actions on Home and Transactions. Expense uses a minus and the primary fill. Income and Transfer use a plus and opposing arrows respectively, with a soft mint secondary style in the light theme. On Accounts, use the primary style for Create account and the same secondary style for Transfer and Reconcile balances. Round all buttons in each quick action row, including disabled ones. Keep the same shape, colors and icons across pages in each theme. Allow spacing and label visibility to adapt to the available width.

Use the [original light and dark reference](design/shared-controls-v1.png) for inputs, selects, checkboxes, radio buttons and switches. D356 makes Home the reference for action buttons across pages and dialogs. Use the primary fill for the main action and the same mint treatment as “Доход” for secondary actions. Use berry outlines for deletion, a deep berry fill for the final delete confirmation and muted colors for disabled actions. Place labels above fields and errors below them. Right-align monetary amounts. Keep logo 14B in both themes.

Use one 2 px teal focus outline and a soft halo for text, amount, search, date, time and selection fields in both themes. Include icons, currency signs and balances inside the outline. Keep separate keyboard focus on actionable buttons such as the calendar. Open single-choice menus below the field and scroll within the available space. Where customizable selects are supported, align the menu with the full field and mark the selection with a check. Other browsers use the native menu.

**Shared dimensions (D356).** Use 44 px minimum height for fields and action buttons, 12 px corners on fields and a 30 px radius on action buttons. Desktop dialog footer buttons have a minimum width of 132 px. Use 16 px base text and 14 px labels and errors at default zoom. Allow long labels to widen buttons. On phones, allow actions to use the available width or wrap as a group. Keep navigation, switches, field triggers and selection tiles recognizable as their own controls.

**Shared panels (D358).** Use the Home card surface, one-pixel border, 18 px corners and theme shadow. Place the heading and actions on that surface. Use Manrope at weight 800 and line height 1.25 for panel and dialog titles. Use the responsive sizes from [theme.css](../static/shared/theme.css). Reuse muted column labels, thin separators and the same panel edges for related lists. Keep date groups distinguishable by weight and separators. Use the same surface for account and catalogue previews. Center both the icon and the question mark in the preview tile.

**Phone account fields (D357).** At 760 px and below, show the selected account name on one line and keep the arrow centered at its right edge. The whole field opens the list. Keep the balance in the preview or reconciliation details below the selection. Apply this to expense, income, both sides of a transfer and reconciliation. Retain desktop account details.

Use the standard 12 px text inset. Reserve space for the arrow when names are long. On phones, place “Все” beside the category or source heading. A single shortcut fills one 44 px row with the icon on the left. Multiple shortcuts share each row equally with an 8 px gap. In the transfer preview, keep the account name and both amounts in the same table row. Align amounts under “Сейчас” and “Будет”.

**Account and catalogue editors (D361).** Use the same layout for creating and editing an account, expense category or income source. Above 760 px, cap the dialog width at 930 px and split the body into equal columns with a central divider. Align the name and icon fields at the top. Place the preview at the bottom of the left column and the palette on the right. Let the body grow for longer content or validation messages. Keep the category mode switch beside the title when space allows. Subcategories use a compact single column because they inherit their color and spending type.

**Phone appearance previews.** In account, category, subcategory and income source forms, keep one compact live preview below the title as the user scrolls. Reflect each choice immediately, even before both an icon and a color are selected. Reserve room for the preview when scrolling a focused control into view. In the phone account editor, show the balance once in the pinned preview and place “Сверить баланс” beside “Доп. настройки”. On short screens let the title and actions scroll to keep the controls reachable.

| Relationship | Spacing |
| --- | --- |
| Label to field, field to hint | 6 px |
| Adjacent actions, content inside a card | 8 px |
| Form fields and groups | 12 px |
| Standard card padding | 16 px vertically and 16–28 px horizontally, 12 px on phones up to 520 px |
| Dialog side padding | 24 px, 16 px up to 760 px, 12 px up to 360 px |
| Dialog header and footer padding above and below | 12 px, 8 px up to 760 px |

Load [controls.css](../static/shared/controls.css) after the theme variables. Use `.btn` for primary actions and add `.btn-secondary` or `.btn-danger` for variants. Wrap a native checkbox or radio and its label text in `label.choice`. Set `role="switch"` on a checkbox for an on/off setting.

Pass a bound Django field to [shared/field.html](../templates/shared/field.html). The optional `icon` names a symbol from [shared/icons.html](../templates/shared/icons.html). For ruble fields, `money=True` aligns the input and displays ₽ outside the submitted value. The form defines parsing and validation. Sign-in uses the light palette. Password changes use the signed-in user's theme.

### Approved logo

Keep the concept 14 silhouette with the gold coin from concept 11 and the envelope from concept 13. Favor petrol and darken the pale mint envelope in dark mode.

Use [14B, bottom row](design/logo-14-comparison.png) in both themes. Keep the subtle gradient, diagonal paper folds, darker teal in dark mode and gold coin. Verify the mark at actual navigation size during implementation.

Use the [approved favicon A](../static/shared/favicon.svg) on sign-in and application tabs in both themes. At 16 × 16 pixels, a white fold separates the gold coin from the teal envelope.

Set the Nvelope wordmark in Fredoka 700 at normal width (100), paired with mark 14B in both themes. See row B of the [font specimen](design/logo-font-specimen.png) for the actual lettering. Use Manrope as the provisional interface typeface (D231). Review sizes and weights at actual scale on desktop and mobile.

### Initial Home in 0.2.0

Approved references (D306) · [Laptop light](design/home-020-laptop-light.png) · [Laptop dark](design/home-020-laptop-dark.png) · [Phone light](design/home-020-mobile-light.png) · [Phone dark](design/home-020-mobile-dark.png).

Use the original [Baks with a piggy bank](../static/transactions/18-savings.png) in both themes. Keep the original banner height and let the ears extend slightly above the top edge. Keep the illustration clear of the month selector, balance and buttons. Offer first-account creation when there are no active accounts. Keep “Расход” and “Доход” available. Refresh Home when the last entry dialog closes after a save, including a missing income retained after cancelling an expense.

Keep “Избранные конверты”, “Накопления”, “Предупреждения” and “Ближайшие платежи” visible as empty sections. Reserve a neutral warning card directly above payments. Use 32 px between rows and 20 px between columns. At 860 px and below, stack the cards with 18 px gaps.

Place “Расход”, “Доход”, “Перевод” and “Распределить” under the banner. Use two rows of two buttons when the banner content is 500 px wide or narrower. Match the enabled transfer button to income in both themes. Disable transfers with fewer than two active accounts. Keep allocation disabled until funding ships (D342).

Until the daily allowance is available, show “Всего на счетах” in the banner using the same current total as Accounts. Keep the favorites area reserved for envelopes. Omit individual account cards (D298).

Show “Доходы”, “Расходы” and “Разница” in “Сводка за месяц” using the [period difference rule](BUSINESS_LOGIC.md#history-and-corrections). Changing the month updates all three rows and leaves the banner on today’s balance (D299). Refresh “Последние операции” for the same month. Never fill unused rows with transactions from another month (D300).

### Desktop Home

Use two columns on wide screens with generous spacing. Place all eight sections in a full-width top bar with an icon beside each label. Show up to five of the selected month’s latest transactions (D300) and a “Все операции” button opening the full history for the same month and year (D305). Show only an icon, a name and an amount for income and expenses (D301). Use the category name for expenses. For income, show the source name if present or “Доход” if absent (D302). Omit dates and account names from income and expense rows. On desktop and mobile, list a transfer once only if it falls among the five latest transactions of the selected month. Match general history by showing “Source → Destination” and the transfer amount in blue without a sign. Place any fee directly below the amount in the same row (D313). Selecting a row opens a dialog over Home with the transaction name, amount, date, time, account and any comment (D303). Closing it preserves the selected month.

The Home dialog offers “Редактировать” and “Удалить” for supported transactions (D304). Reuse the same correction rules and deletion confirmation as Operations.

Use the [approved combined layout](design/home-five-favorites.png). Place the daily allowance and quick actions beside the monthly summary. Run one row of favorites across both columns. Below it, place recent activity and savings on the left and upcoming payments on the right. Place a shortfall warning directly above payments when applicable.

Let users select up to three savings goals for Home and open “Все накопления”. With fewer than three selected goals, show only the selected goals and an “Добавить цель” button below them. Omit empty goal cards. See the [dark Home preview](design/home-dark.png) for two goals. Show up to five upcoming payments, earliest due first, and link to “Все платежи”.

Use one shared grid with two equal-width columns, consistent outer edges and the same column gap in every row. The favorites panel spans both columns. The daily allowance card including its quick actions and the monthly summary must share top and bottom edges. Keep the approved generous vertical spacing.

Gear buttons beside favorites and savings open their selection dialogs. Allow adding, removing and replacing favorites and choosing which goals appear. Enable drag-and-drop only while editing the corresponding group.

Use the shared [paper and pictogram](../templates/envelopes/icon.html) and [star](../templates/envelopes/star.html) for every envelope on Home and in the picker (D456). Use the same straight folds and corner radius for empty and filled Home slots (D457). Keep all three saved shades for the active theme and choose legible text independently of the paper. The older layout previews illustrate positioning only.

Use six fixed slots. Each unused slot shows a neutral envelope with a centered plus and no visible label, as in the [five-favorite preview](design/home-five-favorites.png). Give the control an accessible name. The plus opens a [searchable picker](design/home-dark-picker.png) of envelopes outside favorites with a “Создать конверт” action. The Home plus targets that exact slot. Ordinary stars use the first free slot. Reject stale choices without replacing a favorite. Creation from a plus starts starred, allows opting out and writes nothing on cancel. (D454)

Selecting a filled envelope opens a [centered details dialog](design/home-dark-details.png) over the entire page, including navigation. Show the balance, linked transaction history and actions “Пополнить”, “Перераспределить” and “Добавить расход”.

The [light](design/home-five-favorites.png) and [dark](design/home-dark.png) Home designs are approved. The [dark Home warning](design/home-dark-amber.png) is approved (Q1018). It uses a dark surface with an amber icon and left stripe. The approved 14B mark takes precedence over logo variations in previews.

### Modal dialogs

Give warning actions 16 px of clearance so the keyboard focus ring stays separate from the adjacent button. In compact confirmations let both actions share the footer width and wrap onto separate rows when their labels need more room.

Keep the mint outline and dim the full page, including navigation. Support dismissal via the close button, a backdrop click or Escape. If there are unsaved changes, ask before discarding them. Canceling dismissal preserves the open dialog and all edits.

**Q1011–Q1020, D355–D356.** Center dialogs and size them to their content. In long forms, pin the header and footer and scroll only the body. When the viewport is 360 px high or shorter, scroll the whole form so the controls remain reachable. Group “Отмена” and the primary action on the right, with “Отмена” first. Keep archive and delete actions separate on the left. Use a deep berry fill (`#983054`) with white text for the final delete confirmation.

Follow the approved [dialogs](design/shared-dialogs-berry.png) and [feedback](design/shared-feedback-berry.png) for component styling only (D238). Keep the existing navigation. Show validation messages below affected fields. Use berry for error text, invalid field outlines and deletion icons (`#9C305A` in light mode, `#FF658F` in dark mode). While saving, disable repeat submission and show a loading indicator. On failure, keep the form open with all entries intact and allow retry.

Show success feedback in the bottom right for three seconds. Use green for success, amber for warnings and berry for errors. Keep contextual financial warnings on the relevant page until the underlying issue is resolved, even after a successful action. Retain the specific envelope status colors.

The first use of the [shared dialog](../templates/shared/dialog.html) is password change on Home and Settings. The link still opens a standalone form without JavaScript. Canceling the [discard confirmation](../templates/shared/confirm.html) keeps the draft. Discarding or successfully saving clears the fields. On mobile, position the three-second success notice above the bottom navigation. Destructive confirmations and financial warnings are exercised with test data until their features ship.

### Envelopes

Show active counts for all envelopes and each group in the sidebar and phone menu. Keep these counts stable during filtering. Show matches above the results. A reserve without a target shows monthly spending below the balance in the preview, saved card and details. A reserve with a target keeps its progress indicator.

Group envelopes under collapsible headings for required, everyday, discretionary, savings and reserve envelopes. Use cards in the MVP. Version 1.0 adds a list and remembers the selected view. Show total allocated, unallocated funds, required top-up against the plan and funds in savings. Offer “Создать конверт”, “Распределить” and “Перераспределить”.

Show the icon, name, prominent current balance, monthly plan, spending to date, spending progress and a favorite star on spending cards. Search by name, filter by type, favorites and balance status, and sort by name or balance. Version 1.0 adds tag filters and custom ordering.

Prefer compact cards with small envelope icons. Keep the count and total balance visible in each group heading even when collapsed. Combine savings and reserves in one summary line while showing separate balances in the sidebar. Place Baksik beside prioritized warnings in the summary. Version 1.0 adds optional tips. Both views share the same favorites.

Spending percentages show the share of the monthly plan spent. Goal progress shows how much has been saved toward a target. Opening an envelope here extends the Home dialog with editing, archiving and full movement history.

In 1.0, use the [grouped table](design/envelopes-list-v2.png) with numeric spending percentages and progress bars for targets. Keep spending text compact in both themes. Keep the balance prominent. Under the name show “Потрачено 0 из 5 000 ₽ · 0%”. Without a monthly plan, show only the balance and spent amount, e.g. “Потрачено 0 ₽”. Omit the denominator and percentage.

For the full overview, stack groups vertically with three equal columns on wide screens. Additional envelopes add rows. Keep incomplete rows left aligned and preserve the size and shape of the shared envelope icon across cards. Use a soft gradient behind Baksik.

Use the [group sidebar](design/envelopes-sidebar-v2.png) below the [split summary](#envelope-overview-review-030-stage-11). Keep the main navigation at the top. Show “Все” and five groups with balances. Keep group collapse controls in the full overview. Reuse the [Home](design/home-five-favorites.png) banner gradient and spacing between panels. Use white pictograms on uniform envelope icons and label the combined savings and reserve balance “Отложено”.

The [savings presentation](design/envelopes-savings.png) and [dark everyday cards](design/envelopes-everyday-dark.png) are approved. Keep the thin dark-theme outlines. In 1.0, both views share the banner, sticky group sidebar and toolbar. Switching views preserves the selected group, search query, filters, sort order and favorites. Preserve each envelope's chosen icon and color across views despite illustration differences.

Keep group backgrounds and equal card dimensions across groups at a given viewport size. Avoid an empty row for optional statuses. The [approved card layout](design/envelopes-inline.png) places status beside the balance and progress beside the target. The two-column detail illustrates card contents only. Retain three columns on wide screens.

Use the [0.3.0 gallery](design/envelopes-030/index.html) for the current layout. The earlier [light](design/envelopes-overview-light.png) and [dark](design/envelopes-overview-dark.png) overviews illustrate warning placement. Wrap names to two lines, then use an ellipsis. Reveal the full name on hover and in details. Show the full amount, reducing its type size only within readable limits. If the warning cannot fit beside the amount, replace its text with a colored icon. Show the explanation on hover or activation.

In 1.0, use the [approved list spacing](design/envelopes-list-v4.png) with separate spending and goal column headings. The list uses dashes for missing plan and percentage values and keeps actual spending visible.

Offer one action to collapse or expand all five fixed groups. Empty groups retain their heading, zero total and “Создать конверт” action. Version 1.0 adds tags for custom groupings.

Show one warning at a time. Prioritize negative balances, upcoming required payment shortfalls, overspending and unallocated funds, in that order. In the MVP, let users navigate warnings manually. Version 1.0 adds automatic rotation every eight seconds with pause on hover, a pause control and manual navigation. Hide rotation controls for a single message. Omit the all-warnings link. Tips and achievements have the lowest priority.

Keep the group order fixed and collapse state local to the current visit in the MVP. In 1.0, remember collapsed groups across visits and allow dragging groups and reordering envelopes within groups in edit mode. Keep active envelopes with zero balances visible. Omit a hide-zero filter.

**Favorite limit (D368).** Use the star to add or remove a favorite directly. If all six slots are occupied, keep the seventh star empty and show a corner notification. Preserve the current selection, focus and scroll position. Do not open a replacement dialog. Apply the same limit to the favorite switch in the editor and preserve the draft.

Use the [four approved statuses](design/envelopes-states.png) with icons and labels. Amber indicates a funding gap, berry indicates spending above plan, red indicates a negative balance and green indicates a reached goal. When both overspending and a negative balance apply, prioritize the deficit on the card and show both in details.

Use [Baksik reaching for a pink envelope](../static/envelopes/baksik-calculator.png) in both themes. Keep the calculator and both envelopes visible beside the first-use message. When the illustration stands alone, give it more room on the right. Use the approved group sidebar and combined “Отложено” total for the actual layout. With no warnings, show only the illustration in the MVP. Version 1.0 may show a brief tip when enabled. Turning off tips keeps Baksik and important financial warnings visible. Track artwork in the [illustration inventory](ROADMAP.md#baksik-illustrations).

#### Envelope overview review (0.3.0 stage 1.1)

**Approved layout, summary and Baksik placement (D363).** Open the [comparison gallery](design/envelopes-030/index.html) locally to switch themes and budget states. Scroll the two screenshots independently or open a full page below. The mockups show the intended 0.3.0 overview with fictional data. Application controls in the screenshots are illustrative. Enable each action only when its block ships (D246).

| Budget | Desktop, 1440 px | Phone, 390 px |
| --- | --- | --- |
| Populated | [Light](design/envelopes-030/desktop-filled-light.png) · [Dark](design/envelopes-030/desktop-filled-dark.png) | [Light](design/envelopes-030/phone-filled-light.png) · [Dark](design/envelopes-030/phone-filled-dark.png) |
| Empty | [Light](design/envelopes-030/desktop-empty-light.png) · [Dark](design/envelopes-030/desktop-empty-dark.png) | [Light](design/envelopes-030/phone-empty-light.png) · [Dark](design/envelopes-030/phone-empty-dark.png) |

- Follow the current [Home template](../templates/transactions/home.html) for the page shell, summary cards, mascot gradient, typography and quick actions. Split the old full-width banner into a warning or first-use panel and a summary. In the example, 1,410,000 RUB set aside is part of the 1,479,500 RUB assigned. The deficit in “Подарки” takes priority over the 29,500 RUB still unallocated.
- Use a sticky group sidebar on desktop. Keep the archive count visible even at zero. Show three cards per row on wide screens. With no monthly plan, show the balance and actual spending. Progress bars on targeted envelopes show progress toward the target.
- On the phone, keep all three summary figures in one row. Put the [group menu in light](design/envelopes-030/phone-groups-light.png) or [dark](design/envelopes-030/phone-groups-dark.png) beside the archive and collapse controls. Keep the search field visible. The first card fits above the bottom navigation at 390 × 844.
- Show all five empty groups with zero totals and individual creation actions. Disable distribution, reallocation and search tools in the empty example.

**[Stage 1.4 implementation](../templates/envelopes/overview.html) · accepted (D372).** Use the group sidebar from 1140 px and the compact group picker below it. The picker and type filter stay in sync. Search and filters change the visible counts. Each group balance and the summary still cover all active cards in their scope. Sorting applies within groups. Reloading starts with all groups expanded.

Use the funding journal for balances, spending and “Не распределено”. Under D399 include all owned accounts. Keep distribution and reallocation disabled until their blocks ship.

**Allocation paused (D413).** Put the explanation and action inside the existing Envelopes summary beside Baksik. Keep the mascot and quick actions visible. For a [negative account](design/envelopes-030/review-34.html#lock/light) name it, show its signed balance and offer “Перейти к счёту”. For a [budget gap](design/envelopes-030/review-34.html#env/light) show the missing amount, total assignments and cash, with “Проверить счета”. Keep the normal summary alongside. Use the banner text color for the underlined action in both themes. Omit a separate strip above the groups. Clear the message when the allocation block lifts. Keep D404 confirmations in the transaction form.

<details>
<summary>Earlier calculator artwork used in the mockups</summary>

The [transparent mockup asset](design/envelopes-030/baksik-calculator.png) was generated with the built-in imagegen tool using the [calculator reference](design/envelopes-baksik-v1.png) and the [Home mascot](../static/transactions/18-savings.png). The same image appears in both themes. Final prompt follows.

> Extract just the one seated Baksik mascot with his dark navy calculator, from the top right of the first reference (the Envelopes UI). Return a single transparent PNG cutout for use at 160px, square composition filled almost to the edges with just 4% margins. Preserve the seated pose, proportions, smile, inward gaze toward the calculator on viewer's left, one paw holding it and the other pointing to its keys, pink nose, cream cheeks, green eyes, two round dark forehead spots (smaller one on viewer's right), tuft, spotted haunches, round black ears and full thick black and mauve striped tail curving up on viewer's right with one mint band. The second reference (piggy bank) is for the exact official Baksik character styling and colors: crisp vector-like shapes, gentle gradients. No piggy bank, no coins, no text or numerals, no UI elements, no floor, no decoration, no glow, no shadow. Background entirely transparent.

</details>

#### Envelope card review (0.3.0 stage 1.1)

**Monthly spending confirmed (D364).** Keep “Потрачено” below the current balance on spending cards in both themes and on both device sizes. Show actual spending for the selected month even without a monthly plan.

**Card design approved (D365).** The [close-ups](design/envelopes-030/index.html#cards) show the same eight examples from all five groups in each theme. The images use two pixels per CSS pixel. The desktop comparison pairs cards for easier inspection. The wide overview keeps three columns.

| Source viewport | Light | Dark |
| --- | --- | --- |
| Desktop, 1440 px | [Cards](design/envelopes-030/cards-desktop-light.png) | [Cards](design/envelopes-030/cards-desktop-dark.png) |
| Phone, 390 px | [Cards](design/envelopes-030/cards-phone-light.png) | [Cards](design/envelopes-030/cards-phone-dark.png) |

Review the icon, name and favorite star against the balance. Check the two-line name, zero balance, deficit label, seven-digit amount and 50% and 100% target bars.

### Create and edit envelopes

Open a centered dialog above the dimmed page. Require a name, type, icon and color. Briefly explain each type and preselect the originating group when applicable. Start with no icon or color selected. Offer a broad curated palette without custom colors. Generate the folded envelope gradient and theme variants from the chosen color. Update the preview as the user edits.

Offer optional linked categories, description and favorite status. Tags follow in 1.0. Keep monthly planning separate. For savings goals require the target amount and offer a deadline. Follow the [creation and editing rules](BUSINESS_LOGIC.md#envelope-creation-and-editing) for conflicts and type changes. Offer “Создать” and “Создать и пополнить”.

Use the shared editor layout from 0.2.0. D366 moves the desktop preview below the fields on the left and keeps appearance controls on the right. Group all 80 colors by hue. Different envelopes may share an icon and color. Disable both creation actions until all required fields are complete and explain what is missing. Reuse the overview card component in the preview, including its rectangular envelope, proportions, pictogram, gradient, spacing and inline goal progress.

#### Envelope editor review (0.3.0 stage 1.2)

**Design approved (D366).** Open the [create and edit comparison](design/envelopes-030/editors.html) locally. Switch between desktop, phone and the lower part of the phone form in either theme. The images use fictional examples and illustrate the intended 0.3.0 release.

| State | Desktop, 1440 × 960 | Phone, 390 × 844 |
| --- | --- | --- |
| Create a spending envelope | [Light](design/envelopes-030/editors/desktop-create-light-full.png) · [Dark](design/envelopes-030/editors/desktop-create-dark-full.png) | [Light](design/envelopes-030/editors/phone-create-light.png) · [Dark](design/envelopes-030/editors/phone-create-dark.png) |
| Edit an existing envelope | [Light](design/envelopes-030/editors/desktop-edit-light-full.png) · [Dark](design/envelopes-030/editors/desktop-edit-dark-full.png) | [Light](design/envelopes-030/editors/phone-edit-light.png) · [Dark](design/envelopes-030/editors/phone-edit-dark.png) |

- Follow the [shared editor layout](#modal-dialogs) from D361. Align the name with the icon picker in two equal columns within 930 px. Place the [approved card](#envelope-card-review-030-stage-11) at the bottom left. On phones keep it under the title while the fields scroll. Put the required choices and the favorite switch before optional links and description.
- Use the [shared palette](../static/shared/palette.css). At 390 × 844 it shows three scrollable rows of six colors to keep each touch target at least 44 px high. The same narrow palette shows four rows on taller phones.
- Compare initial creation from the toolbar and from a group. Only the group supplies a type. Use a neutral placeholder until an icon or color is chosen. Show each choice independently and explain any remaining requirements next to the disabled actions.
- A new envelope starts at zero. In the edit example, “Продукты” shows 15,000 RUB remaining and 5,000 RUB spent. Both figures are read-only. Offer archive with a brief explanation when history prevents deletion (D94). Show deletion for an unused envelope. For savings show the target, optional date and progress.
- The gallery includes a block 1 creation example. Keep category links disabled until block 2 and “Создать и пополнить” disabled until block 5. The latter opens a separate allocation. Scheduled payments remain disabled throughout 0.3.0 (D246).

**Stage 1.5.** The [editor](../templates/envelopes/editor.html) checks the active names in the current overview while typing. The server repeats validation on save. The [live card](../templates/envelopes/card.html) reflects each confirmed appearance choice. Keep the phone tab order consistent with the visible controls. Closing a changed draft asks for confirmation. Canceling a type comparison keeps the draft intact. Closing the editor after opening it from [details](../templates/envelopes/details.html) returns to details.

Stars on saved cards and in details apply immediately. The editor switch changes the draft and is committed with it. All three use the same limit and warning. Favorite filtering works in Envelopes now. The Home row is planned for 0.3.0 immediately after block 6 (D439).

#### Envelope details review (0.3.0 stage 1.2)

**Design approved (D367).** Open the [details gallery](design/envelopes-030/details.html) to compare the desktop and phone dialogs. These previews extend the [Home dialog](design/home-dark-details.png) for the Envelopes page. The examples illustrate the intended 0.3.0 release and a separate block 1 state.

| Spending envelope | Desktop, 1440 × 960 | Phone, 390 × 844 |
| --- | --- | --- |
| Light | [Dialog](design/envelopes-030/details/desktop-everyday-light.png) · [Full page](design/envelopes-030/details/desktop-everyday-light-full.png) | [Dialog](design/envelopes-030/details/phone-everyday-light.png) |
| Dark | [Dialog](design/envelopes-030/details/desktop-everyday-dark.png) · [Full page](design/envelopes-030/details/desktop-everyday-dark-full.png) | [Dialog](design/envelopes-030/details/phone-everyday-dark.png) |

- Keep the full name, type, folded envelope, favorite and close controls in the header. Show the current balance beside spending for the selected month, or the target and progress for savings. Include the description and linked categories when present.
- Put “Пополнить”, “Перераспределить” and “Добавить расход” below the summary. A deficit replaces the top-up shortcut with “Покрыть дефицит”. Disable outgoing reallocation without a positive balance and archive while a deficit remains. Keep archive and edit in the footer.
- Start the movement history at the selected month. Offer period navigation and filters by movement type and category. Filters affect only the list. Show the opening balance when nonzero in an unfiltered month. An expense row opens its transaction editor. Keep allocations and reallocations in envelope history only.
- In the spending example, the April allocation of 20,000 RUB and purchases of 4,000 and 1,000 RUB leave 15,000 RUB. The savings example starts at 1,200,000 RUB. Two allocations and an incoming reallocation bring the balance to 1,250,000 RUB, half the target.
- Follow the [release sequence](DEVELOPMENT_PLAN.md#030--envelopes-and-funding) and D246. In block 1 keep future actions visible and disabled. Introduce links, filters and zero-balance archive in block 2, spending and deficit coverage in block 4, funding in block 5 and manual reallocation and positive-balance archive in block 6.

#### Envelope confirmations and errors (0.3.0 stage 1.2)

**Design approved (D369).** The [comparison gallery](design/envelopes-030/confirmations.html) shows all four scenarios on desktop and phone in both themes. Select a preview to see the full screen.

| Scenario | Approved interaction |
| --- | --- |
| [Change type](design/envelopes-030/confirmations.html#type) | Compare the current and proposed types before saving. Moving “Здоровье” from everyday spending to savings keeps 4,000 RUB in the envelope and counts it toward the 20,000 RUB target. Show 20% progress. Cancel returns to the editor. Follow the [type change rules](BUSINESS_LOGIC.md#envelope-creation-and-editing). |
| [Favorite limit](design/envelopes-030/confirmations.html#favorite) | D368 confirms a notification. The mockups use a three-second amber warning at the bottom right, above the bottom navigation on phones. Announce “В избранном уже 6 конвертов. Сначала сними одну звёздочку.” as a status message and allow early dismissal. |
| [Duplicate name](design/envelopes-030/confirmations.html#duplicate) | Show the error below the name in the approved editor. Preserve the draft, including the selected type, icon and color. Disable both creation actions while the name conflicts with another active envelope in this budget. |
| [Discard changes](design/envelopes-030/confirmations.html#discard) | Reuse the [shared confirmation](../templates/shared/confirm.html) after a change. Cancel returns to the draft. Confirming closes the editor without saving. |

The [release boundaries](DEVELOPMENT_PLAN.md#release-verification-and-boundaries) defer the daily allowance until 0.6.0. The approved 0.3.0 type dialog omits that comparison until the calculation is available. D95 still applies once the allowance ships.

#### Shared palette

Use the [shared palette and selection rules](design/envelope-palette.md) for accounts, envelopes, expense categories and income sources. Show all 80 colors in 10 columns and 8 rows in palettes at least 400 px wide. Use the compact account layout with 37 px rows and 24 px swatches for fine pointers. Narrow palettes show four scrollable rows of six colors with 44 px row height. Show names on hover and keyboard focus. Omit printed labels, numbers and hex codes. The [light](design/create-palette-80-light.png) and [dark](design/create-palette-80-dark.png) previews illustrate manual selection. Ignore the six early icon shortcuts (D210).

#### Icon picker

Use one control for the confirmed icon (Q916). Follow the [catalogue order](../shared/icons.json) across all four object types. Give each icon an accessible name. Hide individual names and numbers in the picker. See the [approved groups](#icon-review-history). Use rounded strokes in the theme foreground in the picker and white strokes with a thin dark outline on colored envelopes. Defer keyword and synonym search until after the MVP.

**Desktop icon picker (Q909–Q917).** All 482 icons in 15 groups are approved. Use layout A. Keep the title, left navigation and bottom actions fixed while the continuous eight-column grid scrolls. Selecting a group scrolls to its heading.

| Desktop layout | Light | Dark |
| --- | --- | --- |
| Approved layout A | [Light](design/icons-layout-wide-light.png) | [Dark](design/icons-layout-wide-dark.png) |

**Mobile icon picker (provisionally approved, stage 3.8).** Use five columns and a group dropdown above the grid. Selecting a group scrolls to its heading. Keep the title, dropdown and actions fixed while the icon list scrolls. Use the same selection and confirmation behavior as on desktop. Revisit the layout after testing it in the application.

Highlight the pending selection with a mint background, outline and checkmark. Apply it only on “Выбрать”. Cancel discards the pending change. Reopening scrolls to the confirmed icon and highlights it.

Use [IconField](../shared/icons.py) on a Django form, render the field with its label and include `{{ form.media }}` after the theme stylesheet. Set the initial value to the saved symbol ID when editing. The [catalogue](../shared/icons.json) supplies the group, accessible name and SVG path. Use the validated ID to look up the symbol in `ICONS_BY_ID`. A group change only navigates the list. Only a confirmed icon change marks the parent dialog as edited.

#### Envelope links and actions

**Stage 2.1 approved (D377).** Open the [interactive picker](design/envelopes-030/links.html). The [desktop light](design/envelopes-030/links/1440-partial-light.png), [desktop dark](design/envelopes-030/links/1440-partial-dark.png), [phone light](design/envelopes-030/links/390-partial-light.png) and [phone dark](design/envelopes-030/links/390-partial-dark.png) examples show a parent with one exclusion. Distinguish automatic inheritance from individually selected children in the hint. Show the previous envelope alongside an assigned child. Apply changes to the draft only. Review reassignment separately in 2.2.

**Stage 2.2 approved (D378).** Compare [Settings and reassignment](design/envelopes-030/defaults.html). Show the current and proposed envelopes. Confirm on save and list inherited changes separately from retained overrides. Past expenses and balances stay unchanged.

**Stage 2.3 review feedback.** Populate the history section in the existing [envelope details dialog](../templates/envelopes/details.html). Follow the [account archive page](../templates/accounts/archive.html) with a desktop table and phone cards. Open archived envelopes in read-only details with a restore action.

**Stage 2.3 approved (D379).** Compare [movement history, archive, restoration and deletion](design/envelopes-030/archive.html). The populated examples use fictional future movements. Block 2 starts with empty history and requires a zero balance for archiving.

Required, everyday and discretionary envelopes can link multiple scheduled payments, including new ones created from this flow.

See the light [categories](design/picker-categories.png) and [payments](design/picker-payments.png) dialogs. Use the [shared icon picker](#icon-picker) without search in both themes.

**Approved dark dialogs.** See [everyday](design/create-everyday-dark.png), [required](design/create-required-dark.png), [savings](design/create-savings-dark.png), [categories](design/picker-categories-dark.png) and [payments](design/picker-payments-dark.png).

Show current envelope assignments in the category picker. Select all children when selecting a parent and allow individual exclusions. Show a partial selection when appropriate. Use “Платежи” with a selected count and monthly total. List one-time payments separately. Preserve the draft during payment creation and return to the picker with the new payment selected. If creation of the envelope is canceled, ask whether to retain the new payment without a link.

### Editing and archive review

Prefill the creation form for editing. Show actual spending and the read-only balance in the preview. Offer “Отмена” and “Сохранить изменения”. Confirm [type changes](BUSINESS_LOGIC.md#envelope-creation-and-editing) before applying them. Hide deletion unless the envelope qualifies under [archiving rules](BUSINESS_LOGIC.md#archiving).

When the daily allowance is available, show today's available amount before and after a type change (D95). For an eligible deletion require a short confirmation explaining that deletion is irreversible.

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
| Accounts | Group cards by account type, toggle balance visibility and choose a default account for new transactions. Version 1.0 adds a grouped table and manual ordering within groups. Open filtered Transactions from each card. |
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

Keep three stacked tables (D177). Expand spending groups by default. Keep borders around plan amounts, including calculated totals. Name the previous month in the copy action, for example “Скопировать апрель”. In savings show “Накоплено”, “Цель”, “Рекомендация” and “План”. Add “Факт” once the month starts.

**Q746–Q750.** Reserve a full banner for Baksik. Omit “Как рассчитано”. Keep the section totals beside their headings and treat the draft row spacing and hierarchy as provisional. Selecting an outlined spending group subtotal reveals its categories for manual edits. Recalculate the subtotal from those edits without redistributing amounts automatically.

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

### Block 5 screen review

**Stage 5.3c approved (D438).** [Funding prototype](design/envelopes-030/fund.html) and [gallery](design/envelopes-030/fund-gallery.html). The examples cover the receipt and opening prompts, the period, editable contributions, calculated coverage, limited funds, excess and confirmation by group. The examples start on March 10, 2027. Only the period type is remembered. No account data is written.

**Stage 5.3b approved (D437).** [Expense prototype](design/envelopes-030/pay.html) and [11 states in both themes](design/envelopes-030/pay-gallery.html) use the March 10 ЖКХ fixture. Keep the category in the envelope selector. Suggest one exact outstanding match with a visible opt-out (D421), or let the owner select one bill manually (D428). A partial payment requires an explicit decision about the remainder. Show excess without carrying it forward (D427). Preview the envelope balance (D414). Correction and deletion illustrate the effect on the linked bill. These independent examples do not persist changes or simulate deficit coverage.

**Stage 5.3a approved (D436).** [Gallery of 13 states](design/envelopes-030/link-gallery.html) and [interactive examples](design/envelopes-030/bill-links.html) use fictional March 2027 data. Check empty envelope details, the envelope editor and individual bill management together. The phone editor capture is scrolled to Categories with the live preview visible.

- One “Добавить платёж” action opens selection or creation. Keep Categories below the envelope type in both create and edit forms. Open bill selection from a compact link below the description. Keep the payment list and outstanding amounts in envelope details.
- Keep the envelope draft when creating a bill. Show reassignment, unlinking, incompatible type and unsaved draft decisions under D91–D93. Removing a link leaves paid history and envelope funds intact.
- Open a bill by its name to see prior payments, due dates and coverage. The menu links to the reviewed property examples. Payment posting belongs to stage 5.3b.

These local examples reset on reload. The editor uses a subset of icons. Broader financial actions are placeholders.

**Stage 5.3a creation and envelope details approved (D433).** Open the [interactive preview](design/envelopes-030/bills.html) and choose “Добавить платёж”. Close the dialogs to switch themes. The initial fixture is January 8, 2027. The preview changes only in-memory sample data. January is the only displayed month. Actual expense posting remains outside this preview.

**Approved amount and cancellation previews (D434).** Compare [amount changes and cancellations](design/envelopes-030/bill-review.html) in both themes or open the [interactive March example](design/envelopes-030/bill-series.html). The amount editor previews three months and preserves April’s override (D424). Cancellation defaults to one bill and explains partial closure (D429).

**Approved property previews (D435).** [Name, due date and recurrence previews](design/envelopes-030/bill-review.html) use independent March examples. Use a single occurrence by default for name and date, plus a prospective series choice. A move to day 31 uses April 30 and May 31. Removing repetition keeps March and cancels future unpaid bills. Enabling repetition for a one-time bill creates monthly dates. These are mockups only. The March-only date picker is a fixture limit. Preserve names on earlier occurrences.

| State | Desktop light | Desktop dark | Phone light | Phone dark |
| --- | --- | --- | --- | --- |
| New bill | [View](design/envelopes-030/bills/create-desktop-light.png) | [View](design/envelopes-030/bills/create-desktop-dark.png) | [View](design/envelopes-030/bills/create-phone-light.png) | [View](design/envelopes-030/bills/create-phone-dark.png) |
| Envelope details | [View](design/envelopes-030/bills/details-desktop-light.png) | [View](design/envelopes-030/bills/details-desktop-dark.png) | [View](design/envelopes-030/bills/details-phone-light.png) | [View](design/envelopes-030/bills/details-phone-dark.png) |

**Stage 5.3 approved scope (D433–D438).** Use current templates and shared controls. Older images below are references for individual states. Verify the existing entry points and the preselected envelope during implementation.

**Live entry points.** Use [Envelopes](../templates/envelopes/overview.html) to review the Baksik warnings, manage bills, or start distribution. The [distribution page](../templates/envelopes/allocation.html) uses the shared shell and the existing calculator mascot. Deficit rows open the settlement dialog. Its confirmation refreshes the draft. Explicit bill links take effect independently of funding. A receipt prompt uses the next 30 days as a reference. Distribution restores the selected period type. The current date picker accepts dates through the end of the month 120 months ahead. This bound and the matching horizon are implementation choices for owner review. D429 uses a separate destructive confirmation inside the cancellation flow for an erroneous, unused bill or series. The server checks payment links, retained expense snapshots, closures and cancellations before deletion.

- Extend the [envelope details](../templates/envelopes/details.html) and editor with bill links, empty and populated lists, coverage, overdue and partial amounts, payment and top-up actions. Keep alerts inside the existing Baksik panel.
- Add a shared bill editor for one-time and monthly bills, single and series edits, protected overrides and cancellation (D420, D423–D424, D429).
- Extend [expense entry](../templates/transactions/expense.html) and [corrections](../templates/transactions/detail.html) for suggested and manual links, partial, excess and unlinked expenses (D421, D427). Multi-selection belongs to block 7.
- Adapt the receipt and positive opening prompt. Reuse distribution and top-up actions on Home, Envelopes, creation and details.
- Adapt the table, period picker, required fill, sticky summary, over-allocation and group confirmation. Show actual amounts and calculated bill coverage (D425, D430). Omit unavailable planning, daily allowance and saved-draft features. Check desktop and phone layouts in both themes.

### Distribution references

After an eligible receipt at or above 1,000 RUB (configurable in version 1.0), show the receipt, previous unallocated funds, combined available amount and required top-up. Offer “Распределить сейчас” and “Позже”.

Use a dedicated page under Envelopes with top navigation, a return link and a table with collapsible groups. Show envelope, monthly plan, spending, current balance, suggested top-up, editable allocation and projected balance. Offer “Заполнить обязательные”. Version 1.0 adds per-group “Заполнить по плану”. Show how much an override exceeds the suggestion.

Update available funds, draft allocations, remainder, mandatory funding gap, estimated savings capacity and today's available amount before and after the draft. Follow the [financial rules](BUSINESS_LOGIC.md#suggested-envelope-funding).

**Q355 initial previews.** [Receipt](design/allocation-income.png), [initial table](design/allocation-start.png), [required payments](design/allocation-required.png), [complete draft](design/allocation-full.png), [shortfall](design/allocation-shortfall.png) and [confirmation](design/allocation-review.png). Baksik with the calculator is temporary.

**Q356–Q366 accepted behavior.** Use the approved general layout and adjust spacing if necessary during implementation. For spending groups use “Конверт”, “План на месяц”, “Потрачено”, “Сейчас”, “К пополнению”, “Распределить” and “После распределения”. For savings use “План взноса” and “Внесено за месяц” in the plan and activity columns. Omit favorite controls on this page. Suggestions are informational. Users enter amounts manually or trigger group fills. Allow clearing an individual field, resetting a group and resetting all with confirmation. Group fills preserve manually entered values, including explicit zeros, unless the user explicitly chooses to overwrite them.

**Required payments (D421).** Show a unique amount match in the expense form with “Изменить” and “Не связывать”. For multiple matches leave the choice to the owner. In envelope details, “Оплатить” opens the prefilled expense for review before saving. Offer “Не повторять” and “Ежемесячно” for a dated bill (D423).

**Partial bill payments (D427).** Show the remaining amount inline with “Доплачу позже” and “Закрыть платёж”. Start with neither selected. For an excess show the difference without another prompt.

**Multiple bills (D428, block 7).** Show checkboxes, selected count and total. “Добавить” creates one editable expense line per selected bill.

**Monthly amount changes (D424).** Default to “Только к этому платежу”. Offer “К этому и всем последующим” with the effective date. If later bills have individual overrides, explain before saving that their amounts will be preserved.

**Cancellation (D429).** Default to “Только этот платёж”. Offer “Этот и все последующие” with the cutoff date. Show the remaining amount being closed for partial payments.

Show calculated coverage and shortfalls per bill. Allow editing only the suggested envelope contribution (D422, D430).

**Required-payment period (D425).** Offer “На ближайшие 30 дней” by default, “До конца текущего месяца”, “До конца следующего месяца” and “До выбранной даты”. Restore the last choice. For a custom period, request a new end date before autofill. Keep manual allocation available.

Keep the available, allocated and remaining totals visible in a compact pinned summary without Baksik as the user scrolls. Highlight a negative draft remainder and the excess in berry and disable the review action. On review, summarize the totals per group. Leaving the page ends the MVP draft. Version 1.0 saves entries on departure, rechecks balances on return and offers to resume or start over.

**Q368–Q372 approved previews.** [Light theme](design/allocation-light-v2.png), [over-allocation](design/allocation-overage.png), [pinned summary](design/allocation-sticky.png) and [dark theme](design/allocation-dark.png). Confirm distribution using group totals without expandable lists. Use the shared palette, icons and spacing. The [approved distribution scene](design/allocation-baksik-v1.png) shows Baksik sorting coins into three envelopes. Omit the saved-draft indicator in the MVP. Only required-payment autofill is available until 1.0.

Group planned expenses without envelopes in a separate list. Offer to create an envelope, link an existing one or leave the category unlinked. Show a dash for an envelope without a plan and zero for a fully funded plan. Keep manual funding available in both cases.

For savings, show the existing balance, monthly contribution plan, contributions this month and remaining contribution. See [funding calculations](BUSINESS_LOGIC.md).

## Manual envelope reallocation

For archive confirmation, show each active bill with a choice of eligible replacement envelope or “Без привязки” (D442). Keep these choices independent of the balance split. Confirm them together with archiving.

In envelope history show the confirmed split and shared comment. Use ordinary reallocation for corrections. Omit edit, delete and undo controls for confirmed splits (D449).

For a source with active bills, show the editable D425 period shared with distribution, its inclusive end date and the amount that can move without reducing coverage (D446). Hide the period control for sources without bills.

Compare current and projected free funds in the reallocation summary (D444). Show separate rows for total envelope deficits and the budget gap when either value in the respective row is nonzero. For negative destinations show how much covers the deficit and how much remains for spending.

Open a centered modal above the dimmed page from “Перераспределить” in the Envelopes toolbar or a specific envelope's details. Preselect the source when launched from its details. Present a searchable envelope selector with five type groups, icons, names and current balances. Allow a positive source envelope to fund one or several destination envelopes or return funds to “Нераспределённые”.

Show an editable amount and “Вся сумма” shortcut, with the amount available for the selected destination accounting for other entered amounts. Provide a control to add a destination and show the total to redistribute. Show current and projected balances for all participants. Preview today's available amount when affected. Use the existing berry feedback and disable confirmation if the total exceeds the source balance. Show required payment due dates and projected shortfalls before confirmation, and changes to savings-goal progress when funds are withdrawn. Use an optional comment and one confirmation for the whole movement. See the [rules](BUSINESS_LOGIC.md#manual-envelope-reallocation).

**Q384–Q388 approved layout and behavior.** Use the single-destination and split-destination compositions in both themes. Render the same form structure in each theme, including the current balance in each selected recipient row, aligned inputs, the same balance preview and totals, and consistent control placement. Place the amber warning and its acknowledgement immediately after the balance and allowance totals and before the comment. The acknowledgement starts unchecked and confirmation remains disabled until selected when required. For many recipients, scroll the content within the modal and keep the total and footer buttons pinned.

**0.3.0 stage 6.3a approved (D451).** [Interactive gallery](design/envelopes-030/reallocation.html) and [desktop and phone captures](design/envelopes-030/reallocation/) use shared controls and dialogs. Show free funds instead of the future daily allowance. Keep the total and actions visible while scrolling. “Вся сумма” uses the source balance remaining after the other rows. No data is saved.

**Stage 6.3b approved (D452).** The same gallery includes [deficit coverage](design/envelopes-030/reallocation/deficit-desktop-light.png), [combined shortfalls](design/envelopes-030/reallocation/gap-desktop-light.png), [release during a gap](design/envelopes-030/reallocation/both-desktop-light.png) and [bill acknowledgement](design/envelopes-030/reallocation/bills-desktop-light.png). Show the split inline, keep the general warning with the mascot and reset acknowledgement when the amount or period changes. The example uses January 28 through February 28, 2027 for custom dates.

**Stage 6.3c approved (D453).** In the [gallery](design/envelopes-030/reallocation.html), [move the entire balance](design/envelopes-030/reallocation/archive-desktop-light.png) and then [resolve each bill](design/envelopes-030/reallocation/links-desktop-light.png). Allow going back before a single atomic confirmation. Preview coverage using final destinations and links, including [unlinked bills](design/envelopes-030/reallocation/unlink-desktop-light.png). The example uses month end. Expand a movement to show the same split and comment from the [archived source](design/envelopes-030/reallocation/outgoing-desktop-light.png) or [recipient](design/envelopes-030/reallocation/incoming-phone-dark.png). Only the participant amount affects that envelope.

Earlier references. Single-destination references in [light](design/reallocation-single-light.png) and [dark](design/reallocation-single-dark.png), split destinations in [light](design/reallocation-split-light.png) and [dark](design/reallocation-split-dark.png). Background amounts and envelope color variations are illustrative.

The warning previews in [light](design/reallocation-warning-light-v2.png) and [dark](design/reallocation-warning-dark-v2.png) use the same field order and show the initial unchecked acknowledgement with disabled confirmation. Both are approximations of the shared component's exact geometry.

## Overspending and month-end review

Show the shortfall and funding choices immediately when an expense exceeds its envelope balance. Keep this prompt distinct from the warning for an overdrawn account.

**Envelope deficit coverage (Q389–Q402).** Open a centered “Покрыть дефицит” modal using the shared reallocation form style. When recording an expense, show the affected envelope, expense amount, balance before the expense and amount requiring coverage. Display funding sources in priority order with their saved icons, names, current available amounts and editable contribution inputs. Show savings, reserves and required envelopes under “Другие источники”, with applicable protection and shortfall warnings. Offer “Предложить распределение” to populate a user-editable proposal according to the existing [coverage rules](BUSINESS_LOGIC.md#envelopes-and-commitments). Show the amount covered, remaining deficit and projected balance. Allow partial coverage and provide “Сохранить” and “Покрыть позже” actions during expense entry. Use “Сохранить” for both full and partial coverage. Closing with the X returns to the expense form with its entered data intact.

Within each priority, suggest contributions proportional to available balances (D419). When reducing a covered purchase, show the proposed returns in reverse funding order and let the user adjust the amounts before saving (D418).

For an existing deficit, open coverage from the Envelopes Baksik panel or the envelope details (D101, D367). Keep the action inside the panel alongside any account warning. When several balances are negative, let the owner select the envelope. Show its current shortfall and retain any unpaid remainder after saving. Closing without saving leaves all balances unchanged.

When one expense affects several negative envelopes, show one dialog with a separate coverage block for each. Provide a direct entry point from Baksik's deficit warning and the affected envelope details to cover an already recorded deficit. In that case the modal displays the current deficit and confirms reallocation only.

**Q398–Q402 approved previews.** Full coverage in [light](design/deficit-full-light.png) and [dark](design/deficit-full-dark.png), partial coverage in [light](design/deficit-partial-light.png) and [dark](design/deficit-partial-dark.png), and three funding sources in [light](design/deficit-multi-light.png) and [dark](design/deficit-multi-dark.png). All states use the same component structure. Use the approved “Сохранить” text in place of “Сохранить с покрытием” shown in the previews. Actual envelope icons, colors, balances and geometry follow the shared components during implementation. The example uses a 3,000 RUB expense, 1,000 RUB envelope balance and 2,000 RUB deficit. Partial coverage applies 1,500 RUB and leaves a 500 RUB deficit.

### Upcoming payment funding (Q403–Q410)

The upcoming payment warning identifies the payment, days remaining, payment amount and unfunded amount. Offer “Пополнить” to open a centered modal using the deficit-coverage layout. Show the linked envelope, due date, payment amount, funds reserved for that payment and the remaining top-up in amber. Reuse the source picker, editable priority-based proposal, additional protected sources and partial funding behavior. Show the projected shortfall, projected envelope balance and change in today's allowance. Keep warnings visible until fully funded. For an unlinked occurrence, show the amount to reserve and offer an optional existing envelope link. If estimated income has a date before the due date, show the expected amount and date in a separate informational area. See the [funding rules](BUSINESS_LOGIC.md#funding-upcoming-payments).

**Q412–Q415 approved previews.** [Light theme](design/payment-funding-light.png) and [dark theme](design/payment-funding-dark.png) use identical form structure. The fictional example shows a mortgage due in five days and a 3,000 RUB funding gap; an earlier estimated salary is shown separately. If several dated receipts are expected before the payment, list them compactly in date order. Hide the informational area when there are none. For an overdue payment, display the elapsed number of days in red, e.g. “Просрочено на 2 дня”. The preview funds the full gap from unallocated money and demonstrates that today's allowance is unchanged when the shortfall was already deducted.

Offer review now or later when a month ends. Show income, planned and actual spending, spending variance, income less spending and actual savings contributions. Let users review remaining funds and confirm reallocations. Version 1.0 adds category highlights, savings plan performance, daily overrun counts, outstanding commitments and previous-month trends to this summary.

## Accounts overview

**Stage 3.5 (D399, D416).** All owned accounts contribute to the budget. The account editor retains the separate display preference. The account exclusion switch and badge have been removed. Earlier desktop and phone examples with two inclusion switches, excluded accounts and boundary transfer warnings are historical for those states. Keep the layouts for unchanged elements. Use the [approved account example](design/envelopes-030/review-34.html#create) for the two summary labels (D415).

**Account creation (stage 3.6a).** Show the [budget and unallocated amounts](../templates/accounts/funding.html) before and after a positive opening. A deposit can reduce an existing shortfall. Show the remaining gap or its resolution. Changing headline visibility alone leaves this comparison unchanged. General distribution remains in block 5.

**Shared summaries (D353).** Home, Accounts and Transactions use two equal-width cards with the same height and a 20 px gutter. Stack them at 860 px and below. Match the Home gradient, spacing, mascot scale and action area. Scale the headline amount to fit its column. On Accounts, show the overall balance to the left of the wallet mascot. Place Create account, Transfer and Reconcile balances beneath it. The adjacent card shows the budget balance and active and archived account counts. The eye hides both monetary amounts. This replaces the [compact laptop summary](design/accounts-summary-b.png) from D332.

**Stage 4.5.1 approved.** The later compact layout below supersedes the desktop grid in these references. [Light desktop](design/accounts-filled-light-v2.png) and [dark desktop](design/accounts-filled-dark-v2.png) use the shared shell and five fictional accounts. The approved order is debit, savings, cash, then other when present. The bank-card illustration is approved. The 40,000 RUB reserve is outside the budget. The archive is empty.

**Stage 4.5.2 approved.** [Light empty page](design/accounts-empty-light-v1.png) and [dark empty page](design/accounts-empty-dark-v1.png) show the first visit with no accounts. Both totals and the archive count are zero. Replace the groups with a prompt explaining that the first account becomes the default. Emphasize “Создать первый счёт” in the center and keep the header action secondary.

**Q421–Q430 approved behavior.** Provide “Создать счёт”, “Перевод” and “Сверить балансы” at the top. Keep the mint-to-blue gradient banner. Use the original [Baksik with a wallet](../static/accounts/11-wallet.png) in both themes. Allow the ears to extend above the banner without increasing its height or obscuring actions and amounts. Distinguish the headline amount selected for display from the full budget. Hiding an account from the headline cannot change the budget or daily allowance. See [account reporting](PRD.md#account-reporting).

Use the [account release scope](DEVELOPMENT_PLAN.md#block-4-stages). Version 1.0 remembers the chosen mode. Show account name, saved icon and color, current balance, optional bank, account type and a default-account marker where applicable. Use a distinct account card style with shared gradients, corners and outlines. Omit favorite controls and all card-number digits. Let the user conceal balances globally or for an individual account. Concealment is a visual preference independent of headline selection. Show current balances on the overview and balance trends in Analytics.

**Q431–Q437 approved composition.** Use one column per account type and stack its cards vertically. From 1024 px reserve equal columns for debit, savings and cash when any account is active (D340). Empty columns show a heading and a zero count without a subtotal or toggle. Show Other only when populated, on the next row. Below 1024 px hide empty groups and allow two columns from 761 px or one below that. Preserve table structure C for the future list mode. Group all accounts by type in either view and remove the grouping selector. Show the number of accounts and sum of balances in each group heading. Keep one global balance-visibility eye next to the page title, individual visibility controls and the “По умолчанию” label. In a new fixture with 205,000 RUB on all accounts and 40,000 set aside in a reserve, the budget still contains 205,000 RUB. Preserve the same saved account icon colors across presentation modes.

**Stage 4.6.3 accepted.** A collapsed group keeps its count and subtotal visible. Global concealment masks every amount and disables the individual controls. Restoring global visibility preserves any earlier individual masks. Reloading or revisiting the overview resets both controls and expands all groups. The [overview script](../static/accounts/overview.js) keeps these choices in page memory only. Concealment provides visual privacy only.

**Q438–Q444 reference previews.** Earlier MVP cards (superseded by stage 4.5 and the compact layout) in [light](design/accounts-cards-light.png) and [dark](design/accounts-cards-dark.png), version 1.0 type-grouped table in [light](design/accounts-list-light.png) and [dark](design/accounts-list-dark.png). All four show the same three groups and their sums. Align spacing and typography with the approved shared components during implementation.

Keep cards as the first-visit default in 1.0. When no accounts are active, keep the first-account screen. In the MVP, place the default account first within its group. Sort all remaining cards within each group by creation time, newest first, regardless of the opening balance date (D245). Users may collapse a type group during the current visit, with all groups expanded on the next visit. Keep the “Архив” link at the bottom with the archived account count. The global visibility control conceals all monetary amounts on the overview, including both headline amounts, group totals and individual account balances. The individual controls affect the selected account's displayed balance only.

## Account creation

**Stage 4.5.3 approved.** [Light creation dialog](design/account-create-light-v2.png) and [dark creation dialog](design/account-create-dark-v2.png) show a completed fictional savings account form before submission. The user has entered 40,000 RUB and selected the coins icon and color 18. The preview shows the account outside the budget. The underlying overview excludes the unsaved account.

**Stage 4.5.4 approved.** [Light edit dialog](design/account-edit-light-v2.png) and [dark edit dialog](design/account-edit-dark-v2.png) show the fictional default debit account with a read-only balance of 45,000 RUB. Both inclusion switches are on. Show the opening correction link while the opening is the only movement. Keep reconciliation visible and disabled until available.

**Stage 4.5.5 approved.** [Light opening correction](design/account-opening-correction-light-v1.png) and [dark opening correction](design/account-opening-correction-dark-v1.png) show the same fictional account. The proposed opening changes from 45,000 RUB on April 10 to 50,000 RUB on April 8, 2026. Both headline totals increase by 5,000 RUB without recording income. The current balance remains read-only. Continuing to confirmation does not save changes.

**Stage 4.5.6 approved.** Each panel is an independent example. The [light confirmations](design/account-confirmations-light-v1.png) and [dark confirmations](design/account-confirmations-dark-v1.png) cover opening correction, inclusion of an unallocated reserve, default replacement and discarding a draft. The [light errors](design/account-errors-light-v1.png) and [dark errors](design/account-errors-dark-v1.png) show inline validation, a stale draft, a lost response and a blocked correction. Keep the form and creation key on retry. Returning to the form preserves edits. Warn before replacing a draft with current data.

Explain the difference between correcting the opening balance and adjusting today's balance. In 0.1.0, offer a separate opening correction while the account has only its opening movement. Show the previous and proposed amount, date and affected totals. Require confirmation and allow cancellation. Keep the current balance read-only.

**Account form review (D350–D352).** Disable browser autocomplete for the account name on creation and editing. On creation and editing, show the type prompt only in the empty field. Keep the optional bank for non-cash accounts, comment, headline display switch, default account and any required replacement under “Доп. настройки”. Start collapsed on each opening. Preserve values when collapsed and reveal errors in the section before focusing an invalid field. Keep the balance fields in the main form. Opening settings must work on the first click even with an empty name. Use compact spacing for the account palette and preview while retaining all 80 desktop colors (D351). Place the preview below the balance and the settings button beside the preview heading. Slide and fade between appearance and extra settings in the right column over 280 ms. Keep the dialog, button and preview in place. Only the visible panel accepts input. Respect reduced motion. Stack the panels below the preview on narrow screens. Use 44 px switch rows with no extra gap.

On phones, omit the repeated settings heading and start the comment at one line. Keep the bank and comment labels visible beside their fields on shorter screens. Place the first account explanation with the disabled switch. Keep all 80 colors accessible by scrolling the palette. Preserve the form's own scroll when the visible fields, messages or keyboard leave too little room for the entire form.

**Q445–Q455 and Q457–Q463 approved behavior.** Use a centered two-column modal, with account data and collapsible settings on the left and shared icon and palette pickers and a live account-card preview on the right. Require a unique active name and show duplicate-name feedback directly below the name field. Show a brief explanation of the selected type. Offer “Другой” as a fixed choice without an extra type name field. Bank name is optional, with suggestions from the user's previously entered banks, and is omitted for cash accounts. Start the opening balance at zero, reject negative amounts for every account type and allow the user to enter its observed date today or in the past. The user manually chooses the icon and palette color. Disable creation until all required inputs are valid. Show a default-account switch and replace the previous default when a different account is selected. Require one default account whenever active accounts exist.

Keep “Учитывать в общей сумме на счетах” as a display option, enabled by default for all types. A type edit preserves this setting and all envelope assignments. After a positive opening offer the standard allocation flow, including the option to set aside existing savings or defer. Explain that money remains unallocated until assigned.

In the edit dialog prefill saved data, show the current balance in the live preview and offer a separate “Сверить баланс” action. Follow the [account balance rules](BUSINESS_LOGIC.md#accounts-and-reconciliation).

**Opening correction (D410, stage 3.6a).** For an [eligible correction](BUSINESS_LOGIC.md#opening-balance-corrections), show the opening amount before and after the edit, projected total cash, assigned money and any remaining gap. Reuse the shortfall warning from D406. Allow confirmation without selecting envelopes. Keep the account open and retain its assignments. Use correction wording and preserve the separate reconciliation action. The [comparison](../templates/accounts/opening_funding.html) appears in the editor and again at confirmation. Clearing or invalidating an amount clears its projected figures.

**Q457–Q458 earlier reference previews (superseded by stage 4.5).** Savings account creation in [light](design/account-create-light.png) and [dark](design/account-create-dark.png), debit account editing in [light](design/account-edit-light.png) and [dark](design/account-edit-dark.png). The creation example shows headline inclusion enabled and budget inclusion disabled by default; the edit example shows a read-only current balance with the reconciliation action. Preview card shape, swatches and icons follow the eventual shared components and curated palette. The dimmed account overview is illustrative.

Automatically mark the first active account as default. When the user deselects or archives the default, offer to select a replacement if another active account exists. If all accounts are archived, designate the next created account as default.

When the last account is archived, keep planning and history accessible. Offer “Создать счёт” or “Восстановить счёт” when the user tries to record a transaction.

## Account reconciliation, archive and details

**Stage 3.7b.** In the [review dialog](../templates/transactions/reconciliation.html), show the observed result, free money used and outstanding amount for a decrease. Keep reserves and required envelopes under additional options. Show remaining balances as amounts change. Let the owner expand the before and after amounts, including any budget gap. Require full coverage and explicit acceptance of a new or increased overdraft (D404). Reset choices when the account or observation changes. For an increase, show available free funds and explain when they can be distributed.

**Approved for 0.2.0 (D320)**

| Balance | Laptop light | Laptop dark | Phone light | Phone dark |
|---|---|---|---|---|
| Match | [light](design/reconciliation-020-match-laptop-light.png) | [dark](design/reconciliation-020-match-laptop-dark.png) | [light](design/reconciliation-020-match-mobile-light.png) | [dark](design/reconciliation-020-match-mobile-dark.png) |
| Difference | [light](design/reconciliation-020-difference-laptop-light.png) | [dark](design/reconciliation-020-difference-laptop-dark.png) | [light](design/reconciliation-020-difference-mobile-light.png) | [dark](design/reconciliation-020-difference-mobile-dark.png) |

**Earlier Q687–Q691 references.** The original [light](design/account-reconciliation-light-v2.png) and [dark](design/account-reconciliation-dark.png) previews show a 500 RUB shortfall and direct transaction entry.

In the MVP, “Сверить балансы” lets the user choose one account. Review and save that account individually. Settle the balance and replace scheduled references individually before archiving. Version 1.0 adds multi-account selection and review, the switch to all accounts, an embedded transfer and bulk replacement described below.

Show the recorded balance, observed input and last check date or “Ещё не сверялся”. Initially offer “Баланс верный” without retyping the balance. Show the live signed difference after entry. For a discrepancy show “Добавить операцию”, an optional comment and “Сохранить корректировку”. Below the comment field show “Корректировка изменит баланс счёта, но не повлияет на доходы и расходы.” Hide the hint when balances match. Reserve a separate “Корректировки” row for future Analytics (D341). Defer “После корректировки” to 0.3.0 (D317). Keep transaction history in Transactions.

“Добавить операцию” offers “Расход”, “Доход” and “Перевод” (D318). Open the corresponding form with the reconciled account preselected and the amount blank. After each save, return to reconciliation, keep the observed balance and recalculate the difference. When balances match, hide the adjustment controls and offer “Баланс верный”. Canceling closes the review without posting the adjustment or updating the last check date. Saved transactions remain visible (D319).

If unallocated funds cannot cover a negative adjustment on any account, reuse the deficit coverage source picker. Require the full remaining amount before confirming under the [reconciliation rules](BUSINESS_LOGIC.md#voluntary-reconciliation).

### Account archive

**Q697–Q701.** Sort by archive date, newest first. Show the account icon and name, bank, type, archive date and “Восстановить”. Omit the zero balance column and defer archive search beyond the MVP. The empty archive shows “Здесь будут храниться архивные счета” without artwork in the MVP.

Open read-only Transactions from an archive row for the month of the last visible transaction. Fall back to the archive month in the budget time zone (D333). Offer “Восстановить” in the archive. Confirm restoration in a small modal and show the new name field only if an active account already uses the name. Follow the [archive rules](BUSINESS_LOGIC.md#archiving).

Open the appropriate action from the saved account editor. Protect unsaved edits. If the account has history and a nonzero balance, explain how to settle it and hide the confirmation button. Request a replacement for the default account only when other active accounts exist. With no active accounts, income and expense forms can open the archive in another tab. Refresh the account choices after restoration without clearing the draft.

**Stage 3.6a deletion warning (D406).** For an eligible deletion, show the [projected discrepancy](BUSINESS_LOGIC.md#closing-an-account-or-correcting-a-setup-error) with the remaining cash, current assignments and amount missing. Use conditional wording before confirmation. Offer to review missing activity. Keep deletion available after the warning without requiring an envelope choice. Canceling the preview makes no financial change. After recording an operation or confirming a reconciliation, refresh the available actions. The [lifecycle dialog](../templates/accounts/lifecycle.html) links to Transactions when a gap is projected. Zero-balance archive and restore show the unchanged amounts without a deletion warning.

After deletion keep the gap visible alongside zero free until it clears. Explain why new allocations are unavailable. Keep the budget warning distinct from an individual account overdraft and from an envelope's remaining balance. For a real account that closed, offer to check the balance or record the missing activity and explain when it can be archived.

**Q702 approved previews.** [Light](design/account-archive-light-v2.png) and [dark](design/account-archive-dark.png).

**Stage 3.3 approved previews.** Use [cards on phones](design/account-archive-mobile-v1.png) and the [archive](design/account-archive-confirm-v1.png), [delete](design/account-delete-confirm-v1.png) and [restore](design/account-restore-confirm-v1.png) dialogs in both themes. For a nonzero opening, add the amount to the irreversible deletion warning (D324).

### Account history

In the MVP, selecting an account card opens “Операции” filtered to that account for the current calendar month (D322). Reuse the existing period selector, search and filters. Use a separate pencil button to edit the account and keep balance visibility independent (D335). Show the selected account in a chip beside search even when filters are collapsed. Its close button removes only the account filter (D334).

For a single account, show blue transfers with a minus for outgoing and a plus for incoming amounts. Show one signed daily net in the day header (D331). Follow the [daily account totals rules](BUSINESS_LOGIC.md#history-and-corrections). Show a past balance only in Analytics or on explicit request for a date (D279).

Place the balance line chart in Analytics. Default to seven days and offer one month, three months, one year or a custom range. Defer hover and tap tooltips beyond the MVP. The former [light](design/account-details-light-v2.png) and [dark](design/account-details-dark-v2.png) account page layouts are historical references only.

## Return after inactivity (version 1.0)

Show elapsed inactivity and reconcile accounts first. For each savings and reserve envelope show its previous amount and require confirmation or correction. Preview the envelopes that will reset, combined savings and reserves and the remaining amount to distribute. Let the user retain unpaid bills and skip missed occurrences in bulk. Offer planning from today. Label missing and partially recorded periods separately.

For account and top-level category creation, start with no type selected and require an explicit choice. Subcategories inherit the parent type (D261).

Display dates as DD.MM.YYYY and times in 24-hour HH:MM format unless additional precision is needed (D263).

Disable account creation submission while pending. Preserve the draft and key on network failure. Retry with the same key and issue a new one for the next independent form (D268).

## Mobile account previews

**Stage 4.6.4 overview accepted.** On phones the account grid uses one column with bottom navigation. At 760 px and below, the two totals stack beside Baksik. Long formatted totals get more space in the banner. The card balance controls have a 44 × 44 px touch target.

**Stage 4.5.7 approved.** The 390 × 844 previews show one card per row and fixed bottom navigation. The mascot occupies nearly half the summary banner in both themes. Long forms scroll between a fixed title and action bar. Each comparison puts the label above the old and new values.

| Screen | Light | Dark |
| --- | --- | --- |
| Overview and first account | [Light](design/accounts-mobile-overview-light-v1.png) | [Dark](design/accounts-mobile-overview-dark-v1.png) |
| Create and edit | [Light](design/accounts-mobile-forms-light-v1.png) | [Dark](design/accounts-mobile-forms-dark-v1.png) |
| Opening balance and budget inclusion | [Light](design/accounts-mobile-correction-light-v1.png) | [Dark](design/accounts-mobile-correction-dark-v1.png) |
| Confirmations | [Light](design/accounts-mobile-changes-light-v1.png) | [Dark](design/accounts-mobile-changes-dark-v1.png) |
| Errors and recovery | [Light](design/accounts-mobile-errors-light-v1.png) | [Dark](design/accounts-mobile-errors-dark-v1.png) |

## Stale forms

D267 keeps the form open with entered values intact. Explain the conflict and offer cancellation or refresh. Warn before a refresh would discard edits. Never overwrite automatically. Show a fresh preview and request confirmation again if financial figures changed.

**Stage 4.7.6 implementation.** Creation, editing and opening correction retain their draft after a conflict or connection failure. The refresh action asks before discarding the draft. A failed field check can be retried without modifying input. If the save response is lost, the form locks the submitted fields and retries the original request, including its creation or confirmation token. Creation returns the existing account on a committed retry. Editing and opening correction reject a replay after the revision changes.

**Stage 4.7.7 implementation.** Account forms use a scrollable body with the heading and actions kept visible on narrow or short screens. Name and amount text can wrap within their available space. Icon selection, radio colors, confirmation and cancellation support keyboard input in both themes.

## Block 4 text fields

D259 limits account, category, subcategory and income source names to 100 characters and optional bank names to 150. Allow multiline account comments up to 1,000 characters. Validate lengths in the browser, on the server and in PostgreSQL. Trim outer spaces from names, preserve case and reject line breaks and whitespace-only names. Allow an omitted bank. Never silently truncate input on save. Show an error below an overlong field and retain the input for correction. When shortening a long name for display, keep its full value accessible. Treat all user text as plain text and escape it on output.

If an icon or color is missing, display a neutral fallback without changing the saved selection. Review the fallback appearance with the owner during mockup approval (D262).

## Account fields

Require a name, type, color and icon. Default the opening balance to zero. Offer bank name and a comment as optional fields. Omit payment card numbers. Offer the headline display switch. All accounts participate in the budget (D399).

For credit cards, show the credit limit, outstanding debt, own funds, available credit, minimum payment, payment due date and grace period end date.

## Transaction entry

**Stage 3.4 overdraft warning (D404, stage 3.8).** Reuse the overdraft preview for a new or increased negative balance today (D277, D279, D338). Name each affected account and show its projected balance before confirmation. Offer “Добавить доход” for a missed receipt and retain existing account and transfer choices. Refresh the draft after recording a missing operation. Require explicit overdraft confirmation if still applicable. Keep all other coverage checks.

If the saved balance is still negative, offer “Сверить баланс” inside Baksik’s summary area on Home, Operations and Accounts (D417). Keep the metric visible and place the message and actions below it without a separate card. Reconcile against the posted balance so the same purchase cannot be counted again as a discrepancy. Keep reconciliation optional. Avoid a second modal, a repeat warning or a repayment prompt on unrelated receipts. The [inline offer](../templates/transactions/overdraft_offer.html) opens the affected account or can be dismissed with “Позже”. After a page reload, use only the affected IDs to look up current negative balances. Defer the offer until repeated entry ends and do not open a second review inside an active reconciliation.

**Opening date for the first account (D293).** When opening account creation from an income or expense draft, prefill the opening date with the date shown in that draft. Allow the same date or any earlier date. If the opening date is later, explain the limit beside the field. Keep the transaction date intact when returning to the draft.

**Opening balance hint (D294).** Below the opening balance field, show “Сколько денег было на счёте до этой операции” when the dates match. For an earlier opening date, show “Сколько денег было на счёте на дату открытия счёта”. Update the hint whenever the opening date changes.

**Creating an entry from search (D290).** When a category or income source search returns no matches, offer the corresponding create action. On selection, prefill the editable name with the search text. Apply the usual validation to the final name.

**Date and time (D281).** When opening a standalone income or expense form, initialize the date and time to the current local date and time. Changing the date preserves the displayed time, including a manually entered value. Allow editing the time independently. For missing income started from an expense, follow D280. Allow any time today, including a later time, without a future-date warning (D283). For a later time today, refresh the balance immediately after saving and show the selected time in history (D284).

Disable repeat submission while saving. On connection loss, keep the form populated, communicate the uncertain save status and offer a retry that checks the previous result. If another device changed the balance, show current figures and any new shortfall. Accept a new entry with identical values without a duplicate warning or additional confirmation (D285).

**Canceling a transaction (D288).** Keep any category or income source already saved from the form available in Settings and in the next transaction picker. Discard only the unsaved transaction.

Offer income, expense and transfer in quick actions. Expose other event types in their relevant views. Version 1.0 adds reusable purchase templates.

### Quick expense entry

**0.2.0 implementation, stage 3.** Open “Операции” → “Добавить расход”. Edge screenshots with fictional data show the laptop in [light](design/expense-020-light-1366.png) and [dark](design/expense-020-dark-1366.png) themes and the phone in [light](design/expense-020-light-390.png) and [dark](design/expense-020-dark-390.png) themes. Six shortcuts fit in one row on a laptop and two rows on a phone. This release shows only the account in the preview. Split lines, funding and envelope projections belong to later releases.

**Mobile expense actions (D295).** Place “Отмена” on the left and “Сохранить” on the right. Put “Сохранить и добавить ещё” across the full width below them in both themes.

**First account (D292).** With no active account, offer “Создать первый счёт” inside the expense form. After saving the account, return to the expense draft with that account selected. Preserve all other entered values and refresh the balance preview.

**Inline category creation (D286).** Offer “Создать категорию” even when the category list is empty. After saving the category, return to the expense draft with the new category selected. Preserve every other field, including the amount, account, date, time, funding choice and comment. If the name matches an active category or subcategory in the same budget, show its saved name and offer “Выбрать «Продукты»” using the matching name. On selection, return to the intact expense draft with that entry selected (D289).

Use the Settings “Категория” / “Подкатегория” switch (D291). When switching to “Подкатегория”, retain the current name exactly as entered, including any edits to the search text (D290). Require an active parent and select the saved subcategory in the expense draft (D286).

Above 760 px show up to four category shortcuts followed by “Все” on the same row (D360). On phones put “Все” beside the heading and use two equal rows for four categories or three tiles followed by two for five. Give the selected tile a mint outline and subtle tint. Use branching arrows for “Разделить расход”. In “После покупки”, compare the paying account, affected envelopes and “Доступно сегодня” under “Сейчас” and “Будет”. Use the main text color for ordinary balances and red for negative values.

Later expense designs with envelope features are shown in [light](design/expense-entry-light-v2.png) and [dark](design/expense-entry-dark.png) themes.

With no envelopes, offer inline envelope creation funded from available unallocated money when permitted (D390). If funding falls short, show the uncovered amount and offer [deferred coverage](BUSINESS_LOGIC.md#purchases-during-a-shortfall) (D407). For an existing empty envelope offer available free funds first.

**Q541–Q547.** Open a centered modal with keyboard focus on the compact amount field. Give the amount and paying account equal widths on the first row. Place the category shortcuts and “Все” below. For both expenses and income, open “Все” downward as a searchable overlay without resizing the dialog or moving its actions. Scroll the results after three rows. Use a bottom sheet when there is too little space below. Fade in over 150 ms unless reduced motion is requested. Close on selection, Escape or an outside click (D349). A selection outside the shortcuts temporarily replaces the last shortcut and stays highlighted for the current entry. Keep the selection visible when switching between layouts (D360). Income has up to three source shortcuts. Support numeric input with thousands separated by spaces and kopecks. Version 1.0 adds arithmetic expressions. Show the category, account and funding source directly. D414 updates the D357 phone preview for envelope purchases. Default to the primary account or the account from which entry started. Use the same form on Home, in Operations and during account reconciliation. Default to today and the current time in the budget time zone when opening the form. Place “Доп. настройки” below the category shortcuts on the right, styled like “Все категории”. It reveals the date, time and optional comment. Expand it for errors in these fields and for repeated entries with a retained past date (D343). Version 1.0 adds tags under additional details.

Show frequent categories with icons and names alongside the full searchable list. Rank by purchase count over the last 90 days, breaking ties by most recent use. Fill unused slots with the user's most recently created active categories, skipping duplicates. With no history, fill the available slots with these categories. Offer an optional subcategory only for a category with children. Allow saving with the parent category alone. A missing category shows “Выберите категорию” and blocks saving.

**D391–D393, D397, D399, D407.** For a new purchase on any account, require an amount, envelope, paying account and date. Allow an optional category within the chosen envelope. When starting from an envelope, preselect it. Show the proposed funding, projected envelope balance and any budget-wide gap. Offer “Покрыть сейчас” and “Записать и покрыть позже” for a shortfall. Closing the prompt preserves the draft. Show any remaining negative balance and offer coverage at the next distribution. Keep historical classification-only purchases readable.

**Purchase summary (D414).** After envelope selection, label the final comparison with the envelope name, for example “В «Продуктах» после покупки”. Show its balance under “Сейчас” and its projected remainder under “Будет”. Include only the selected funding and deduct the purchase once. Refresh the comparison when the amount, envelope, account or funding changes. Show a minus sign for a deficit. Keep the paying account in the selector. Omit its before/after comparison and the duplicate envelope line. Keep the separate overdraft warning below. These changes apply on desktop and phone. Income, transfers and the correction or deletion dialogs retain their own previews. Follow the [expense rules](BUSINESS_LOGIC.md#expense-details-and-tags) and the separate [daily allowance rules](BUSINESS_LOGIC.md#daily-allowance).

**Q551–Q553.** Start with one line. “Разделить расход” reveals amounts, categories and funding sources for each line and a live calculated total. After a successful ordinary save, close the modal, refresh affected values on the current page and briefly show “Расход добавлен”. After a successful “Сохранить и добавить ещё”, keep the form open with the account and date, clearing the amount, category, funding choice and comment. For the next expense, set the time to the current time if the retained date is today. For a past date, keep the time of the saved purchase. Let the user edit either value manually (D282).

**Account shortfall (D277, D279, D404).** Check the projected account balance today even for backdated entries. Ask for confirmation when the purchase creates or increases an overdraft. Show the projected negative amount and offer “Сменить счёт”, “Добавить доход” and explicit confirmation of the expense with the negative balance. After saving income, restore the populated expense form and refresh its preview. Let the user review and save the expense separately. If the user cancels the expense after saving income, show the balance including that income (D278).

### Split purchases and expense defaults

The [light split form](design/expense-split-light.png) places the shared account and date above editable rows and the calculated total beside “Добавить строку”. Both example envelopes count toward daily spending. For long receipts, scroll only the line items. Keep the total and footer actions visible.

Show each affected envelope once in “После покупки”, with its balance after all lines funded by that envelope. Keep individual purchase lines visible.

[Dark split form](design/expense-split-dark.png).

When the category changes, replace automatic suggestions with the new default if available. Preserve a manual funding choice and offer the new default as an option. On a future date, offer to create a scheduled payment.

“Разделить расход” opens two lines even when the amount is blank. Carry the original category and funding into the first line and preserve entered values. Allow more lines, including repeated categories with different envelopes. Use one shared comment. Warn before discarding filled lines when returning to simple entry. Keep the calculated total, account, date, comment and first line's category and funding. Follow the [expense rules](BUSINESS_LOGIC.md#expense-details-and-tags).

Show the calculated total for manual comparison with the receipt. Omit the separate receipt input, automatic receipt comparison and “Остаток” action in the MVP.

### Income entry

**Stage 4 implementation.** Open “Операции” → “Добавить доход”. The same dialog handles a missing receipt from an expense. Select a source again to clear it or choose “Без источника” in the picker. Edge screenshots with fictional data show the laptop in [light](design/income-020-light-1366.png) and [dark](design/income-020-dark-1366.png) themes and the phone in [light](design/income-020-light-390.png) and [dark](design/income-020-dark-390.png) themes. The preview in 0.2.0 covers the receiving account.

**Approved for 0.2.0 (D296).** Laptop [light](design/income-entry-020-laptop-light.png) and [dark](design/income-entry-020-laptop-dark.png). Phone [light](design/income-entry-020-mobile-light.png) and [dark](design/income-entry-020-mobile-dark.png). Show up to six optional source shortcuts in one row on laptops and two rows of three on phones. Highlight the amount in green. Show the current and projected account balance above “Отмена” and “Сохранить”. The examples use fictional user-created sources.

**Later MVP features.** Use the following references for payout matching and allocation as those features ship.

The [light income form](design/income-entry-light.png) uses named source tiles. Follow D344 for date and time entry. Place “Связать с выплатой” below the tiles. Hide the entire row when the selected source has no open payout or no source is selected.

[Dark income form](design/income-entry-dark.png) and [inline partial payment](design/income-partial-light.png). The partial example shows the state after choosing “Жду остаток”. Initially neither option is selected.

Place the focused amount and receiving account in two equal columns. Show up to three optional income source shortcuts and “Все” on the next row. Use the same search overlay as for expenses, including a “Без источника” action (D349). Keep the green income accent. Show the optional source and receiving account. Put the date, time and optional comment under “Доп. настройки” below the source shortcuts. Default to the primary account or the account that opened the form. Preview current and projected account and unallocated balances. Use the same preview for savings accounts (D399).

When opened via “Добавить доход” from an expense draft, prefill the paying account and expense date. Expand “Доп. настройки” automatically and show an empty, required time field. Keep the original expense timestamp when returning to the draft (D280).

Use the same shortcut and search layout as expenses. Tap a selected source again or choose “Без источника” to clear it. Show up to three sources ranked by receipt count over the last 90 days, breaking ties by latest use. Fill remaining slots with the newest sources without duplicates. Use the same manual icon and color selection as in Settings (D273). Start with a blank name unless creating from an unsuccessful search (D290). For duplicate names, offer the existing active source. Explain that “Без источника” is reserved. Request a new name when restoring a source whose name is taken. Users may set frequency and estimates later or record income without a source.

**Inline income source creation (D287).** Offer “Создать источник” in the income form even when the list is empty. After saving the source, return to the income draft with the new source selected and every other field intact. Allow saving income with no source selected.

For a future date offer an expected payout in the plan. Show only the nearest open payout for the selected source with its date and expected amount if known. Preselect an exact date and amount match and allow removal. “Получено” in the plan opens the linked form with the source, expected amount if known and today's date. Allow matching and unlinking during edits. Follow the [receipt rules](BUSINESS_LOGIC.md#pay-schedules-and-receipts).

For a partial payment show the outstanding amount inline. Require a choice between “Жду остаток” and “Закрыть выплату”. Show the required date only for “Жду остаток”. For an excess show a single inline message such as “На 2 000 ₽ больше запланированного” without confirmation. Unchecking the link immediately hides the difference and remainder controls. Saving a new unlinked receipt leaves the payout open. After an early payment that changes the allowance horizon, show the revised period and today's updated allowance. For an overdue payout, Baksik offers “Получено”, “Перенести” and “Не поступит” on Home. Show the original and revised dates for a rescheduled occurrence.

Use one “Сохранить” action for income in the MVP. After a successful qualifying receipt show the [allocation prompt](#funding-suggestions). Keep “Сохранить и добавить ещё” for expense entry only.

### Transfer entry (Q483–Q491)

**Disclosure motion.** Use the same 280 ms vertical reveal for “Доп. настройки” in movement forms, including transfers and the operation editor, and for “Фильтры” in Operations. Grow the settings row from zero height. Keep the title and existing fields in place when there is enough space below the dialog. Otherwise use the free space above it too. Preserve field widths. Allow internal scrolling only when the visible content needs it on short screens. Reverse smoothly on repeated clicks. Open immediately for saved comments, field errors and reduced motion.

In 0.2.0, place “Перевод” beside “Расход” and “Доход” on Home and Transactions and in the top action bar on Accounts. All three actions open the same dialog (D307). Keep “Перевод” visible but disabled in all three sections until there are at least two active accounts. Archived accounts do not count (D308).

Use a centered modal with account selectors for sender and recipient, current account balances, and editable amount. Keep the two accounts side by side with the swap action between them. Place the amount and fee in equal columns underneath. Show a disabled zero until the fee switch is enabled. Show the total debit below the balance preview (D349). Open “Доп. настройки” to edit the date, time and optional comment (D344). For “Откуда”, use the originating account for account-specific actions, even if another account is the default. For general actions, use the default account. With exactly two active accounts, set “Куда” to the other account. With more than two, leave “Куда” empty for manual selection (D309). Offer an icon button to swap the two account selections. Select distinct active accounts. Default to the current date and time in the budget time zone. Allow today or an earlier date. Keep the time editable and preserve it when changing dates. Accept later times today and apply the transfer immediately on save (D314).

Start each new transfer with “Комиссия” off. Turning it on enables the fee amount (D348). With the switch off, exclude the fee from the preview and the saved transfer. In 0.3.0, add the funding source selector independently of categories. Show current and projected balances for both accounts, including the fee. A plain transfer requires no purpose choice, including when a savings account is involved. Keep any explicit envelope action separate from the principal. When the account balance would become negative, warn the user and require explicit confirmation that the transfer already occurred. Follow the [transfer rules](BUSINESS_LOGIC.md#transfers-between-owned-accounts).

**Approved transfer dialogs for 0.2.0 (D315)**

| Transfer | Laptop light | Laptop dark | Phone light | Phone dark |
|---|---|---|---|---|
| No fee | [light](design/transfer-020-normal-laptop-light.png) | [dark](design/transfer-020-normal-laptop-dark.png) | [light](design/transfer-020-normal-mobile-light.png) | [dark](design/transfer-020-normal-mobile-dark.png) |
| With fee | [light](design/transfer-020-fee-laptop-light.png) | [dark](design/transfer-020-fee-laptop-dark.png) | [light](design/transfer-020-fee-mobile-light.png) | [dark](design/transfer-020-fee-mobile-dark.png) |

**0.3.0 block 3.** See the [stage 3.4 preview review](#stage-34-preview-review). Preserve the fee preview. D399 retires the boundary transfer warning in D387. In [transfer entry](../templates/transactions/transfer.html), compare the budget and free funds alongside the two account balances. Show a shortfall when relevant. Reuse the correction dialog for both edits and deletion. Keep the existing fee amount control.

**0.3.0 stage 4.4.** Show the fee source only with an enabled fee. Offer free funds by default and one active envelope as an alternative. Preserve the saved choice on edit. Include affected envelope balances in the preview and keep the fee separate from the principal (D311, D385, D399).

**Earlier Q493–Q498 previews and refinements.** Ordinary transfer in [light](design/transfer-normal-light.png) and [dark](design/transfer-normal-dark.png), transfer with a fee in [light](design/transfer-fee-light.png) and [dark](design/transfer-fee-dark.png), and transfer of existing savings in [light](design/transfer-savings-light.png) and [dark](design/transfer-savings-dark.png). All variants share the same selectors, amount and time fields, balance preview and footer. The category and envelope controls in the older fee previews do not apply to 0.2.0 (D311). The savings example shows a selected purpose after user interaction, lower budget-eligible account funds and unchanged savings envelope balances. D399 supersedes the purpose split and lower budget amount in that example.

## Stage 3.4 preview review

**Approved (D415).** The owner accepted both revisions to the [stage 3.4 previews](design/envelopes-030/review-34.html) in light and dark themes on desktop and phone. The gallery opens with two Baksik warning states (D413) and five purchase summaries (D414). “Показать все 26 сценариев” includes the other agreed scenarios from [3.2](design/envelopes-030/funding.html), [3.3](design/envelopes-030/cash.html) and [R.3](design/envelopes-030/spending.html). Stage 3.5 implements the two revised states in the [Envelopes summary](../templates/envelopes/overview.html) and the [expense form](../templates/transactions/expense.html). The other scenarios retain their [planned integration stages](DEVELOPMENT_PLAN.md).

| Updated preview | What to verify |
| --- | --- |
| [Overdrawn account](design/envelopes-030/review-34.html#lock/light) and [budget gap](design/envelopes-030/review-34.html#env/light) | One explanation next to Baksik. The overdrawn account can coexist with 5,000 RUB free. The budget gap leaves zero free. |
| [Deferred](design/envelopes-030/review-34.html#offer/light), [partial](design/envelopes-030/review-34.html#short/light) and [full](design/envelopes-030/review-34.html#confirm/light) | With 500 RUB in Groceries and a 1,500 purchase the final envelope balance is −1,000, −800 or zero respectively. |
| [Sufficient balance](design/envelopes-030/review-34.html#root/light) and [new envelope](design/envelopes-030/review-34.html#first/light) | Show 3,500 → 2,000 or zero → zero after the first 1,500 top-up and purchase. |

| Area | Agreed scope | Keep as reference |
| --- | --- | --- |
| [Accounts](design/envelopes-030/review-34.html#create) · D399 | Compare create and edit side by side. Drop the budget switch and badge from the preview and [account cards](../templates/accounts/overview.html). Keep “Учитывать в общей сумме на счетах”. Show a hidden balance contributing to the budget. A savings account creates no automatic assignment. | [Account editor](../templates/accounts/create.html), appearance controls and headline preference. Keep headline visibility distinct from budget participation. |
| [Balance warnings](design/envelopes-030/review-34.html#open) · D404, D406, D410 | Add the [opening reduction](BUSINESS_LOGIC.md#opening-balance-corrections) and eligible deletion with a gap. Show unchanged assignments, zero free, the remaining gap and paused allocations on Envelopes. Include the [negative total before any assignment](BUSINESS_LOGIC.md#block-3-funding-calculation-proposal). Separately preview an ordinary overdraft, missing income and optional reconciliation after saving. | Sufficient funds and ordinary overdraft with positive free funds. Keep purchases available. |
| [Transfers](design/envelopes-030/review-34.html#inside) · D399 | Use a savings account in the ordinary transfer example. Correct the edit and deletion previews. Principal moves between accounts without changing free funds or envelopes. | Existing fee preview. Only the fee counts as spending. |
| [Income](design/envelopes-030/review-34.html#move) · D399, D405 | Correct the receiving-account change. On increasing a previously reduced receipt, offer to [restore eligible amounts](BUSINESS_LOGIC.md#increasing-a-corrected-receipt) in part or in full, or leave them free. | Ordinary receipt, decrease, deletion checks and reconciliation. |
| [Purchases](design/envelopes-030/review-34.html#offer) · D402, D407–D409 | Show immediate, [partial](design/deficit-partial-light.png) and deferred coverage, including a new empty envelope. Show the negative envelope and any budget gap separately. Compare [correction after separate coverage](BUSINESS_LOGIC.md#reducing-a-purchase-after-separate-coverage) with a [historical classification-only edit](BUSINESS_LOGIC.md#historical-purchases-after-the-transition). | Search, immediate top-up and its linked correction or deletion. Use the current type for new backdated entries without a type picker. |

**Historical only (D399).** Eight of the original 34 scenarios are absent from all three review lists. Old links for `include`, `edit`, `exclude` and `covered` open the current account example. Links for `warn`, `outside` and `back` open an ordinary transfer. The `excluded` receipt opens ordinary income. Preserve the source images as historical files. Where captures still contain the obsolete switch, badge or totals, display [worked examples](design/envelopes-030/account-examples.js) until revised screenshots are ready. These include the account forms, transfer corrections, receipt moves and the account overview behind reconciliation.

**Later work.** Show [existing savings](BUSINESS_LOGIC.md#existing-savings-at-setup-or-upgrade) before and after a voluntary assignment. Full distribution and reallocation screens belong to blocks 5 and 6. Viewing revisions belongs to 1.0. No new sign-in screen is required.

## Sign-in and first use

**0.3.0 upgrade (D412).** Open the usual destination without an upgrade announcement or acknowledgement. Preserve active balance warnings. The optional setup planned for 0.8.0 is a separate flow.

**Q990–Q991 provisional layout.** Use this preview as the starting point for block 2. Refine the layout with the owner before final approval (D230). The [desktop sign-in preview](design/sign-in-baksik-v1.png) pairs a waving Baksik on the left with the sign-in form on the right.

Show the Nvelope logo, Baksik, username, password with a visibility toggle, “Запомнить меня” and “Войти”. Apply the [session rules](SECURITY.md). Explain the 30-day session and explicit sign-out beside the checkbox. Browser autofill is independent of this setting.

In 0.8.0 ([D275](DECISIONS.md)), offer an optional four-step setup on a dedicated page at first sign-in. Show progress as “Шаг 1 из 4”. Preserve entries when users go back. Allow skipping individual steps and finishing at any step with completed data saved. After skipping setup, leave further changes to the corresponding sections without automatically restarting setup.

1. Welcome the user and offer an optional display name.
2. Create the first account with its opening balance using the existing account form.
3. Create expense categories manually using the category forms or skip this step and leave the list empty (D272).
4. Configure optional income sources and choose the daily allowance mode.

Skipping the entire setup opens Home with an empty budget in calendar mode. Keep the usual Home layout with short prompts and relevant actions in empty sections. Hide the allowance amount and spending progress until an account exists. Users create their own envelopes. Show contextual empty states with “Создать первый счёт”, “Создать конверт”, “Добавить доход” and “Составить план месяца”. Baksik greets the user in the banner and suggests creating the first account.

**Approved layouts (Q1003, Q1006–Q1010).** Use the [welcome step](design/setup-welcome-v1.png) and [empty Home](design/home-empty-v1.png). Reuse existing forms for steps 2–4. If the user selects “Добавить доход” without an account, offer account creation and automatically return to income entry after saving the account. For “Добавить расход”, follow the [first-account flow](#quick-expense-entry) (D292). Restore the regular Home banner as soon as the first account exists. Populate other sections independently as data becomes available.

## Settings

**Profile and Budget.** Place Budget on the left and Profile on the right, with Profile first at 860 px and below (D357). Use the shared banner gradient behind profile details and the [eraser illustration](../static/categories/14-correction.png). Set the login and greeting name directly on the gradient in larger type, with a single thin separator. Place the values beside the labels on wide cards and below them on narrow cards. Show “Не задано” for an empty greeting name. Match the visible height of the Home mascot on wide screens. Give Change password and Sign out equal widths in the action strip below the gradient.

The earlier [light desktop reference](design/settings-light.png), superseded by stage 4.10.1, places Profile and Budget above expense categories and income sources in two columns. Both top cards scroll with the page. Show the allowance mode and today’s available amount in Budget. Show payout dates only in payday mode. Expand subcategories inline with an indent. Place a pencil at the right of each category and source row. Show each archive count in parentheses and expand the archive below its own list.

[Earlier dark Settings reference](design/settings-dark.png).

**Stage 4.10.1 accepted.** Updated desktop mockups reuse the current Nvelope shell and preserve the four-group layout. The filled examples use fictional, manually created data. Both catalogues start empty, with independent creation actions and archives. The current user’s active categories expand independently to show their children, and each archive count includes all archived rows. Profile password change, sign-out and theme controls remain available. The greeting-name and budget edit controls are disabled at this release boundary. Default envelope, payout schedule and calculated allowance values use placeholders until their respective features are available.

- Filled Settings: [light](design/settings-filled-light-v1.png), [dark](design/settings-filled-dark-v1.png).
- Empty Settings: [light](design/settings-empty-light-v1.png), [dark](design/settings-empty-dark-v1.png).

Use four groups on one page. Apply simple preferences immediately. Preview the impact of financial changes and require explicit confirmation before saving. Keep Russian and RUB fixed in the MVP.

- “Профиль” shows the username, optional display name for the Home greeting, password change and sign-out.
- “Бюджет” covers the allowance mode and payout dates. Show the projected allowance and effective date before confirmation.
- “Категории расходов” uses an expandable category and subcategory list with icons, names and default envelopes. Offer creation, editing and archiving. Place the archive below the list.
- “Источники доходов” supports creation, editing, schedules and archiving. Offer cancellation or reassignment of future payouts before archiving. The creation form starts with a blank name and no selected icon or color. Display the neutral question-mark preview while styling is incomplete. Require all three fields before saving. Allow editing the icon and color, and preserve the saved style when renaming a source (D273).

Keep the sun and moon switch beside the bell in all eight sections (D235). On desktop, align both controls to the right of the page title row. On mobile, keep both beside the logo. Show the month selector on [Home](design/home-five-favorites.png) and [Envelopes](#envelope-overview-review-030-stage-11). Default to light, apply changes immediately and store the preference in the user profile across devices. Omit a separate appearance group in Settings.

## Categories

Require distinct names across all active expense categories and subcategories in the same budget, including different branches (D247). Apply the account name rules (D243, D270) on creation, rename and restoration.

Show the parent color on every subcategory without a separate color picker. Allow individual icon changes. Offer spending type selection only on top-level categories (D249). Future charts use the parent color for the entire branch. Chart layout and access to detailed breakdowns remain open (D248).

Before confirming a category archive, show the names and count of affected subcategories. For a child under an archived parent, explain that the parent must be restored first. Prompt for replacement names on restoration conflicts. Offer direct deletion of unused categories and subcategories in both active and archived lists. Require explicit confirmation naming the entry and warning that deletion is permanent (D251). Allow cancellation throughout. Follow the [archive rules](BUSINESS_LOGIC.md#archiving).

Start with an empty expense category list. Users create the categories and subcategories that fit their budget (D272). Expense presets are deferred beyond the personal MVP. Start with an empty income source list and let users define their own names and styles (D273).

Allow two levels. In block 4, support editing names and icons, archiving and restoration. Only top-level categories control branch color and spending type. Allow inline category creation during expense entry in 0.2.0 and default envelope selection in 0.3.0. Version 1.0 adds manual ordering, merging and moving transactions in bulk.

**Category and subcategory forms (4.10.2, 4.11.2).** Use the shared modal, icon picker and full palette in both themes. The Add action opens category creation with a switch to subcategory creation. Row pencils open editing with saved selections. Start with an empty name and no selected icon, color or spending type. Subcategory creation requires an active top-level parent, and the mockup shows the state after the user selects one. Display inherited color and spending type without editable controls. Keep the parent read-only during editing. Retain the disabled default envelope field. Show a neutral live preview until styling is complete. Category and subcategory editing expose archive and eligible delete actions, subject to confirmation. Both forms provide inline errors and discard confirmation.

**Footer update (D355).** The following previews predate the footer change. During category and subcategory edits, group “В архив” and “Удалить” on the left and “Отмена” and “Сохранить” on the right. Show the deletion restriction below the first group when applicable. On narrow screens stack the two groups with the explanation between them. Source edits offer only “В архив” in the first group. Hide these actions during creation.

- Create category: [light](design/category-create-light-v1.png), [dark](design/category-create-dark-v1.png).
- Edit category: [light](design/category-edit-light-v1.png), [dark](design/category-edit-dark-v1.png).
- Create subcategory: [light](design/subcategory-create-light-v1.png), [dark](design/subcategory-create-dark-v1.png).
- Edit subcategory: [light](design/subcategory-edit-light-v1.png), [dark](design/subcategory-edit-dark-v1.png).

**Income source forms (4.10.3, 4.11.3).** Source Add actions and row pencils use the [same fields template](../templates/categories/catalogue_fields.html) as expense categories. Use the same 930 px maximum width for creation and editing. Put the name, payout schedule and preview on the left and the icon picker and 80-color palette on the right. Follow this layout when creating a source during income entry. On phones, pin the preview above the stacked fields. This supersedes the older source layout pictured below. Both themes support live previews, inline validation and discard confirmation. Create with an empty name, icon and color, a neutral preview and a disabled submit action until required fields are complete (D273). Editing opens with the saved name and style and offers an archive action. Preserve the style on rename. Keep the payout schedule field visible and disabled in block 4. Apply source name normalization and the reserved-name rule (D254).

- Create income source: [light](design/income-source-create-light-v1.png), [dark](design/income-source-create-dark-v1.png).
- Edit income source: [light](design/income-source-edit-light-v1.png), [dark](design/income-source-edit-dark-v1.png).

**Archives and confirmations (4.10.4, 4.11.4).** Expand each archive independently beneath its own active catalogue. Count all archived rows, including subcategories. Group archived children under an archived parent and distinguish children archived with the parent from those archived separately. Keep individual restoration disabled while the parent is archived. Display independently archived children of active parents with their parent names and available restoration actions. Allow confirmed deletion of one unused category or child, with the parent deletion action disabled while any child remains. Sources offer restoration. Show a short text-only empty archive.

Each confirmation or error panel is an independent example. Confirm the affected child names and count for parent archive or restoration. Keep previously archived children in the archive. For restoration name conflicts, show the affected entries and editable fields for conflicting names, validate all replacements together and present a fresh confirmation before writing. Confirm permanent deletion and discarding unsaved changes. Show inline duplicate, reserved-name and length errors. Preserve drafts on stale revisions and unsuccessful responses, warn before an explicit refresh and check current data before retrying an uncertain request. Cancelling returns focus to the initiating control. Follow the [archive rules](BUSINESS_LOGIC.md#archiving), D269 and D271.

- Expanded archives: [light](design/settings-archive-filled-light-v1.png), [dark](design/settings-archive-filled-dark-v1.png).
- Empty archives: [light](design/settings-archive-empty-light-v1.png), [dark](design/settings-archive-empty-dark-v1.png).
- Confirmations: [light](design/settings-confirmations-light-v1.png), [dark](design/settings-confirmations-dark-v1.png).
- Validation, conflicts and recovery: [light](design/settings-errors-light-v1.png), [dark](design/settings-errors-dark-v1.png).

**Mobile Settings (4.10.5, 4.11.5).** At phone widths, stack Profile, Budget, expense categories and income sources in a single column. Keep the eraser illustration beside the stacked profile details and place the profile actions below. Use the fixed bottom navigation with More highlighted. Preserve the catalogue rows, inline child indentation and independently expandable archives with compact readable controls. Abbreviate the default envelope column heading to “Конверт” while preserving its full accessible name. Use 44 px action heights and allow narrower archive rows to wrap actions below the identity. Stack the form fields, keep the modal title and action bar visible, and scroll the body independently. Use the existing six-column palette with four visible rows, a scroll hint and the selected color in view on edit. Reuse the approved mobile icon picker and adapt confirmations and error panels to the same modal width. The reference boards show 390 × 844 phone views, including scroll positions and representative field error fragments.

| Screen | Light | Dark |
| --- | --- | --- |
| Overview and empty lists | [Light](design/settings-mobile-overview-light-v1.png) | [Dark](design/settings-mobile-overview-dark-v1.png) |
| Category forms and style | [Light](design/settings-mobile-categories-light-v1.png) | [Dark](design/settings-mobile-categories-dark-v1.png) |
| Subcategory and income source forms | [Light](design/settings-mobile-forms-light-v1.png) | [Dark](design/settings-mobile-forms-dark-v1.png) |
| Archives | [Light](design/settings-mobile-archives-light-v1.png) | [Dark](design/settings-mobile-archives-dark-v1.png) |
| Confirmations | [Light](design/settings-mobile-confirmations-light-v1.png) | [Dark](design/settings-mobile-confirmations-dark-v1.png) |
| Errors and recovery | [Light](design/settings-mobile-errors-light-v1.png) | [Dark](design/settings-mobile-errors-dark-v1.png) |

See [Settings verification](TESTING.md#settings) for integrated desktop and mobile checks.

## History

Use the [shared summary cards](#accounts-overview) (D353). Put the period totals with income and spending in the left card. In the right card, place the receipt mascot to the left of the filtered difference, above Expense, Income and Transfer. At 860 px and below put the mascot and entry actions above the totals (D357). Refresh both amounts and the difference when the period or filters change. On refresh failure, hide stale figures and keep entry actions available.

Use the corrected [receipt illustration](../static/transactions/21-receipt.png). Keep the ears slightly above the gradient without covering controls.

| Screen | Light | Dark |
| --- | --- | --- |
| Laptop | [Light](design/history-020-desktop-light-v2.png) | [Dark](design/history-020-desktop-dark-v2.png) |
| Phone | [Light](design/history-020-mobile-light-v2.png) | [Dark](design/history-020-mobile-dark-v2.png) |

On laptops, place transaction amounts in separate “Расходы” and “Доходы” columns in that order. Center transfers and reconciliation adjustments across both columns in general history. For a selected account, use “Списания” and “Поступления” and place signed movements on the corresponding side. Phones retain one amount column.

The earlier references below still apply to collapsed and expanded filters. Split purchases and envelopes follow in 0.3.0.

| Screen | Light | Dark |
| --- | --- | --- |
| Laptop | [Light](design/history-020-desktop-light.png) | [Dark](design/history-020-desktop-dark.png) |
| Phone | [Light](design/history-020-mobile-light.png) | [Dark](design/history-020-mobile-dark.png) |

The [light Transactions layout](design/transactions-light.png) shows a monthly summary above search and filters. A bracket and link icon connect lines of one purchase. General history shows one row per transfer with the direction between account names and a blue unsigned transfer amount. If a fee applies, show it directly below the amount in the same row. Omit the fee line otherwise (D312). Transfers show signs when filtered to one account. “Фильтры” expands a panel between search and the table with type, account, a shared category or source selector, minimum and maximum amounts and “Сбросить”. The envelope filter in the previews follows in 0.3.0.

**Daily totals.** Extend each day strip to both inner edges of the list card. Keep its amounts aligned with the corresponding transaction columns on desktop and with the amount column on phones.

**Filter controls.** Center each selected value vertically with the arrow on its right. Show “Все” as the empty value in the closed field only. Provide a clear button for each selected choice and retain the other compatible filters. Use a subtle tinted hover on the period buttons and a visible keyboard focus ring.

**Phone filters (proposed layout for review).** At 560 px and below pair type and account, then give category or source a full row. Align the two amount limits in equal columns. Put Reset across the last row. Collapse the category row for transfers and balance adjustments.

**Shared filter (D326).** For “Расход” show expense categories only. For “Доход” show income sources only. With all types selected, group expense categories and income sources separately in one selector. Hide the selector for transfers and balance adjustments. An incompatible selection must not restrict results or count as an active filter.

**Category hierarchy (D327).** Indent subcategories under their parent. Selecting a parent includes expenses assigned directly to it and to any of its subcategories. Selecting a subcategory includes only its own expenses. Use the same selection for rows, daily totals and period totals.

The [revised dark layout](design/transactions-dark-v2.png) uses a solid mint “Расход” button. The [expanded panel](design/transactions-filters-light.png) highlights active controls and shows their count on the toggle.

Refresh rows, daily totals and the period summary automatically when filters change. Preserve filters and scroll position while editing and on return from the editor. After leaving the section, ordinary navigation back to Transactions opens the current month with filters cleared. Links from Analytics open their specified period and filters.

**Transactions list (Q531–Q537, Q539–Q540).** Start on the current calendar month with previous and next month arrows and a custom date range. Place “Расход” as the primary action beside “Доход” and “Перевод”. Show period income, spending and their difference using the [history rules](BUSINESS_LOGIC.md#history-and-corrections).

Group entries newest first by day. D331 supersedes the day headers in the previews. Show the date on the left and only the [daily net](BUSINESS_LOGIC.md#history-and-corrections) on the right. On laptops, align a negative net with spending or debits and a positive net with income or credits. Center zero between the two amounts. Keep the single amount column on phones. Use green with a plus for gains, red with a minus for losses and neutral “0 ₽” for no change. Show the category icon, category or income source, optional comment, account, envelope where applicable, time and amount. Show both accounts for transfers. Use green with a plus for income, primary text with a minus for expenses, blue for transfers and signed neutral gray for adjustments.

Combine period, type, account, category or income source, amount range and text search. Keep allocation and reallocation history in Envelopes without a toggle in Transactions. Load 50 entries initially and another 50 with “Показать ещё”. Preserve scroll position and continue the same date group across batches.

In the [light expense editor](design/expense-line-edit-light.png), replace the category tiles with a dropdown. For a split, show a link icon and the line count below the title. Use one “После изменения” table for the selected expense, purchase total and affected balances. Omit “Вся покупка” and the split subtitle for an ordinary expense.

[Dark editor](design/expense-line-edit-dark.png) and [initial deletion choice](design/expense-delete-light.png). Use saved amounts for deletion even when the editor has unsaved changes. Canceling returns to the editor with all draft changes intact.

Show one row per expense line, even when categories repeat. Use a small link icon and a shared vertical line on the left. In the MVP, selecting a row opens only that line for editing. Show “Счёт изменится для всей покупки” only while the selected account differs from the saved one. Explain below the date that date and time apply to every line. Label the shared comment “Комментарий к покупке”. Alongside projected balances, show old and new amounts for the line and the entire purchase.

Open a single dialog with no option selected. Offer “Удалить только этот расход” and “Удалить всю покупку” with their respective amounts. Preview the effect and require explicit confirmation in that same dialog. Remove the link icon and connecting line when one expense remains. After a successful edit or deletion show a brief notification without an undo action.

Keep “Удалить” disabled until a choice is made. Then turn it red and show “Сейчас / Будет” for the affected account, envelopes and today’s available amount in the same dialog. For ordinary expenses, show the amount and preview immediately with a single confirmation action.

In the MVP, record a missed item as a separate expense. Version 1.0 opens the full purchase, highlights the selected line and allows adding missing lines.

**0.2.0 corrections (D336–D339).** Keep the type fixed. For adjustments show the signed amount and comment with the original account and date fixed. Before confirmation, show affected balances, any overdraft and the impact on reconciled accounts. Offer a fresh check after a relevant change. From Home provide the same actions in the recent transaction dialog. Archived accounts remain readable.

**Q538.1.** In Operations, selecting an editable transaction opens the editor populated with saved values. Pair the amount with the category for expenses, source for income or fee for transfers when space allows. Group date, time and comment under “Доп. настройки” as in new entries. On Home and in Operations, open the panel when a saved comment contains text and collapse it otherwise (D346). Expand it on validation errors inside the panel. Keep the comment editable for adjustments and show their fixed timestamp beside the account (D345). Show “Удалить”, “Отмена” and “Сохранить” in the footer. Confirm deletion and enforce the applicable [correction rules](BUSINESS_LOGIC.md#history-and-corrections). Version 1.0 adds a separate details dialog.

**Purchase correction (D407, D409).** If increasing an expense or moving it to another envelope creates a shortage, the [review](../templates/transactions/detail.html) shows the required and available amounts. Selecting immediate or deferred coverage refreshes the projection and confirmation. A failed refresh disables confirmation. A reduction keeps independent funding intact. Show account overdraft confirmation separately. For D418, show editable returns to the original sources, the remaining amount to assign and the projected balances. Require a valid split before confirmation.

For an archived funding envelope, require restoration before an amount change or deletion. Allow a comment-only change without restoring the envelope. Display the saved archived category and list only active alternatives. Before a financial correction, identify the affected completed months and preview the impact. For a date move across months, name both months. After saving, offer to review changed results again and show any deficit blocking confirmation. Follow the [correction rules](BUSINESS_LOGIC.md#history-and-corrections).

Require restoration before editing or deleting an archived account's transactions. In income edits allow a different receiving account and preview budget effects. For a reduction beyond free funds, request explicit coverage on any account. Reuse the transfer form to edit both accounts, amount, fee, date, time and comment. Preview affected balances before saving and include any linked fee in deletion confirmation.

**Income previews (stage 3.6b).** The [income form](../templates/transactions/income.html) shows the receiving account, free funds and any budget shortfall before and after the receipt. For a reduction that exceeds free money, the [review](../templates/transactions/detail.html) asks which envelopes should supply the difference. Group reserve and required sources under additional options. Show a warning with the projected balance when either is selected. Editing a choice invalidates the displayed projection. Recalculate before confirming.

**Income correction (D405, stage 3.6b).** On an increase of the same receipt, show each eligible envelope and the amount that can be [restored](BUSINESS_LOGIC.md#increasing-a-corrected-receipt). Preview free funds after either choice. Offer “Вернуть в конверт” and “Оставить свободными” for a single envelope. Require explicit selection before restoring any amount. Recheck on confirmation. Canceling the edit leaves the receipt and assignments unchanged.

### History controls across releases

Match any part of a comment, expense category name, subcategory name or income source name regardless of case. Exclude account names from text matching. Keep the separate account filter (D328). Filter by period, amount, account, category or income source, envelope, transaction type and tags. Sort by date or amount, group by day, week or month and show filtered totals. Version 1.0 adds bulk recategorization and export of selected records to Excel or CSV.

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

Check [responsive layouts](DEVELOPMENT_PLAN.md#how-to-deliver-a-block) during development.

## Icon review history

The [interactive review](design/icon-picker-review.html) preserves all 482 approved names, paths and IDs. The [catalogue test](../tests/test_icon_picker.py) compares them with the [runtime catalogue](../shared/icons.json). See [D192 to D210](DECISIONS.md#palette-icons-and-illustrations) for artwork revisions.

| Group | Icons | SVG source |
| --- | ---: | --- |
| Home and housing | 24 | [Symbols](design/icons-home.svg) |
| Food and drink | 40 | [Symbols](design/icons-food.svg) |
| Transport | 29 | [Symbols](design/icons-transport.svg) |
| Health and medicine | 32 | [Symbols](design/icons-health.svg) |
| Beauty and personal care | 29 | [Symbols](design/icons-beauty.svg) |
| Clothing and accessories | 36 | [Symbols](design/icons-clothing.svg) |
| Family and children | 32 | [Symbols](design/icons-family.svg) |
| Pets | 32 | [Symbols](design/icons-pets.svg) |
| Entertainment and hobbies | 33 | [Symbols](design/icons-hobbies.svg) |
| Travel | 32 | [Symbols](design/icons-travel.svg) |
| Education and work | 31 | [Symbols](design/icons-education.svg) |
| Technology and communications | 32 | [Symbols](design/icons-tech.svg) |
| Finance and banking | 32 | [Symbols](design/icons-finance.svg) |
| Gifts and celebrations | 32 | [Symbols](design/icons-gifts.svg) |
| Nature and sports | 36 | [Symbols](design/icons-nature.svg) |

### Proposed unified envelope navigation

Under review. Manage optional subcategories in the existing envelope editor. Offer inline envelope creation during expense entry (D390). Consider moving the Savings overview into Envelopes as a combined view of savings and reserve groups, preserving goal progress, deadlines, monthly performance, recommendations and emergency reserve visibility. Retain the same envelope details and history. No navigation change has shipped.

## Approved expense transition

See [R.2](design/envelopes-030/refactor.html) and [R.3](design/envelopes-030/spending.html) for both themes and widths. Use the existing editor and detail dialog. Separate child spending cells on desktop and stack them on phones. Show active counts on cards. Offer a single purpose search in expense entry. After selecting the envelope, offer an inline child draft with a name and icon. Show the selected child on the purchase and discard the draft on cancellation. Keep income sources in Settings.

For an existing envelope, place Add beside the Subcategories heading in the details dialog even when empty. Reuse the compact inline fields. Refresh the count, monthly breakdown and filter choices in place. Keep rename, icon changes, archive, restore and deletion in the envelope editor. Archived envelopes remain read-only.

Use “Конверт” for the parent and “Категория” for its optional child throughout expense entry, edits, filters, cards and archive prompts (D397).
