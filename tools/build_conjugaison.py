#!/usr/bin/env python3
"""Build the "Conjugaison CE1", "CE2", "CM1" and "CM2" (conjugation, French primary school) datasets.

Content follows the French curriculum (cycles 2 and 3), for être, avoir, -er verbs, 2nd group
verbs (CM) and the most frequent irregular verbs:
  - CE1: présent and futur;
  - CE2: présent, futur, imparfait and passé composé;
  - CM1: the CE2 tenses with more verbs, plus the passé simple (3rd persons) and the verb group;
  - CM2: futur, imparfait, passé simple (3rd persons), passé composé, plus-que-parfait,
         conditionnel présent and impératif présent.

Every option shown to the player is a real French form: wrong options are other persons of
the same verb at the same tense (plus one form of another verb), never invented words.

All conjugation tables are written by hand below; no external source is needed.
Usage: python3 tools/build_conjugaison.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PERSONS = ["1s", "2s", "3s", "1p", "2p", "3p"]
PRONOUNS = ["je", "tu", "elle", "nous", "vous", "ils"]
IMPERATIVE_PERSONS = ["tu", None, None, "nous", "vous", None]
TENSE_ADVERB = {
    "présent": "Aujourd'hui", "futur": "Demain", "imparfait": "Autrefois", "passé composé": "Hier",
    "passé simple": "Ce jour-là", "plus-que-parfait": "La veille",
    "conditionnel présent": "Si c'était possible",
}
# Persons taught for each tense (default: all six).
TENSE_PERSONS = {"passé simple": [2, 5], "impératif présent": [0, 3, 4]}
# Compound tenses: tense of the auxiliary.
COMPOUND = {"passé composé": "présent", "plus-que-parfait": "imparfait"}

# Subjects shown in the sentences (3rd person singular is feminine and 3rd person plural masculine,
# so that the agreement of the past participle with être is unambiguous).
SUBJECTS = ["je", "tu", "Léa", "nous", "vous", "les enfants"]

ENDINGS = {
    "futur": ["ai", "as", "a", "ons", "ez", "ont"],
    "imparfait": ["ais", "ais", "ait", "ions", "iez", "aient"],
    "conditionnel présent": ["ais", "ais", "ait", "ions", "iez", "aient"],
}


def er_verb(inf):
    """Regular -er verb (with the -ge- and -ç- spelling rules of manger, commencer...)."""
    stem = inf[:-2]
    if stem.endswith("g"):
        soft = stem + "e"  # nous mangeons, je mangeais, il mangea
    elif stem.endswith("c"):
        soft = stem[:-1] + "ç"  # nous commençons, je commençais, il commença
    else:
        soft = stem
    return {
        "présent": [stem + "e", stem + "es", stem + "e", soft + "ons", stem + "ez", stem + "ent"],
        "futur": [inf + e for e in ENDINGS["futur"]],
        "imparfait": [soft + "ais", soft + "ais", soft + "ait", stem + "ions", stem + "iez", soft + "aient"],
        "conditionnel présent": [inf + e for e in ENDINGS["conditionnel présent"]],
        "passé simple": [None, None, soft + "a", None, None, stem + "èrent"],
        "impératif présent": [stem + "e", None, None, soft + "ons", stem + "ez", None],
        "participe": stem + "é",
        "aux": "avoir",
        "group": "1er groupe",
    }


def ir_verb(inf):
    """2nd group verb (finir: nous finissons)."""
    stem = inf[:-2]
    return {
        "présent": [stem + e for e in ["is", "is", "it", "issons", "issez", "issent"]],
        "futur": [inf + e for e in ENDINGS["futur"]],
        "imparfait": [stem + "iss" + e for e in ENDINGS["imparfait"]],
        "conditionnel présent": [inf + e for e in ENDINGS["conditionnel présent"]],
        "passé simple": [None, None, stem + "it", None, None, stem + "irent"],
        "impératif présent": [stem + "is", None, None, stem + "issons", stem + "issez", None],
        "participe": stem + "i",
        "aux": "avoir",
        "group": "2e groupe",
    }


def irregular(present, futur_stem, imparfait_stem, participe, aux="avoir",
              passe_simple=None, imperative=None, group="3e groupe"):
    ps = passe_simple.split() if passe_simple else [None, None]
    imp = imperative.split() if imperative else [None, None, None]
    return {
        "présent": present.split(),
        "futur": [futur_stem + e for e in ENDINGS["futur"]],
        "imparfait": [imparfait_stem + e for e in ENDINGS["imparfait"]],
        "conditionnel présent": [futur_stem + e for e in ENDINGS["conditionnel présent"]],
        "passé simple": [None, None, ps[0], None, None, ps[1]],
        "impératif présent": [imp[0], None, None, imp[1], imp[2], None],
        "participe": participe,
        "aux": aux,
        "group": group,
    }


# The imperative is only asked where it makes sense with the complement below
# (not for avoir, aimer, pouvoir, vouloir, voir, savoir).
VERBS = {
    "être": irregular("suis es est sommes êtes sont", "ser", "ét", "été",
                      passe_simple="fut furent", imperative="sois soyons soyez", group=None),
    "avoir": irregular("ai as a avons avez ont", "aur", "av", "eu", passe_simple="eut eurent", group=None),
    "chanter": er_verb("chanter"),
    "jouer": er_verb("jouer"),
    "aimer": er_verb("aimer"),
    "manger": er_verb("manger"),
    "commencer": er_verb("commencer"),
    "finir": ir_verb("finir"),
    "choisir": ir_verb("choisir"),
    "aller": irregular("vais vas va allons allez vont", "ir", "all", "allé", aux="être",
                       passe_simple="alla allèrent", imperative="va allons allez"),
    "dire": irregular("dis dis dit disons dites disent", "dir", "dis", "dit",
                      passe_simple="dit dirent", imperative="dis disons dites"),
    "faire": irregular("fais fais fait faisons faites font", "fer", "fais", "fait",
                       passe_simple="fit firent", imperative="fais faisons faites"),
    "pouvoir": irregular("peux peux peut pouvons pouvez peuvent", "pourr", "pouv", "pu",
                         passe_simple="put purent"),
    "partir": irregular("pars pars part partons partez partent", "partir", "part", "parti", aux="être",
                        passe_simple="partit partirent", imperative="pars partons partez"),
    "prendre": irregular("prends prends prend prenons prenez prennent", "prendr", "pren", "pris",
                         passe_simple="prit prirent", imperative="prends prenons prenez"),
    "venir": irregular("viens viens vient venons venez viennent", "viendr", "ven", "venu", aux="être",
                       passe_simple="vint vinrent", imperative="viens venons venez"),
    "voir": irregular("vois vois voit voyons voyez voient", "verr", "voy", "vu", passe_simple="vit virent"),
    "vouloir": irregular("veux veux veut voulons voulez veulent", "voudr", "voul", "voulu",
                         passe_simple="voulut voulurent"),
    "mettre": irregular("mets mets met mettons mettez mettent", "mettr", "mett", "mis",
                        passe_simple="mit mirent", imperative="mets mettons mettez"),
    "savoir": irregular("sais sais sait savons savez savent", "saur", "sav", "su", passe_simple="sut surent"),
}
VERBS["aimer"]["impératif présent"] = [None] * 6

# Sentence end for each verb (must make sense with every subject and every tense).
COMPLEMENTS = {
    "être": "à la maison",
    "avoir": "un vélo rouge",
    "chanter": "une chanson",
    "jouer": "au ballon",
    "aimer": "les gâteaux",
    "manger": "une pomme",
    "commencer": "un dessin",
    "finir": "le puzzle",
    "choisir": "un livre",
    "aller": "à la piscine",
    "dire": "bonjour à la maîtresse",
    "faire": "un gâteau",
    "pouvoir": "jouer dehors",
    "partir": "en vacances",
    "prendre": "le bus",
    "venir": "à la fête",
    "voir": "la mer",
    "vouloir": "un chien",
    "mettre": "un manteau",
    "savoir": "la réponse",
}

# Past participle agreement with être, for the subjects above: je/tu masculine singular,
# Léa feminine singular, nous/vous/les enfants masculine plural.
PP_AGREEMENT = ["", "", "e", "s", "s", "s"]

VOWELS = "aeéèêiîoôuh"

CE_VERBS = ["être", "avoir", "chanter", "jouer", "aimer", "manger", "aller", "dire", "faire",
            "pouvoir", "partir", "prendre", "venir", "voir", "vouloir"]
CM_VERBS = ["être", "avoir", "chanter", "jouer", "aimer", "manger", "commencer", "finir", "choisir",
            "aller", "dire", "faire", "pouvoir", "partir", "prendre", "venir", "voir", "vouloir",
            "mettre", "savoir"]


def at(tense):
    """'au présent', 'à l'imparfait'..."""
    return f"à l'{tense}" if tense[0] in VOWELS else f"au {tense}"


def forms(inf, tense):
    """Six forms (None for the persons not used at this tense)."""
    v = VERBS[inf]
    if tense not in COMPOUND:
        return v[tense]
    aux = VERBS[v["aux"]][COMPOUND[tense]]
    if v["aux"] == "être":
        return [f"{aux[i]} {v['participe']}{PP_AGREEMENT[i]}" for i in range(6)]
    return [f"{aux[i]} {v['participe']}" for i in range(6)]


def persons(tense):
    return TENSE_PERSONS.get(tense, range(6))


def with_pronoun(i, form, tense):
    """'je' + form, with elision (j'aime), using the pronoun of the person; 'chante !' at the imperative."""
    if tense == "impératif présent":
        return f"{form} !"
    p = PRONOUNS[i]
    if p == "je" and form[0] in VOWELS:
        return "j'" + form
    return f"{p} {form}"


def sentence(inf, tense, i, form):
    """Sentence with a blank, e.g. "Demain, nous ___ une chanson. (chanter)"."""
    if tense == "impératif présent":
        return f"___ {COMPLEMENTS[inf]} ! ({inf}, {IMPERATIVE_PERSONS[i]})"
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
    agreement = tense in COMPOUND and VERBS[inf]["aux"] == "être"
    if agreement:  # masculine forms in the table, the feminine is explained after
        aux = VERBS["être"][COMPOUND[tense]]
        fs = [f"{aux[i]} {VERBS[inf]['participe']}{'s' if i >= 3 else ''}" for i in range(6)]
    parts = []
    for i in persons(tense):
        f, p = fs[i], pronouns[i]
        if tense == "impératif présent":
            parts.append(f)
        else:
            parts.append("j'" + f if p == "je" and f[0] in VOWELS else f"{p} {f}")
    text = f"{inf} {at(tense)} : " + ", ".join(parts) + "."
    if agreement:
        pp = VERBS[inf]["participe"]
        aux = VERBS["être"][COMPOUND[tense]]
        text += (f" Avec « être », le participe s'accorde avec le sujet : "
                 f"elle {aux[2]} {pp}e, elles {aux[5]} {pp}es.")
    return text


def slug(s):
    return (s.replace("ê", "e").replace("é", "e").replace("è", "e").replace(" ", "-"))


def complete(tense, prompt=None, unlock=None):
    prompt = prompt or f"Complète avec le verbe conjugué {at(tense)}."
    qt = {"id": f"sentence>form:{slug(tense)}", "given": "sentence", "find": "form",
          "mode": "single", "where": {"tense": [tense]}, "prompt": prompt}
    if unlock:
        qt["unlock"] = {"after": unlock, "mastery": 35}
    return qt


def qid(tense):
    return f"sentence>form:{slug(tense)}"


INFINITIVE = {"id": "conjugated>infinitive", "given": "conjugated", "find": "infinitive", "mode": "single",
              "prompt": "Quel est l'infinitif de ce verbe ?"}
GROUP = {"id": "conjugated>group", "given": "conjugated", "find": "verbGroup", "mode": "single",
         "prompt": "À quel groupe appartient ce verbe ?"}


def match(tense, unlock):
    return {"id": f"sentence<>form:{slug(tense)}", "given": "sentence", "find": "form", "mode": "match",
            "where": {"tense": [tense]}, "prompt": f"Associe chaque phrase au bon verbe ({tense}).",
            "unlock": {"after": unlock, "mastery": 35}}


def tense_question(unlock):
    return {"id": "conjugated>tense", "given": "conjugated", "find": "tense", "mode": "single",
            "prompt": "À quel temps est ce verbe ?", "unlock": {"after": unlock, "mastery": 35}}


def ce_question_types(tenses):
    present = qid("présent")
    qts = [complete("présent"), INFINITIVE]
    # Order of introduction: futur, then passé composé, then imparfait.
    order = ["futur", "passé composé", "imparfait"]
    for tense in sorted(tenses[1:], key=order.index):
        qts.append(complete(tense, unlock=[present]))
    qts.append(match("présent", [present]))
    # Recognising the tense comes once the first tenses have been practised.
    after = [qid(t) for t in tenses[:2] + (["passé composé"] if "passé composé" in tenses else [])]
    qts.append(tense_question(after))
    return qts


def cm1_question_types():
    return [
        complete("présent"), complete("futur"), complete("imparfait"), complete("passé composé"),
        INFINITIVE, GROUP,
        complete("passé simple", unlock=[qid("imparfait")]),
        match("passé simple", [qid("passé simple")]),
        tense_question([qid("passé simple"), qid("imparfait"), qid("passé composé")]),
    ]


def cm2_question_types():
    return [
        complete("futur"), complete("imparfait"), complete("passé composé"), complete("passé simple"),
        complete("impératif présent"), INFINITIVE, GROUP,
        complete("plus-que-parfait", unlock=[qid("imparfait"), qid("passé composé")]),
        complete("conditionnel présent", unlock=[qid("futur"), qid("imparfait")]),
        match("conditionnel présent", [qid("conditionnel présent")]),
        tense_question([qid("plus-que-parfait"), qid("conditionnel présent"), qid("passé simple")]),
    ]


LEVELS = {
    "ce1": {
        "verbs": CE_VERBS,
        "tenses": ["présent", "futur"],
        "description": "Présent et futur (CE1).",
        "questionTypes": lambda: ce_question_types(["présent", "futur"]),
    },
    "ce2": {
        "verbs": CE_VERBS,
        "tenses": ["présent", "futur", "imparfait", "passé composé"],
        "description": "Présent, futur, imparfait et passé composé (CE2).",
        "questionTypes": lambda: ce_question_types(["présent", "futur", "imparfait", "passé composé"]),
    },
    "cm1": {
        "verbs": CM_VERBS,
        "tenses": ["présent", "futur", "imparfait", "passé composé", "passé simple"],
        "description": "Présent, futur, imparfait, passé composé, passé simple et groupes des verbes (CM1).",
        "questionTypes": cm1_question_types,
        "verbGroup": True,
    },
    "cm2": {
        "verbs": CM_VERBS,
        "tenses": ["futur", "imparfait", "passé simple", "passé composé", "plus-que-parfait",
                   "conditionnel présent", "impératif présent"],
        "description": "Passé simple, plus-que-parfait, conditionnel et impératif présents (CM2).",
        "questionTypes": cm2_question_types,
        "verbGroup": True,
    },
}


def build(level):
    conf = LEVELS[level]
    items = []
    for inf in conf["verbs"]:
        for tense in conf["tenses"]:
            fs = forms(inf, tense)
            for i in persons(tense):
                form = fs[i]
                if form is None:
                    continue
                item = {
                    "id": f"{slug(inf)}-{slug(tense)}-{PERSONS[i]}",
                    "conjugated": with_pronoun(i, form, tense),
                    "sentence": sentence(inf, tense, i, form),
                    "form": form,
                    "infinitive": inf,
                    "tense": tense,
                    "table": f"{inf} {at(tense)}",
                    "reminder": reminder(inf, tense),
                }
                if conf.get("verbGroup") and VERBS[inf]["group"]:
                    item["verbGroup"] = VERBS[inf]["group"]
                items.append(item)

    attributes = {
        "conjugated": {"label": "Verbe conjugué", "type": "text", "role": "title"},
        "sentence": {"label": "Phrase", "type": "text"},
        "form": {"label": "Forme", "type": "text"},
        "infinitive": {"label": "Infinitif", "type": "text"},
        "tense": {"label": "Temps", "type": "text"},
        "table": {"label": "Conjugaison", "type": "text", "role": "group"},
        "reminder": {"label": "À retenir", "type": "text", "role": "info"},
    }
    if conf.get("verbGroup"):
        attributes["verbGroup"] = {"label": "Groupe du verbe", "type": "text"}
    dataset = {
        "id": f"conjugaison-{level}",
        "title": f"Conjugaison {level.upper()}",
        "description": conf["description"],
        "language": "fr",
        "itemLabel": "forme",
        "attributes": attributes,
        "questionTypes": conf["questionTypes"](),
        "items": items,
    }
    out = ROOT / "data" / f"conjugaison-{level}.fr.json"
    out.write_text(json.dumps(dataset, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(items)} items written to {out.relative_to(ROOT)}")


def main():
    for level in LEVELS:
        build(level)


if __name__ == "__main__":
    main()
