# Frontend plan

This covers the landing page. The results view is not decided yet.

## Rules

- Less is more. If the page works without an element, leave it out.
- Use premade components where possible. Write a custom one only when nothing fits.
- Avoid AI clichés: no gradients, glow, sparkle icons, emoji, chat bubbles, decorative cards or marketing copy.
- UI text is in Finnish, short and plain.

## Landing page

One page, split into two halves by a line. On a narrow screen the halves stack.

```text
 Tilaajavastuu-demo
 ─────────────────────────────┬──────────────────────────────
  ( ) Alihankinta             │
  ( ) Vuokratyö               │   Pudota PDF-tiedostot tähän
                              │   tai valitse tiedostot
  [ ] checkbox for the        │
      selected type           │   (disabled at first)
```

**Left:** the user picks the contract type. Only the checkbox for that type then appears.

| Type | Checkbox |
|---|---|
| Alihankinta | Sopimuksen arvo on alle 9 000 € (alv 0 %) |
| Vuokratyö | Työ kestää enintään 10 työpäivää |

**Right:** a PDF upload field, with the note *Älä lataa tiedostoja, jotka sisältävät yksityistä tietoa.* under it.

### States

| Contract type | Checkbox | Message | Upload |
|---|---|---|---|
| Not chosen | Hidden | None | Disabled |
| Chosen | Not checked | None | Enabled |
| Chosen | Checked | Tilaajavastuulaki ei koske tätä sopimusta | Disabled |

- No contract type is preselected.
- Changing the type clears the checkbox.

The limits come from section 4 of the act. The check is one small function, and the backend repeats it.

### Tests

- Upload is disabled when the page opens.
- Each type shows only its own checkbox.
- Checking the box shows the message and disables upload. Unchecking reverses both.
- Changing the type clears the checkbox.
- Only PDF files are accepted.

## Open points

- [ ] Upload unlocks when a type is chosen and the box is unchecked. This is an assumption, so confirm it.
- [ ] Component library. Suggestion: Mantine, which has the radio, checkbox and file drop area ready made.
- [ ] One-click sample documents: they make the demo easy to try, but add an element to the page.
- [ ] Results view. Ideas so far: a row per requirement (pass, fail or unclear) with its section and source PDF, live progress, human approve or reject, and a secondary chat about the rules.
