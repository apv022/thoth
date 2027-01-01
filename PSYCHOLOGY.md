# Psychology reading shelf

The Psychology shelf brings together historical psychology, philosophy of mind,
experimental psychology, emotion, learning, development, psychoanalysis, sexuality,
gender studies, and social psychology. Use it as a history of competing ideas,
not a set of diagnoses or instructions for manipulating people.

```sh
cd ~/Thoth-src && git pull --ff-only && python3 thoth.py update --shelf Psychology
```

A focused update downloads only missing or changed psychology editions, reindexes
previously cached editions when their category tags change, and preserves the
other locally cached books. All new managed EPUBs were obtained from Project
Gutenberg, checked for consistent title, author, translator, edition ID and an
explicit US public-domain declaration, archive integrity, readable sections and
SHA-256. The original psychology selection also checked named contributors
against a 1971 death-date cutoff. See [edition evidence](sources/editions.json)
for the scope of later checks. This is an edition screening, not blanket international copyright advice.
The Gutenberg metadata date is its digital edition date, not necessarily the
original print publication date.

## Reading routes

Start with [the Perception study](studies/perception.md), [Jung and the moth](studies/jung.md), [Freud’s translators](studies/compilations.md) or [memory for detail](studies/memory.md). For experiments and models see [the study path](studies/editions-ideas.md) and [modern research](studies/references-psych.md). The reviewed files include *Computational Cognitive Neuroscience* v5.0.1 and Danielle Navarro’s *Learning statistics with R* v0.6. Check the latter’s preface for limitations of the software examples.

- **Foundations:** Plato, Aristotle, Hume, James, Wundt, Ebbinghaus, Titchener,
  Köhler; compare philosophical introspection with experimental methods.
- **Motivation and cognition:** Darwin, Ribot, emotion, habits, memory, sleep
  and attention; separate observations from historical causal explanations.
- **Depth psychology:** Freud and Jung, theoretical development, libido and
  symbols; distinguish historical schools from demonstrated clinical effects.
- **Sexuality and gender:** historical sexology, women's education and social
  roles, desire and relationships; read Ellis, Hollingworth, Addams and historical
  critics side by side. Historical prejudices and outdated classifications are
  not reliable clinical or scientific conclusions.
- **Social psychology:** crowd behavior, institutions, group norms, motivation,
  workplace organization, social learning and power; compare claims with
  contemporary experimental evidence and counterexamples.
- **Research literacy:** measurement, confounding, sampling, causal inference,
  replication, effect sizes and distributional overlap; do not infer an
  individual's personality from an average group difference.

For male and female psychology, use shared human motivations as the baseline
and compare sex-linked findings and gendered experiences on each dimension.
Biological sex, gender identity, cultural expectations and individual variation
are distinguishable concepts. Evolutionary hypotheses about mating, status,
security, parenthood and reproductive incentives require evidence and may be
context-dependent. A group average is not a rule for any person. Older authors
sometimes use demeaning, racist, sexist or otherwise inaccurate language; retain
historical context and challenge claims using empirical research.

## Contemporary books: authorized online reading and local imports

These books have official open reading pages or institutional open-textbook
records. Follow the current license and download options at the originating
publisher. These records are reading leads. Where the catalog also offers a
copy, its permission applies to that precise version and file. An authorized PDF/EPUB can be imported privately with
`python3 thoth.py import /path/to/book.pdf`. Never commit a private import.

| Book | Authorized source |
|---|---|
| Psychology 2e | [OpenStax](https://openstax.org/books/psychology-2e/pages/preface) |
| Introduction to Psychology | [Open Textbook Library](https://open.umn.edu/opentextbooks/uki/textbooks/introduction-to-psychology) |
| Research Methods in Psychology | [Open Textbook Library](https://open.umn.edu/opentextbooks/uki/textbooks/research-methods-in-psychology-3rd-american-edition) |
| Introduction to Psychology: The Full Noba Collection | [Open Textbook Library](https://open.umn.edu/opentextbooks/uki/textbooks/introduction-to-psychology-the-full-noba-collection) |
| Lifespan Development: A Psychological Perspective | [Open Textbook Library](https://open.umn.edu/opentextbooks/01/textbooks/lifespan-development-a-psychological-perspective) |
| Learning Statistics with R | [Author’s edition](https://old.learningstatisticswithr.com/) · managed ID `navarro-learning-statistics-r` |
| Principles of Social Psychology | [Open Textbook Library](https://open.umn.edu/opentextbooks/uki/textbooks/principles-of-social-psychology-2014) |
| Statistical Thinking for the 21st Century | [Open Textbook Library](https://open.umn.edu/opentextbooks/uki/textbooks/statistical-thinking-for-the-21st-century) |
| Cognitive Psychology | [Open Education Network Manifold](https://manifold.open.umn.edu/projects/cognitive-psychology) |

## Popular and specialized modern books: reference-only

These publisher/library records are acquisition leads, not freely redistributable
editions. Borrow, purchase or access via an authorized library, and check any
private-import rights. No modern copyrighted file is bundled.
- Daniel Kahneman, [Thinking, Fast and Slow](https://www.penguinrandomhouse.com/books/89308/thinking-fast-and-slow-by-daniel-kahneman/)
- Daniel Goleman, [Emotional Intelligence](https://www.penguinrandomhouse.com/books/69105/emotional-intelligence-by-daniel-goleman/)
- Daniel Goleman, [Social Intelligence](https://www.penguinrandomhouse.com/books/69110/social-intelligence-by-daniel-goleman/9780553384499/)
- Robert Cialdini, [Influence, revised edition](https://search.worldcat.org/title/1260124818)
- David Buss, [The Evolution of Desire, revised edition](https://www.hachettebookgroup.com/titles/david-m-buss/the-evolution-of-desire/9780465093304/?lens=basic-books)
- Dale Carnegie, [How to Win Friends and Influence People, updated edition](https://www.simonandschuster.com/books/How-to-Win-Friends-and-Influence-People/Dale-Carnegie/Dale-Carnegie-Books/9781982171452/)
- Amir Levine and Rachel Heller, [Attached](https://www.penguinrandomhouse.com/books/303069/attached-by-amir-levine-md-and-rachel-sf-heller-ma/)
- Jonathan Haidt, [The Righteous Mind](https://www.penguinrandomhouse.com/books/73535/the-righteous-mind-by-jonathan-haidt/9780307455772/)

Popular summaries are entry points, not substitutes for the underlying research.
