# Frontend plan

This covers the landing page. The check view is described under [Check view](#check-view).

## Rules

- Less is more. If the page works without an element, leave it out.
- Use premade components where possible. Write a custom one only when nothing fits.
- Avoid AI clichés: no gradients, glow, sparkle icons, emoji, chat bubbles, decorative cards or marketing copy.
- UI text is in Finnish, short and plain.

## Landing page

One page with the upload field.

```text
 Tilaajavastuu-demo
 ───────────────────────────────────────────
   Pudota PDF-tiedostot tähän tai valitse ne
 Älä lataa Demoon tiedostoja, ...
 [ Tarkista asiakirjat ]
```

- Uploaded documents are assumed to be for a contract the act covers, so the page asks nothing about the contract.
- A PDF upload field, with the note *Älä lataa Demoon tiedostoja, jotka sisältävät yksityistä tietoa.* under it.
- **Tarkista asiakirjat** starts the check and stays disabled until a file is added.
- A file can be at most 5 MB, and there can be at most 10 files.

### Tests

- Upload is enabled when the page opens and the check is not.
- Only PDF files are accepted.
- 10 files are accepted and an 11th is not.
- Files can be added in several drops, replaced and removed.

## Check view

The check button creates one run in the backend. The view follows its events and closes the connection when the run ends or the user leaves.

- A heading shows the current step, then the verdict: *Puutteita*, *Tarkista käsin* or *Kunnossa*.
- The requirements appear one by one, each with its status, reason, section and source file.
- Rejected files are listed with their reason, then the extracted values. **Palaa alkuun** returns to the start.
- A note says that only four requirements are checked and that a file's authenticity is not verified.
- A rejected upload, a failed run or a lost connection shows *Tarkistus epäonnistui* with the reason and no verdict.
- The statuses and the verdict come from the backend.

## Open points

- [x] Component library. Suggestion: Mantine, which has the file drop area ready made. **Done:** Mantine.
- [ ] One-click sample documents: they make the demo easy to try, but add an element to the page.
- [ ] Results view. Ideas so far: a row per requirement (pass, fail or unclear) with its section and source PDF, live progress, human approve or reject, and a secondary chat about the rules. Rows and progress are built; approve or reject and the chat are not.
