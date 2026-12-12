#!/usr/bin/env python3
"""Build the "Conjugaison CE1-CE2" (conjugation, French primary school) dataset.

Content follows the French cycle 2 curriculum: présent, futur, imparfait and passé composé
of être, avoir, a few -er verbs and the most frequent irregular verbs.

Every option shown to the player is a real French form: wrong options are other persons of
the same verb at the same tense (plus one form of another verb), never invented words.

All conjugation tables are written by hand below; no external source is needed.
Usage: python3 tools/build_conjugaison.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_JSON = ROOT / "data" / "conjugaison-ce1-ce2.fr.json"

PERSONS = ["1s", "2s", "3s", "1p", "2p", "3p"]
PRONOUNS = ["je", "tu", "elle", "nous", "vous", "ils"]
TENSES = ["présent", "futur", "imparfait", "passé composé"]
TENSE_ADVERB = {"présent": "Aujourd'hui", "futur": "Demain", "imparfait": "Autrefois", "passé composé": "Hier"}

# Subjects shown in the sentences (3rd person singular is feminine and 3rd person plural masculine,
# so that the agreement of the past participle with être is unambiguous).
SUBJECTS = ["je", "tu", "Léa", "nous", "vous", "les enfants"]


def er_verb(inf):
    """Regular -er verb (with the -ge- spelling rule of manger, nager...)."""
    stem = inf[:-2]
    soft = stem + "e" if stem.endswith("g") else stem  # nous mangeons, je mangeais
    return {
        "présent": [stem + "e", stem + "es", stem + "e", soft + "ons", stem + "ez", stem + "ent"],
        "futur": [inf + e for e in ["ai", "as", "a", "ons", "ez", "ont"]],
        "imparfait": [soft + "ais", soft + "ais", soft + "ait", stem + "ions", stem + "iez", soft + "aient"],
        "participe": stem + "é",
        "aux": "avoir",
    }


def irregular(present, futur_stem, imparfait_stem, participe, aux="avoir"):
    return {
        "présent": present.split(),
        "futur": [futur_stem + e for e in ["ai", "as", "a", "ons", "ez", "ont"]],
        "imparfait": [imparfait_stem + e for e in ["ais", "ais", "ait", "ions", "iez", "aient"]],
        "participe": participe,
        "aux": aux,
    }


VERBS = {
    "être": irregular("suis es est sommes êtes sont", "ser", "ét", "été"),
    "avoir": irregular("ai as a avons avez ont", "aur", "av", "eu"),
    "chanter": er_verb("chanter"),
    "jouer": er_verb("jouer"),
    "aimer": er_verb("aimer"),
    "manger": er_verb("manger"),
    "aller": irregular("vais vas va allons allez vont", "ir", "all", "allé", aux="être"),
    "dire": irregular("dis dis dit disons dites disent", "dir", "dis", "dit"),
    "faire": irregular("fais fais fait faisons faites font", "fer", "fais", "fait"),
    "pouvoir": irregular("peux peux peut pouvons pouvez peuvent", "pourr", "pouv", "pu"),
    "partir": irregular("pars pars part partons partez partent", "partir", "part", "parti", aux="être"),
    "prendre": irregular("prends prends prend prenons prenez prennent", "prendr", "pren", "pris"),
    "venir": irregular("viens viens vient venons venez viennent", "viendr", "ven", "venu", aux="être"),
    "voir": irregular("vois vois voit voyons voyez voient", "verr", "voy", "vu"),
    "vouloir": irregular("veux veux veut voulons voulez veulent", "voudr", "voul", "voulu"),
}

# Sentence end for each verb (must make sense with every subject and every tense).
COMPLEMENTS = {
    "être": "à la maison",
    "avoir": "un vélo rouge",
    "chanter": "une chanson",
    "jouer": "au ballon",
    "aimer": "les gâteaux",
    "manger": "une pomme",
    "aller": "à la piscine",
    "dire": "bonjour à la maîtresse",
    "faire": "un gâteau",
    "pouvoir": "jouer dehors",
    "partir": "en vacances",
    "prendre": "le bus",
    "venir": "à la fête",
    "voir": "la mer",
    "vouloir": "un chien",
}

AUX_PRESENT = {"avoir": VERBS["avoir"]["présent"], "être": VERBS["être"]["présent"]}
# Past participle agreement with être, for the subjects above: je/tu masculine singular,
# Léa feminine singular, nous/vous/les enfants masculine plural.
PP_AGREEMENT = ["", "", "e", "s", "s", "s"]

VOWELS = "aeéèêiîoôuh"


def at(tense):
    """'au présent', 'à l'imparfait'..."""
    return f"à l'{tense}" if tense[0] in VOWELS else f"au {tense}"


def forms(inf, tense):
    v = VERBS[inf]
    if tense != "passé composé":
        return v[tense]
    aux = AUX_PRESENT[v["aux"]]
    if v["aux"] == "être":
        return [f"{aux[i]} {v['participe']}{PP_AGREEMENT[i]}" for i in range(6)]
    return [f"{aux[i]} {v['participe']}" for i in range(6)]


def with_pronoun(i, form):
    """'je' + form, with elision (j'aime), using the pronoun of the person."""
    p = PRONOUNS[i]
    if p == "je" and form[0] in VOWELS:
        return "j'" + form
    return f"{p} {form}"


def sentence(inf, tense, i, form):
    """Sentence with a blank, e.g. "Demain, nous ___ une chanson. (chanter)"."""
    subj = SUBJECTS[i]
    if subj == "je" and form[0] in VOWELS:
        subj = "j'"
    sep = "" if subj.endswith("'") else " "
    adverb = TENSE_ADVERB[tense]
    return f"{adverb}, {subj}{sep}___ {COMPLEMENTS[inf]}. ({inf})"


def reminder(inf, tense):
    """Full conjugation of the verb at this tense, shown on the card ("À retenir")."""
    fs = forms(inf, tense)
    pronouns = ["je", "tu", "il", "nous", "vous", "ils"]
    agreement = tense == "passé composé" and VERBS[inf]["aux"] == "être"
    if agreement:  # masculine forms in the table, the feminine is explained after
        fs = [f"{AUX_PRESENT['être'][i]} {VERBS[inf]['participe']}{'s' if i >= 3 else ''}" for i in range(6)]
    parts = []
    for i, f in enumerate(fs):
        p = pronouns[i]
        parts.append("j'" + f if p == "je" and f[0] in VOWELS else f"{p} {f}")
    text = f"{inf} {at(tense)} : " + ", ".join(parts) + "."
    if agreement:
        pp = VERBS[inf]["participe"]
        text += f" Avec « être », le participe s'accorde avec le sujet : elle est {pp}e, elles sont {pp}es."
    return text


def slug(s):
    return (s.replace("ê", "e").replace("é", "e").replace("è", "e").replace(" ", "-"))


def main():
    items = []
    for inf in VERBS:
        for tense in TENSES:
            fs = forms(inf, tense)
            for i, form in enumerate(fs):
                items.append({
                    "id": f"{slug(inf)}-{slug(tense)}-{PERSONS[i]}",
                    "conjugated": with_pronoun(i, form),
                    "sentence": sentence(inf, tense, i, form),
                    "form": form,
                    "infinitive": inf,
                    "tense": tense,
                    "table": f"{inf} {at(tense)}",
                    "reminder": reminder(inf, tense),
                })

    def complete(tense, prompt, unlock=None):
        qt = {"id": f"sentence>form:{slug(tense)}", "given": "sentence", "find": "form",
              "mode": "single", "where": {"tense": [tense]}, "prompt": prompt}
        if unlock:
            qt["unlock"] = {"after": unlock, "mastery": 35}
        return qt

    present = "sentence>form:present"
    question_types = [
        complete("présent", "Complète avec le verbe conjugué au présent."),
        {"id": "conjugated>infinitive", "given": "conjugated", "find": "infinitive", "mode": "single",
         "prompt": "Quel est l'infinitif de ce verbe ?"},
        complete("futur", "Complète avec le verbe conjugué au futur.", [present]),
        complete("passé composé", "Complète avec le verbe conjugué au passé composé.", [present]),
        complete("imparfait", "Complète avec le verbe conjugué à l'imparfait.", [present]),
        {"id": "sentence<>form:present", "given": "sentence", "find": "form", "mode": "match",
         "where": {"tense": ["présent"]}, "prompt": "Associe chaque phrase au bon verbe (présent).",
         "unlock": {"after": [present], "mastery": 35}},
        {"id": "conjugated>tense", "given": "conjugated", "find": "tense", "mode": "single",
         "prompt": "À quel temps est ce verbe ?",
         "unlock": {"after": [present, "sentence>form:futur", "sentence>form:passe-compose"], "mastery": 35}},
    ]

    dataset = {
        "id": "conjugaison-ce1-ce2",
        "title": "Conjugaison",
        "description": "Présent, futur, imparfait et passé composé (CE1-CE2).",
        "language": "fr",
        "itemLabel": "forme",
        "attributes": {
            "conjugated": {"label": "Verbe conjugué", "type": "text", "role": "title"},
            "sentence": {"label": "Phrase", "type": "text"},
            "form": {"label": "Forme", "type": "text"},
            "infinitive": {"label": "Infinitif", "type": "text"},
            "tense": {"label": "Temps", "type": "text"},
            "table": {"label": "Conjugaison", "type": "text", "role": "group"},
            "reminder": {"label": "À retenir", "type": "text", "role": "info"},
        },
        "questionTypes": question_types,
        "items": items,
    }
    OUT_JSON.write_text(json.dumps(dataset, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(items)} items written to {OUT_JSON.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
