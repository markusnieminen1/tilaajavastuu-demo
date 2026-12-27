# Frontend plan

This covers the landing page. The check view is described under [Check view](#check-view).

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
- Changing the type clears the checkbox. It also clears the chosen files.
- **Tarkista asiakirjat** starts the check and stays disabled until a file is added.
- A file can be at most 5 MB, and there can be at most 10 files.

The limits come from section 4 of the act. The check is one small function, and the backend repeats it.

### Tests

- Upload is disabled when the page opens.
- Each type shows only its own checkbox.
- Checking the box shows the message and disables upload. Unchecking reverses both.
- Changing the type clears the checkbox.
- Only PDF files are accepted.
- 10 files are accepted and an 11th is not.

## Check view

The check button creates one run in the backend. The view follows its events and closes the connection when the run ends or the user leaves.

- A heading shows the current step, then the verdict: *Puutteita*, *Tarkista käsin* or *Kunnossa*.
- The requirements appear one by one, each with its status, reason, section and source file.
- Rejected files are listed with their reason, then the extracted values. **Palaa alkuun** returns to the start.
- A note says that only four requirements are checked and that a file's authenticity is not verified.
- A rejected upload, a failed run or a lost connection shows *Tarkistus epäonnistui* with the reason and no verdict.
- The statuses and the verdict come from the backend.

## Open points

- [ ] Upload unlocks when a type is chosen and the box is unchecked. This is an assumption, so confirm it. It is built this way.
- [x] Component library. Suggestion: Mantine, which has the radio, checkbox and file drop area ready made. **Done:** Mantine.
- [ ] One-click sample documents: they make the demo easy to try, but add an element to the page.
- [ ] Results view. Ideas so far: a row per requirement (pass, fail or unclear) with its section and source PDF, live progress, human approve or reject, and a secondary chat about the rules. Rows and progress are built; approve or reject and the chat are not.
