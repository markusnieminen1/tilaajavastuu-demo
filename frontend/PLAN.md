# Frontend plan

This covers the landing page. The check view is described under [Check view](#check-view).

## Rules

- Less is more. If the page works without an element, leave it out.
- Use premade components where possible. Write a custom one only when nothing fits.
- Avoid AI clichés: no gradients, glow, sparkle icons, emoji, chat bubbles, decorative cards or marketing copy.
- UI text is in Finnish, short and plain.

## Look

The page reads like a filled-in inspection record.

- Headings are in Zilla Slab, a slab serif that recalls typewritten forms. Everything else is in Source Sans 3. Both are open fonts (OFL) served with the page.
- The title is large on the landing page and no larger than the verdict in the check view.
- Thin rules separate things. No boxes, cards or badges, and every corner is square.
- One way to draw attention: a bar in the left margin.
- A status is a mark and a word, so it can be read without colour: check for passed, red cross for failed, question mark for unclear, dash for not checked.
- Red means failed or a bad file and nothing else. Unclear is black. Green is for actions and progress.
- Focus is a solid black outline.

## Landing page

One page with the upload field.

```text
 Tilaajavastuu
 Demo tarkistaa alihankkijan asiakirjoista ...
 ───────────────────────────────────────────
 Lisää nämä asiakirjat, ...
 ───────────────────────────────────────────
 four document names, one per ruled row
 ═══════════════════════════════════════════
 [ Valitse tiedostot ] tai pudota ne tähän
 Enintään 4 PDF-tiedostoa, ...
 ───────────────────────────────────────────
 Käytä vain keksittyjä asiakirjoja. ...
   vero.pdf                           Poista
 [ Tarkista asiakirjat ]
```

- Uploaded documents are assumed to be for a contract the act covers, so the page asks nothing about the contract.
- A short description under the title says what the demo checks and what it does not. It is hidden in the check view, which has its own note.
- The four wanted documents are listed by name in ruled rows, with the three-month age limit. All but the trade register extract have a small line saying that they are an alpha version, tested only with made-up documents.
- A small disclaimer directly under the upload field asks for made-up documents only.
- A PDF upload field between two rules, with a button. A rejected file shows a message with a bar under it.
- Each chosen file is a ruled row with a **Poista** link.
- **Tarkista asiakirjat** starts the check and stays disabled until a file is added.
- A file can be at most 5 MB, and there can be at most 4 files, one per wanted document. The backend allows 10.

### Tests

- Upload is enabled when the page opens and the check is not.
- Only PDF files are accepted.
- 4 files are accepted and a 5th is not.
- Files can be added in several drops, replaced and removed.

## Check view

The check button creates one run in the backend. The view follows its events and closes the connection when the run ends or the user leaves.

- A heading shows the current step, then the verdict: *Puutteita*, *Tarkista käsin*, *Kunnossa* or *Mitään ei tarkistettu*.
- A requirement without a document is greyed and reads *Ei tarkistettu*. The number of checked requirements is then shown under the verdict, and a pass reads *Tarkistetut kunnossa*.
- The requirements appear one by one, each with its status. Opening one shows every check with its own status, explanation and section. The reason comes first if the requirement has not passed and no check says the same.
- Rejected files are listed with their reason, then the extracted values. **Palaa alkuun** returns to the start.
- A note says that only four requirements are checked and that a file's authenticity is not verified.
- The progress view is shown while the files are sent, so they cannot be sent twice.
- A refusal that names files returns to the landing page with the files still chosen. Each bad file is marked and has its reason next to it. Removing or replacing a file clears its mark.
- Under the extracted values is the [chat](#chat).
- Below everything, small and grey: each model's calls, tokens and cost, said to be an estimate from list prices.
- Any other rejected upload, a failed run or a lost connection shows *Tarkistus epäonnistui* with the reason and no verdict.
- The statuses and the verdict come from the backend.

## Chat

A question field under a finished result, for questions about the result, the documents or the law.

- The answers stay on the page above the field, oldest first, each under its question. They are gone when the user leaves the view.
- The text appears as the model writes it. The whole answer with its marks and sources then replaces it, and after an error the half answer is removed.
- An answer has numbered marks that lead to its source list: section, title, quoted text and a link. A source from a document has the page, the quoted text and the file name.
- An answer that cites nothing says so, with a bar.
- A line says that AI writes the answers and that they should be checked in the source.
- A question has at most 500 characters. A longer one is not cut: its length is shown and it cannot be sent.
- After an error the question stays in the field. The limit of 20 questions comes from the backend.
- All text is shown as text, and only `http` and `https` addresses become links.

## Open points

- [x] Component library. Suggestion: Mantine, which has the file drop area ready made. **Done:** Mantine.
- [ ] One-click sample documents: they make the demo easy to try, but add an element to the page.
- [ ] Results view. Ideas so far: a row per requirement (pass, fail or unclear) with its section and source PDF, live progress, human approve or reject, and a secondary chat about the rules. Rows, progress and the chat are built; approve or reject is not.
