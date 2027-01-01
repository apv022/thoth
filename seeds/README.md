# Public study seeds

These optional, versioned JSON graphs use Thoth's native Study format. They contain public research notes and bibliography only, not personal notebooks, reading history, private agent runs or canvas state.

| Seed | Contents |
| --- | --- |
| `core-study.json` | 15 comparative study questions, 30 source records, 56 anchored claims, 59 links |
| `psychology.json` | 43 questions, 62 source records, 141 anchored claims, 250 links |

[Read both drafts in Markdown](../studies/index.md#earlier-questions) without importing them. The [line concordance](../studies/concordance.md) records changes in the public texts.

## Optional import into Personal study

From an existing checkout:

```sh
git pull --ff-only && python3 thoth.py update --app-only --study seeds/core-study.json --study-drafts && python3 thoth.py study import seeds/psychology.json --drafts
```

These steps leave the books alone. For a specific title, use the [edition selection](../README.md#choose-a-study-or-one-book) on the host. The two graph imports are additive and idempotent; edited/reviewed records that conflict are retained, not overwritten. If a conflict is reported, inspect the existing record instead of deleting it. The graphs are separate so either can be imported on its own. A new host may use `install` in place of the initial `update` operation. The explicit `--study-drafts` / `--drafts` flags acknowledge that these are research drafts. Open Personal study from Thoth, then choose the psychology starting question **What makes a person act, feel and choose?**

## Psychology: recommended study route

- Shared fundamentals: motivation, status, personality, development, learning, emotion, social behaviour, communication, attachment and relationships.
- Historical/popular: Aristotle, Plato, Hume, James, Darwin, Freud, Jung, historical sexuality research, popular psychology and religious experience.
- Comparative evidence: evolutionary hypotheses, similarities/differences, neurobiology and hormones, sex drive, relationship conflict, group variation and uncertainty.
- Male and Female each have nine linked study questions, with pathways to shared evidence on status, security, agency, competition, mate preferences, libido, attachment, hormones and development.

Begin with the research-methods node. Follow each reading's edition URL and section or abstract anchor, compare source types and perform the study exercise. A confidence tag concerns the narrow paraphrased claim at the stated anchor; it is not blanket endorsement of the original source. Historical texts are records of ideas, not clinical instructions; philosophical propositions, observed correlations, experiments, meta-analyses and popular advice are not interchangeable. Many modern findings are based on openly accessible abstracts or official summaries; consult the complete methods and data for formal research. These notes do not claim that every newly catalogued book was read.

Group-level comparisons are hypotheses and empirical estimates, not rules for individuals. Typical differences can coexist with substantial within-group variation and overlap, developmental changes, biology and cultural conditions. The two branches ask related questions rather than presume exclusive motives. For personal conversations, check hypotheses by listening and asking rather than diagnosing strangers or substituting stereotypes for evidence.

Some sources are catalog-linked (existing EPUB editions); the newer studies, textbook sections and publisher pages are reference links, not bundled copyrighted books. Observe source rights in your jurisdiction. Original paraphrases and short locator anchors are provided; no commercial books or articles are reproduced. Thoth retains human review and private local storage for further study.

## Extending the graphs

Use unique IDs, cite actual source passages, document contradictory observations and distinguish interpretation from evidence. Use the `study import` command with `--drafts` first and review entries locally. Add new draft nodes without overwriting personal notes, reviewed topics or unrelated imports. See `STUDY.md` for the native Study workflow and `PSYCHOLOGY.md` for the separate rights-reviewed book catalog.
