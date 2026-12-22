# Apprendre en jouant (Learn by Playing)

An **adaptive**, **subject-agnostic** quiz game: the engine knows nothing about the topic being
studied. Everything (attributes, question types, items) comes from JSON files committed in
`data/`. The site is 100% static (HTML/CSS/JavaScript, no build step) and is hosted on GitHub Pages.

Available datasets:

| Dataset | File | Contents |
|---|---|---|
| Pays du monde (countries of the world) | `data/pays-du-monde.fr.json` | 197 countries: name, flag, silhouette, capital, region |
| Conjugaison CE1 (conjugation) | `data/conjugaison-ce1.fr.json` | 15 verbs (être, avoir, -er verbs, frequent irregular verbs) × présent, futur × 6 persons: sentence to complete, infinitive, tense |
| Conjugaison CE2 (conjugation) | `data/conjugaison-ce2.fr.json` | Same 15 verbs × présent, futur, imparfait, passé composé × 6 persons |
| Conjugaison CM1 (conjugation) | `data/conjugaison-cm1.fr.json` | 20 verbs (adds commencer, 2nd group finir/choisir, mettre, savoir) × CE2 tenses + passé simple (3rd persons); verb group |
| Conjugaison CM2 (conjugation) | `data/conjugaison-cm2.fr.json` | Same 20 verbs × futur, imparfait, passé simple (3rd persons), passé composé, plus-que-parfait, conditionnel présent, impératif présent |
| Grammaire CE1 (grammar) | `data/grammaire-ce1.fr.json` | Homophones a/à, et/est, son/sont, regular adjective agreement, parts of speech, noun plurals (-s, -x, unchanged) |
| Grammaire CE2 (grammar) | `data/grammaire-ce2.fr.json` | CE1 notions, plus on/ont, ou/où, ces/ses, irregular adjectives, plurals in -al and -ou |
| Grammaire CM1 (grammar) | `data/grammaire-cm1.fr.json` | Homophones (ce/se, c'est/s'est, mes/mais, leur/leurs, la/l'a/là, peu/peut/peux), -é/-er/-ez/-ait, subject-verb agreement, parts of speech (adverb, preposition, conjunction), functions, sentence types |
| Grammaire CM2 (grammar) | `data/grammaire-cm2.fr.json` | Homophones (quelle/qu'elle, ni/n'y, sans/s'en, dans/d'en), futur vs conditionnel, past participle with être, functions, kinds of adverbials, noun phrase expansions, simple/complex sentences |
| Vie marine (enfants) (marine life) | `data/vie-marine-simple.fr.json` | 99 marine living things (animals, algae and plants) in 12 groups: name, photo, group, « Le savais-tu ? » (did you know?) |
| Biologie marine (marine biology, diving course) | `data/biologie-marine.fr.json` | 15 groups (criterion, diving sign), their sub-groups and species (vernacular name, alias, photo); species lists provided by the author |

## Running the game

Locally (`fetch` does not work over `file://`):

```sh
python3 -m http.server 8000   # then http://localhost:8000
```

Online: enable GitHub Pages on the main branch, root folder (the `.nojekyll` file
is already present).

## Specifications

### Game flow

1. **Home**: choose the dataset and the nickname (list of existing players or a new nickname).
   The player's progress on the chosen dataset is shown (« 42 % maîtrisé », i.e. 42% mastered).
2. **Sequence** of questions, 10 by default (configurable).
3. After each answer:
   - if it is correct: « Bravo ! » (well done!), then the next question follows automatically;
   - if it is wrong: the correct answer is shown along with the **item card**
     (and the card of the item chosen by mistake).
4. **Summary** at the end of the sequence: score, percentage of correct answers, change in overall
   mastery of the dataset, and per-question details.

Other screens:
- **Réglages** (settings): number of choices N (2 to 8, default 5) and sequence length (3 to 50, default 10).
  It also holds the player list, resetting their data (per dataset
  or entirely) and deleting them.
- **Fiches et crédits** (cards and credits): all the cards of a dataset, with search, group filter
  and the credits of each image.

### Question types

A question links a given value (`given`) to an answer (`find`):

- **`single`** (choose among N): one given value, N proposed answers, all with distinct values.
  If the same given value can match several answers (e.g. "family → animal"), the question
  automatically switches to **multiple answers**: between 1 and N-1 correct answers, which the player
  selects and then confirms.
- **`match`** (N↔N matching): N given values and N answers to pair up. The player taps one item
  in each column. Each pair is scored separately: a pair is correct if it was
  found without a mistake.

**Grouping rule**: if an attribute has the `group` role (e.g. the world region), the
options include the correct answer, N-2 items from the **same group** and 1 item from
**another group**. If the group does not have enough items, the rest is filled at random. The rule does
not apply to questions about the group itself. With only 2 choices, the wrong option comes from the
same group (e.g. homophones: « a » versus « à »).

An item missing an attribute is simply excluded from the question types that need it.

**Progressive unlocking**: a question type can carry a condition
`"unlock": {"after": ["name>capital", "capital>name"], "mastery": 35}`. It is then offered
only once **35% of the pairs** of the types listed in `after` are mastered. Without `after`, the
overall mastery of the dataset is what counts. The home screen shows the number of unlocked types and the summary
announces newly available types. Players thus start with simple questions (1 → N)
before moving on to N ↔ N matching and "two-step" questions.

For countries:

| Type | Available |
|---|---|
| flag → name, name → flag, silhouette → name, name → silhouette, name → capital, capital → name, name → region | from the start |
| flags ↔ names (matching) | from the start |
| silhouette → capital | 35% of (name → capital, silhouette → name) |
| capital → flag | 35% of (name → capital, flag → name) |
| names ↔ capitals (matching) | 35% of (name → capital, capital → name) |
| capitals ↔ silhouettes (matching) | 35% of (silhouette → capital, name → silhouette, silhouette → name) |

### Adaptive learning

- Tracking is done per **(question type, item)** pair: recognizing the flag of
  France does not prove you know its capital.
- **Leitner**-style box system (boxes 0 to 5): a correct answer moves the pair up one
  box, a wrong one sends it back to box 0.
- **Composition of each sequence** (`SEQUENCE_MIX`): about **40% « à revoir » questions** (to review)
  (pairs answered wrongly, until the correct answer has been confirmed twice),
  **10% revisions** (pairs answered correctly, least certain first) and **the rest
  new questions**. If a category lacks candidates, its share goes to the others. The summary shows
  the category of each question.
- **No notion of time**: only the answers given count. Among « à revoir » questions,
  the most often missed pairs are favored; among revisions, those in the low boxes.
- Within a sequence, the same pair is never asked twice, and two consecutive questions are
  of different types.
- **Mastery** of a dataset = share of (type, item) pairs in box 3 or higher.

The parameters are grouped at the top of `js/engine.js`.

### Players and storage

- Nickname without password; several players per browser.
- Everything is stored in the browser's **LocalStorage** (key `apprendre.v1`): settings, players,
  per-pair statistics `{box, ok, ko, last}` and sequence history.
- The **current sequence** is also saved after each answer: reloading the page
  (F5) resumes it at the next question. « Quitter » (quit) abandons it.
- LocalStorage is specific to each address: `localhost:8000` and `127.0.0.1:8000` are two
  separate spaces, as is a private browsing window. There is no export and no
  sync between devices.
- Items are identified by their **Wikidata QID**, which lets progress
  survive data updates.

### Language

Everything is in French, including the data. For another language, create another dataset:
the language appears in the file name (`*.fr.json`) and in the `language` field.

## Dataset format

```jsonc
{
  "id": "pays-du-monde",            // stable identifier (progress key)
  "title": "Pays du monde",
  "description": "…",
  "language": "fr",
  "itemLabel": "pays",              // generic name of the items (display)
  "balanceGroups": true,            // optional: each group has the same chance of being drawn
  "attributes": {
    "name":       { "label": "Nom",        "type": "text",  "role": "title" },
    "flag":       { "label": "Drapeau",    "type": "image", "border": true },
    "silhouette": { "label": "Silhouette", "type": "image" },
    "capital":    { "label": "Capitale",   "type": "text" },
    "region":     { "label": "Région",     "type": "text",  "role": "group" }
  },
  "questionTypes": [               // optional: otherwise all "single" combinations
    { "id": "flag>name", "given": "flag", "find": "name", "mode": "single",
      "prompt": "À quel pays appartient ce drapeau ?" },
    { "id": "flag<>name", "given": "flag", "find": "name", "mode": "match",
      "prompt": "Associez chaque drapeau à son pays" },
    { "id": "name<>capital", "given": "name", "find": "capital", "mode": "match",
      "prompt": "Associez chaque pays à sa capitale",
      "unlock": { "after": ["name>capital", "capital>name"], "mastery": 35 } }
  ],
  "items": [
    {
      "id": "Q142",                 // Wikidata QID preferably
      "name": "France",
      "flag": {
        "url": "https://upload.wikimedia.org/…/330px-Flag_of_France.svg.png",
        "credit": "Auteur — Public domain, via Wikimedia Commons",
        "license": "Public domain",
        "source": "https://commons.wikimedia.org/wiki/File:Flag_of_France.svg",
        "file": "Flag of France.svg"
      },
      "capital": "Paris",
      "region": "Europe de l'Ouest",
      "wikidata": { "label": "France", "P36": ["Q90"], "P41": ["Flag of France.svg"] }
    }
  ]
}
```

- **Attribute types**: `text` or `image`. An image is an object `{url, credit, license, source, file}`.
  The `"border": true` option on an image attribute adds a 1 px black border (flags: avoids white on white).
- **Roles**: `title` (name shown on the card), `group` (attribute used to group the options),
  `info` (text shown only on the card, never in a question — e.g. « Le savais-tu ? »),
  `kind` (type of card when a dataset mixes several kinds of items, e.g. « Groupe », « Sous-groupe »,
  « Espèce »: shown above the card title and offered as a filter on the cards screen; combine it
  with `where` so that each question type only uses one kind of card).
- **`"balanceGroups": true` option** (at dataset level): a group is drawn at random first,
  then an item within that group. Without it, items are drawn one by one and large
  groups dominate (54 African countries versus 6 in East Asia). Enabled for countries, not for
  marine life, where the single sponge would come up as often as all 22 fish combined.
- **`"where"` on a question type**: `{"where": {"tense": ["présent"]}}` restricts the type to the
  items whose attribute has one of these values (e.g. one question type per tense, unlocked one after the other).
- **`"choices"` on a question type**: fixed number of options for this type, overriding the
  player's setting (e.g. `2` for homophones).
- **No invented words** in language datasets: every option is a real form (another person of the
  same verb, another form of the same adjective, the other homophone) or a rule.
- **`"square": true` option** on an image attribute: displayed cropped to a square (photos).
- **`wikidata`**: snapshot of the Wikidata values at generation time, compared every
  week by the check script (except the photo, P18, which may change freely).
- The catalog `data/datasets.json` lists the datasets offered on the home screen.
- During a question, images have neither alt text nor a visible credit, so as not to
  give away the answer. Credits are shown on the cards.

## Images and licenses

Only **freely licensed** images are used: public domain, CC0, CC BY, CC BY-SA
or open government licenses. They are looked up in Wikidata first, then in Wikimedia
Commons. Each image stores its URL and credits.

- **Flags**: Wikidata P41. We link to a 330 px PNG thumbnail served by Wikimedia
  (no local copy). The author and license come from the Commons API.
- **Silhouettes**: SVGs generated by the script from the Wikidata P3896 outline (Commons
  `Data:*.map`, CC0, based on Natural Earth) and stored in `data/images/pays/silhouettes/`.
  Only the main territory and what lies close to it are kept (no distant overseas territories).

## Tools (Python, standard library only)

| Command | Purpose |
|---|---|
| `python3 tools/build_countries.py` | Regenerates the « Pays du monde » dataset from Wikidata and Commons (`--skip-silhouettes` to avoid re-downloading existing outlines) |
| `python3 tools/build_conjugaison.py` | Regenerates « Conjugaison » CE1, CE2, CM1 and CM2: conjugation tables, sentences and reminders written by hand in the script (no external source) |
| `python3 tools/build_grammaire.py` | Regenerates « Grammaire » CE1 and CE2: homophone sentences, adjectives, parts of speech and plurals written by hand in the script |
| `python3 tools/build_grammaire_cm.py` | Regenerates « Grammaire » CM1 and CM2: homophones, verb endings, agreements, parts of speech, functions and sentence structure, written by hand in the script |
| `python3 tools/build_marine_simple.py` | Regenerates « Vie marine »: list of items, groups and « Le savais-tu ? » in the script; Wikidata P18 photo or a hand-picked Commons file (`IMAGE_OVERRIDES`); no images copied into the repository |
| `python3 tools/build_biologie_marine.py` | Regenerates « Biologie marine »: groups (criterion, how to make the sign), sub-groups and species written in the script; species photo from Wikidata P18 or a Commons file; sign images from `data/images/signes/<group-slug>.*` |
| `python3 tools/check_datasets.py` | Check: structure, licenses, dead URLs, missing local files, changed Wikidata values (`--no-urls`, `--no-wikidata`, or a dataset id to target one) |
| `node tests/engine.test.mjs [dataset.json]` | Simulation of 300 sequences: uniqueness of options, group rule, multiple answers, matching |

The GitHub Actions workflow `.github/workflows/check-datasets.yml` runs the check **every Monday**
(and on every change to the data or code). If there is a problem, the run fails,
GitHub sends a notification and the report appears in the run summary.

### Editorial choices for countries

- List: **sovereign states only** (no overseas territories or dependencies): the 193 UN members (including Denmark, which Wikidata does not link directly to
  the UN), the Vatican, Palestine, Kosovo and Taiwan.
- The data follows Wikidata. When Wikidata lists several capitals, the choice is made
  in `CAPITAL_OVERRIDES` (`tools/build_countries.py`). A few names are shortened in
  `NAME_OVERRIDES` (China, Palestine, Micronesia, Netherlands).
- Regions: 18 regions based on the UN sub-regions (M49), defined in `REGIONS`.

## Structure

```
index.html            single page
css/style.css         styles (automatic light/dark theme, mobile first)
js/app.js             UI: home, question, matching, summary, settings, cards
js/engine.js          engine: adaptive drawing, question building, mastery
js/dataset.js         loading and preparing datasets
js/storage.js         LocalStorage: players, settings, statistics
data/datasets.json    catalog
data/*.json           datasets
data/images/          locally generated images
tools/                Python generation and check scripts
tests/                engine tests (Node ≥ 18)
LICENSE               MIT license for the code
```

## License

The code (HTML, CSS, JavaScript, Python scripts, tests) is released under the **MIT** license (see
`LICENSE`). The images referenced by the datasets each keep their own license,
stated with their credits in the dataset file and on the cards.

## Ideas

- A skill to complete or create datasets on demand.
- Advanced « Biologie marine » dataset (exact species).
