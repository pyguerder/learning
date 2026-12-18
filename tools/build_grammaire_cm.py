#!/usr/bin/env python3
"""Build the "Grammaire CM1" and "Grammaire CM2" (grammar, French primary school) datasets.

Notions (French cycle 3 curriculum):
  CM1 - grammatical homophones: ce/se, c'est/s'est, mes/mais, leur/leurs, then la/l'a/là, peu/peut/peux;
      - verb endings -é / -er / -ez / -ait;
      - subject-verb agreement (distant or inverted subject);
      - parts of speech, with adverbs, prepositions and coordinating conjunctions;
      - functions: subject, direct/indirect object, subject complement, adverbial;
      - sentence types.
  CM2 - grammatical homophones: quelle/qu'elle, ni/n'y, sans/s'en, dans/d'en;
      - futur / conditionnel at the 1st person (-rai / -rais);
      - past participle agreement with être;
      - functions (pronouns, inverted subject) and kinds of adverbials (time, place, manner, cause);
      - noun phrase expansions (adjective, noun complement, relative clause);
      - simple and complex sentences (juxtaposition, coordination, subordination).

Every option shown to the player is a real French word (or a grammatical category): never an
invented spelling. All content is written by hand below. Usage: python3 tools/build_grammaire_cm.py
"""

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---- Homophones: (pair, tip, [(sentence with ___, answer), ...])
HOMOPHONES_CM1 = [
    ("ce / se", "« se » est un pronom placé devant un verbe : on peut le remplacer par « me » "
                "(il se lave → je me lave). « ce » se place devant un nom (on peut dire « cette ») "
                "ou veut dire « cela » (ce que tu veux).", [
        ("Il ___ lave les mains.", "se"),
        ("Les chats ___ cachent sous le lit.", "se"),
        ("Elle ___ promène au parc.", "se"),
        ("Nous partirons quand il ___ réveillera.", "se"),
        ("J'adore ___ livre.", "ce"),
        ("Regarde ___ bateau !", "ce"),
        ("Tu as vu ___ film ?", "ce"),
        ("Dis-moi ___ que tu veux.", "ce"),
    ]),
    ("c'est / s'est", "« s'est » se place devant un participe passé : au pluriel, on dirait « se sont » "
                      "(il s'est levé → ils se sont levés). « c'est » veut dire « cela est » : "
                      "on peut dire « c'était ».", [
        ("Léo ___ levé tôt.", "s'est"),
        ("Le chat ___ caché.", "s'est"),
        ("Ma sœur ___ coupé le doigt.", "s'est"),
        ("Le vase ___ cassé.", "s'est"),
        ("Regarde, ___ mon cousin.", "c'est"),
        ("Je crois que ___ l'heure de partir.", "c'est"),
        ("Ce gâteau, ___ un délice !", "c'est"),
        ("Ouvre la porte, ___ ta grand-mère.", "c'est"),
    ]),
    ("mes / mais", "« mais » marque une opposition : on peut le remplacer par « pourtant ». "
                   "« mes » est un déterminant devant un nom au pluriel : au singulier, on dirait "
                   "« mon » ou « ma ».", [
        ("Je range ___ jouets.", "mes"),
        ("J'ai invité ___ amis.", "mes"),
        ("Où sont ___ chaussettes ?", "mes"),
        ("Je prête ___ crayons à Léo.", "mes"),
        ("Il fait beau, ___ il fait froid.", "mais"),
        ("J'aime le chocolat, ___ pas la vanille.", "mais"),
        ("Je cours vite, ___ Tom court plus vite.", "mais"),
        ("Elle voulait venir, ___ elle était malade.", "mais"),
    ]),
    ("leur / leurs", "Devant un verbe, « leur » est un pronom (= à eux, à elles) : il ne prend jamais de s. "
                     "Devant un nom, c'est un déterminant : « leur » si le nom est au singulier, "
                     "« leurs » s'il est au pluriel.", [
        ("Les enfants rangent ___ jouets.", "leurs"),
        ("Mes voisins promènent ___ chiens.", "leurs"),
        ("Les élèves ouvrent ___ cahiers.", "leurs"),
        ("Les oiseaux nourrissent ___ petits.", "leurs"),
        ("Je ___ donne du pain.", "leur"),
        ("La maîtresse ___ lit une histoire.", "leur"),
        ("Mes cousins ont vendu ___ maison.", "leur"),
        ("Les joueurs écoutent ___ entraîneur.", "leur"),
    ]),
]
# Homophones with three spellings (three choices).
HOMOPHONES_CM1_3 = [
    ("la / l'a / là", "« l'a » peut se remplacer par « l'avait ». « là » indique un lieu : on peut dire "
                      "« ici ». Sinon, on écrit « la » : devant un nom (la porte) ou devant un verbe "
                      "(je la vois).", [
        ("Ferme ___ porte.", "la"),
        ("Léa prend ___ balle.", "la"),
        ("Ma cousine ? Je ___ vois tous les jours.", "la"),
        ("Le ballon, Tom ___ lancé.", "l'a"),
        ("Mon livre ? Léa ___ emprunté.", "l'a"),
        ("Le gâteau, Papa ___ coupé en huit.", "l'a"),
        ("Pose ton sac ___.", "là"),
        ("Reste ___, je reviens.", "là"),
        ("Je suis ___ !", "là"),
    ]),
    ("peu / peut / peux", "« peut » et « peux » viennent du verbe pouvoir : on peut les remplacer par "
                          "« pouvait ». On écrit je peux, tu peux, il peut. « peu » veut dire "
                          "« pas beaucoup ».", [
        ("Il ___ venir demain.", "peut"),
        ("Léa ___ nager longtemps.", "peut"),
        ("On ___ jouer dehors.", "peut"),
        ("Est-ce que je ___ sortir ?", "peux"),
        ("Tu ___ m'aider ?", "peux"),
        ("Je ___ porter ce sac.", "peux"),
        ("Ce chien mange très ___.", "peu"),
        ("Il reste un ___ de soupe.", "peu"),
        ("J'ai ___ dormi cette nuit.", "peu"),
    ]),
]
HOMOPHONES_CM2 = [
    ("quelle / qu'elle", "« qu'elle » peut se remplacer par « qu'il » (que + elle). « quelle » se place "
                         "devant un nom et s'accorde avec lui : quel jour, quelle heure, quels livres.", [
        ("Je ne sais pas ___ heure il est.", "quelle"),
        ("Dis-moi ___ couleur tu préfères.", "quelle"),
        ("Je me demande ___ route il faut prendre.", "quelle"),
        ("Sais-tu ___ est la capitale de l'Italie ?", "quelle"),
        ("Je crois ___ est malade.", "qu'elle"),
        ("Il faut ___ se dépêche.", "qu'elle"),
        ("Maman dit ___ arrivera tard.", "qu'elle"),
        ("C'est le plus beau dessin ___ a fait.", "qu'elle"),
    ]),
    ("ni / n'y", "« n'y » peut se remplacer par « ne … pas là » : je n'y vais pas = je ne vais pas là-bas. "
                 "« ni » relie deux mots dans une phrase négative : ni l'un ni l'autre.", [
        ("Il ne mange ni viande ___ poisson.", "ni"),
        ("Je ne veux ___ thé ni café.", "ni"),
        ("Elle n'a ni frère ___ sœur.", "ni"),
        ("Ce n'est ni rouge ___ bleu.", "ni"),
        ("La piscine ? Je ___ vais jamais.", "n'y"),
        ("Il ___ a plus de pain.", "n'y"),
        ("Ce jardin ? Nous ___ jouons plus.", "n'y"),
        ("Tu ___ penses pas !", "n'y"),
    ]),
    ("sans / s'en", "« s'en » se place devant un verbe : on peut le remplacer par « m'en » "
                    "(il s'en va → je m'en vais). « sans » est le contraire de « avec ».", [
        ("Il est parti ___ son manteau.", "sans"),
        ("Je bois mon thé ___ sucre.", "sans"),
        ("Elle marche ___ faire de bruit.", "sans"),
        ("Nous sommes sortis ___ parapluie.", "sans"),
        ("Le chat ___ va.", "s'en"),
        ("Il ___ souviendra longtemps.", "s'en"),
        ("Elle ___ moque.", "s'en"),
        ("Le voleur ___ est allé.", "s'en"),
    ]),
    ("dans / d'en", "« d'en » est formé de « de » et « en » : on peut dire « de ça » (j'ai envie d'en "
                    "manger = j'ai envie de manger de ça). « dans » indique un lieu ou un moment : "
                    "dans la boîte, dans une heure.", [
        ("Le jouet est ___ la boîte.", "dans"),
        ("Nous partons ___ une heure.", "dans"),
        ("Les poissons nagent ___ l'aquarium.", "dans"),
        ("Il y a du sable ___ ma chaussure.", "dans"),
        ("Ce gâteau a l'air bon : j'ai envie ___ manger.", "d'en"),
        ("Ce film ? Il est temps ___ parler.", "d'en"),
        ("Des bonbons ? Il vient ___ acheter.", "d'en"),
        ("Des cerises ? Je viens ___ cueillir.", "d'en"),
    ]),
]

# ---- Groups of sentences where the same word takes several forms: notion -> (tip, [(sentence, form)]).
# Each notion is its own group, so the wrong options are the other forms of the same word.
ENDINGS_TIP = ("Remplace par un verbe comme « vendre » : si tu peux dire « vendu », écris -é (participe "
               "passé) ; si tu peux dire « vendre », écris -er (infinitif) ; avec « vous », écris -ez ; "
               "si tu peux dire « vendait », écris -ait (imparfait).")
ENDINGS = {  # -é / -er / -ez / -ait (CM1)
    "manger": [("Léa a ___ une pomme.", "mangé"), ("Je vais ___ une pomme.", "manger"),
               ("Vous ___ une pomme.", "mangez"), ("Autrefois, Léa ___ une pomme chaque jour.", "mangeait")],
    "jouer": [("Nous avons ___ au ballon.", "joué"), ("Il aime ___ au ballon.", "jouer"),
              ("Ce soir, vous ___ au ballon.", "jouez"), ("Quand il était petit, Tom ___ au ballon.", "jouait")],
    "chanter": [("Elle a ___ une chanson.", "chanté"), ("Tu dois ___ plus fort.", "chanter"),
                ("Vous ___ très bien.", "chantez"), ("Chaque soir, ma sœur ___ sous la douche.", "chantait")],
    "regarder": [("J'ai ___ un film.", "regardé"), ("Il faut ___ des deux côtés avant de traverser.", "regarder"),
                 ("Vous ___ les étoiles.", "regardez"), ("Chaque soir, Papi ___ les étoiles.", "regardait")],
    "trouver": [("Tom a ___ un trésor.", "trouvé"), ("Je veux ___ la sortie.", "trouver"),
                ("Vous ___ toujours la bonne réponse.", "trouvez"),
                ("Autrefois, on ___ des loups dans cette forêt.", "trouvait")],
}

SUBJECT_VERB_TIP = ("Le verbe s'accorde avec son sujet, même quand le sujet est loin du verbe ou placé "
                    "après lui. Pour trouver le sujet, pose la question « Qui est-ce qui ? » devant le verbe.")
SUBJECT_VERB = {  # (CM1)
    "aboyer": [("Le chien des voisins ___ toute la nuit.", "aboie"),
               ("Les chiens de mon voisin ___ toute la nuit.", "aboient")],
    "jouer": [("Les enfants de ma tante ___ dans le jardin.", "jouent"),
              ("La fille de mes voisins ___ dans le jardin.", "joue")],
    "courir": [("Dans la cour ___ les élèves.", "courent"), ("Dans la cour ___ un petit garçon.", "court")],
    "arriver": [("Bientôt ___ les vacances.", "arrivent"), ("Bientôt ___ l'été.", "arrive")],
    "chanter": [("Les oiseaux, le matin, ___ dans les arbres.", "chantent"),
                ("Le merle, le matin, ___ dans les arbres.", "chante")],
    "briller": [("Les étoiles que tu regardes ___ très fort.", "brillent"),
                ("L'étoile que tu regardes ___ très fort.", "brille")],
    "partir": [("Mon frère et ma sœur ___ en vacances.", "partent"),
               ("Mon frère ___ en vacances avec ses amis.", "part")],
    "manger": [("La souris, les chats la ___.", "mangent"), ("La souris, le chat la ___.", "mange")],
}

FUTURE_CONDITIONAL_TIP = ("Au futur, la 1re personne finit par -rai : demain, je chanterai. Au conditionnel, "
                          "elle finit par -rais : si je pouvais, je chanterais. Astuce : remplace « je » par "
                          "« nous » : nous chanterons (futur), nous chanterions (conditionnel).")
FUTURE_CONDITIONAL = {  # (CM2)
    "aller": [("Demain, j'___ à la piscine.", "irai"), ("Si j'avais le temps, j'___ à la piscine.", "irais")],
    "chanter": [("Ce soir, je ___ une chanson.", "chanterai"),
                ("Si je connaissais la musique, je ___ une chanson.", "chanterais")],
    "venir": [("Je ___ te voir samedi prochain.", "viendrai"),
              ("Si tu m'invitais, je ___ te voir.", "viendrais")],
    "faire": [("Dimanche, je ___ un gâteau.", "ferai"), ("Si j'avais des œufs, je ___ un gâteau.", "ferais")],
    "être": [("Dans dix ans, je ___ grand.", "serai"), ("Si j'étais un oiseau, je ___ libre.", "serais")],
    "partir": [("L'été prochain, je ___ à la montagne.", "partirai"),
               ("Si c'était possible, je ___ à la montagne.", "partirais")],
}

PARTICIPLE_TIP = ("Avec l'auxiliaire « être », le participe passé s'accorde avec le sujet : on ajoute -e "
                  "au féminin et -s au pluriel.")
PARTICIPLES = {  # past participle agreement with être (CM2)
    "partir": [("Mon père est ___ tôt.", "parti"), ("Ma mère est ___ tôt.", "partie"),
               ("Mes oncles sont ___ en train.", "partis"), ("Mes tantes sont ___ en train.", "parties")],
    "arriver": [("Le facteur est ___.", "arrivé"), ("Ma sœur est ___ hier.", "arrivée"),
                ("Les invités sont ___.", "arrivés"), ("Les filles sont ___ en retard.", "arrivées")],
    "tomber": [("Le vase est ___.", "tombé"), ("La pluie est ___ toute la nuit.", "tombée"),
               ("Les garçons sont ___ dans la boue.", "tombés"), ("Les feuilles sont ___.", "tombées")],
    "venir": [("Mon cousin est ___ me voir.", "venu"), ("Ma cousine est ___ me voir.", "venue"),
              ("Mes amis sont ___ à mon anniversaire.", "venus"),
              ("Mes amies sont ___ à mon anniversaire.", "venues")],
    "rester": [("Le chien est ___ à la maison.", "resté"), ("Léa est ___ à la maison.", "restée"),
               ("Les garçons sont ___ dans la cour.", "restés"), ("Les filles sont ___ dans la cour.", "restées")],
}

# ---- Words or groups of words in a sentence, and their category.
NATURE_TIPS = {
    "nom": "Le nom désigne une personne, un animal, une chose ou une idée. On peut mettre « le », « la » ou "
           "« un » devant.",
    "verbe": "Le verbe change avec le temps (hier, aujourd'hui, demain) et s'accorde avec son sujet.",
    "adjectif": "L'adjectif précise le nom (couleur, taille, qualité…) et s'accorde avec lui.",
    "déterminant": "Le déterminant se place devant le nom : articles (le, un, des), possessifs (mon, ses), "
                   "démonstratifs (ce, cette), numéraux (deux, trois)…",
    "pronom": "Le pronom remplace un nom ou un groupe nominal : il, elle, nous, le, la, lui, leur…",
    "adverbe": "L'adverbe est un mot invariable qui précise un verbe, un adjectif ou un autre adverbe : "
               "vite, très, souvent, hier, bien, lentement…",
    "préposition": "La préposition est un mot invariable qui introduit un complément : à, de, dans, sur, "
                   "sous, avec, pour, sans, chez…",
    "conjonction de coordination": "La conjonction de coordination relie deux mots, deux groupes ou deux "
                                   "propositions : mais, ou, et, donc, or, ni, car.",
}
NATURE_SENTENCES = [  # (CM1)
    ("Le chat dort souvent sur le canapé.",
     {"chat": "nom", "dort": "verbe", "souvent": "adverbe", "sur": "préposition", "canapé": "nom"}),
    ("Léa court très vite dans le jardin.",
     {"court": "verbe", "très": "adverbe", "vite": "adverbe", "dans": "préposition", "jardin": "nom"}),
    ("J'aime les pommes mais je préfère les poires.",
     {"pommes": "nom", "mais": "conjonction de coordination", "je": "pronom", "préfère": "verbe"}),
    ("Mon frère et ma sœur partent demain.",
     {"Mon": "déterminant", "et": "conjonction de coordination", "partent": "verbe", "demain": "adverbe"}),
    ("Il pleut, donc nous restons à la maison.",
     {"donc": "conjonction de coordination", "nous": "pronom", "restons": "verbe", "à": "préposition",
      "maison": "nom"}),
    ("Elle range ses livres avec soin.",
     {"Elle": "pronom", "range": "verbe", "ses": "déterminant", "avec": "préposition", "soin": "nom"}),
    ("Ces deux petits chats jouent ensemble.",
     {"Ces": "déterminant", "deux": "déterminant", "petits": "adjectif", "jouent": "verbe",
      "ensemble": "adverbe"}),
    ("Tu veux du thé ou du chocolat chaud ?",
     {"Tu": "pronom", "veux": "verbe", "ou": "conjonction de coordination", "chaud": "adjectif"}),
    ("Nous partons sans notre chien.",
     {"partons": "verbe", "sans": "préposition", "notre": "déterminant", "chien": "nom"}),
    ("Le vieux pêcheur parle lentement.",
     {"vieux": "adjectif", "pêcheur": "nom", "parle": "verbe", "lentement": "adverbe"}),
    ("Je lui donne un bonbon car il est sage.",
     {"lui": "pronom", "donne": "verbe", "bonbon": "nom", "car": "conjonction de coordination",
      "sage": "adjectif"}),
    ("Cette rivière est profonde.",
     {"Cette": "déterminant", "rivière": "nom", "profonde": "adjectif"}),
    ("Les enfants jouent chez leur cousine.",
     {"enfants": "nom", "chez": "préposition", "leur": "déterminant", "cousine": "nom"}),
    ("Hier, Paul a bien travaillé.",
     {"Hier": "adverbe", "Paul": "nom", "bien": "adverbe"}),
]

FUNCTION_TIPS = {
    "sujet": "Le sujet indique qui fait l'action ou de qui on parle. On le trouve avec « C'est … qui » : "
             "c'est le chat qui dort. Il peut être placé après le verbe.",
    "COD": "Le complément d'objet direct (COD) complète le verbe sans préposition. On le trouve en posant "
           "la question « qui ? » ou « quoi ? » après le verbe : le chat attrape quoi ? la souris.",
    "COI": "Le complément d'objet indirect (COI) complète le verbe avec une préposition (à, de) : "
           "parler à quelqu'un, se souvenir de quelque chose. Les pronoms lui, leur sont aussi des COI.",
    "attribut du sujet": "L'attribut du sujet donne une information sur le sujet, après un verbe d'état : "
                         "être, paraître, sembler, devenir, rester… (Léa est contente.)",
    "complément circonstanciel": "Le complément circonstanciel précise où, quand, comment ou pourquoi se passe "
                                 "l'action. On peut souvent le déplacer ou le supprimer.",
}
FUNCTION_SENTENCES_CM1 = [
    ("Le chat attrape la souris.", {"Le chat": "sujet", "la souris": "COD"}),
    ("Ma grand-mère prépare une tarte dans la cuisine.",
     {"Ma grand-mère": "sujet", "une tarte": "COD", "dans la cuisine": "complément circonstanciel"}),
    ("Le soir, Tom téléphone à son ami.",
     {"Le soir": "complément circonstanciel", "Tom": "sujet", "à son ami": "COI"}),
    ("Cette histoire est très drôle.", {"Cette histoire": "sujet", "très drôle": "attribut du sujet"}),
    ("Les élèves parlent de leurs vacances.", {"Les élèves": "sujet", "de leurs vacances": "COI"}),
    ("Mon frère deviendra pilote.", {"Mon frère": "sujet", "pilote": "attribut du sujet"}),
    ("Léa range ses affaires avec soin.",
     {"Léa": "sujet", "ses affaires": "COD", "avec soin": "complément circonstanciel"}),
    ("Le ciel semble gris.", {"Le ciel": "sujet", "gris": "attribut du sujet"}),
    ("Paul obéit à ses parents.", {"Paul": "sujet", "à ses parents": "COI"}),
    ("Demain, nous visiterons un musée.",
     {"Demain": "complément circonstanciel", "nous": "sujet", "un musée": "COD"}),
    ("Les fleurs restent fraîches.", {"Les fleurs": "sujet", "fraîches": "attribut du sujet"}),
    ("Le facteur apporte une lettre.", {"Le facteur": "sujet", "une lettre": "COD"}),
    ("Je pense à mon chien.", {"à mon chien": "COI"}),
]
FUNCTION_SENTENCES_CM2 = [
    ("Je la regarde.", {"Je": "sujet", "la": "COD"}),
    ("Le facteur lui donne une lettre.", {"lui": "COI", "une lettre": "COD"}),
    ("Dans le ciel volent des oiseaux.", {"Dans le ciel": "complément circonstanciel", "des oiseaux": "sujet"}),
    ("Ce problème paraît difficile.", {"Ce problème": "sujet", "difficile": "attribut du sujet"}),
    ("Chaque soir, mes parents me racontent une histoire.",
     {"Chaque soir": "complément circonstanciel", "mes parents": "sujet", "me": "COI", "une histoire": "COD"}),
    ("Les élèves de la classe sont devenus des amis.",
     {"Les élèves de la classe": "sujet", "des amis": "attribut du sujet"}),
    ("Nous nous souvenons de cette journée.", {"de cette journée": "COI"}),
    ("Les pommes, je les cueille en automne.",
     {"je": "sujet", "les": "COD", "en automne": "complément circonstanciel"}),
    ("Où se cache le chat ?", {"le chat": "sujet"}),
    ("Ma tante habite à Lyon depuis dix ans.", {"Ma tante": "sujet", "depuis dix ans": "complément circonstanciel"}),
    ("Le gâteau que tu as fait est délicieux.", {"Le gâteau que tu as fait": "sujet", "délicieux": "attribut du sujet"}),
    ("Je leur ai écrit une carte.", {"leur": "COI", "une carte": "COD"}),
]

CIRCUMSTANCE_TIPS = {
    "de temps": "Le complément circonstanciel de temps répond à la question « quand ? » : hier, le soir, "
                "pendant les vacances…",
    "de lieu": "Le complément circonstanciel de lieu répond à la question « où ? » : dans le jardin, sous la table…",
    "de manière": "Le complément circonstanciel de manière répond à la question « comment ? » : lentement, "
                  "avec soin, avec joie…",
    "de cause": "Le complément circonstanciel de cause répond à la question « pourquoi ? » : à cause de la pluie, "
                "grâce à son travail, de peur…",
}
CIRCUMSTANCE_SENTENCES = [  # (CM2)
    ("Le chat dort sous la table.", {"sous la table": "de lieu"}),
    ("Léa chante avec joie.", {"avec joie": "de manière"}),
    ("Pendant les vacances, nous lisons beaucoup.", {"Pendant les vacances": "de temps"}),
    ("Dans le jardin, les enfants jouent calmement.", {"Dans le jardin": "de lieu", "calmement": "de manière"}),
    ("Le match est annulé à cause de la pluie.", {"à cause de la pluie": "de cause"}),
    ("Le soir, je lis dans mon lit.", {"Le soir": "de temps", "dans mon lit": "de lieu"}),
    ("Elle a réussi grâce à son travail.", {"grâce à son travail": "de cause"}),
    ("Tom range sa chambre avec soin.", {"avec soin": "de manière"}),
    ("En hiver, les ours dorment dans leur tanière.", {"En hiver": "de temps", "dans leur tanière": "de lieu"}),
    ("Le petit garçon tremble de peur.", {"de peur": "de cause"}),
    ("Les oiseaux chantent au lever du soleil.", {"au lever du soleil": "de temps"}),
    ("Le vieil homme marche lentement.", {"lentement": "de manière"}),
    ("Par peur du noir, Léo laisse la lumière allumée.", {"Par peur du noir": "de cause"}),
]

EXPANSION_TIPS = {
    "adjectif épithète": "L'adjectif épithète est placé juste avant ou juste après le nom, sans verbe : "
                         "un pull rouge, une belle journée.",
    "complément du nom": "Le complément du nom est relié au nom par une préposition (de, à, en…) : "
                         "un pull de laine, une boîte à outils.",
    "proposition relative": "La proposition relative commence par un pronom relatif (qui, que, dont, où) "
                            "et contient un verbe conjugué : le livre que tu m'as offert.",
}
EXPANSION_SENTENCES = [  # (CM2)
    ("Elle porte un pull de laine.", {"de laine": "complément du nom"}),
    ("Elle porte un pull rouge.", {"rouge": "adjectif épithète"}),
    ("J'ai lu le livre que tu m'as offert.", {"que tu m'as offert": "proposition relative"}),
    ("La maison de mes grands-parents est grande.", {"de mes grands-parents": "complément du nom"}),
    ("Un énorme chien aboie.", {"énorme": "adjectif épithète"}),
    ("Le garçon qui court est mon frère.", {"qui court": "proposition relative"}),
    ("Je bois un verre d'eau fraîche.", {"d'eau fraîche": "complément du nom", "fraîche": "adjectif épithète"}),
    ("Papa cherche sa boîte à outils.", {"à outils": "complément du nom"}),
    ("Les fleurs que nous avons cueillies sentent bon.", {"que nous avons cueillies": "proposition relative"}),
    ("C'est une belle journée d'été.", {"belle": "adjectif épithète", "d'été": "complément du nom"}),
    ("Le chat dont je t'ai parlé est noir.", {"dont je t'ai parlé": "proposition relative"}),
    ("Une petite fille blonde joue.", {"petite": "adjectif épithète", "blonde": "adjectif épithète"}),
    ("La ville où j'habite est au bord de la mer.", {"où j'habite": "proposition relative"}),
]

# ---- Whole sentences and their category: category -> (tip, [sentences]).
SENTENCE_TYPES = {  # (CM1)
    "déclarative": ("La phrase déclarative donne une information. Elle se termine par un point.", [
        "Le train part à huit heures.", "Il ne pleut pas aujourd'hui.", "Mon chat s'appelle Moustache.",
        "Nous irons à la mer cet été.", "Léa n'aime pas les épinards."]),
    "interrogative": ("La phrase interrogative pose une question. Elle se termine par un point "
                      "d'interrogation.", [
        "Où as-tu mis tes clés ?", "Est-ce que tu viens avec nous ?", "Quelle heure est-il ?",
        "Pourquoi le ciel est-il bleu ?", "Tu as faim ?"]),
    "impérative": ("La phrase impérative (on dit aussi injonctive) donne un ordre ou un conseil. Son verbe "
                   "est souvent à l'impératif, sans sujet.", [
        "Ferme la porte, s'il te plaît.", "Ne cours pas dans le couloir.", "Rangez vos cahiers.",
        "Prenons le bus.", "Mets ton manteau."]),
    "exclamative": ("La phrase exclamative exprime un sentiment (joie, surprise, colère…). Elle se termine "
                    "par un point d'exclamation.", [
        "Quel beau château !", "Comme tu as grandi !", "Que cette tarte est bonne !",
        "Quelle surprise !", "Qu'il fait chaud aujourd'hui !"]),
}
SENTENCE_STRUCTURES = {  # (CM2)
    "phrase simple": ("Une phrase simple ne contient qu'un seul verbe conjugué (une seule proposition). "
                      "Un verbe à l'infinitif ne compte pas.", [
        "Le chat dort sur le canapé.", "Chaque matin, Léa prend le bus pour aller à l'école.",
        "Les enfants jouent dans la cour.", "Après le repas, nous ferons une promenade.",
        "Mon frère aime lire des bandes dessinées."]),
    "propositions juxtaposées": ("Les propositions juxtaposées sont séparées par une virgule, un point-virgule "
                                 "ou deux-points, sans mot de liaison.", [
        "Le soleil brille, les oiseaux chantent.", "Il pleut ; nous restons à la maison.",
        "Tom court, il saute, il rit.", "La cloche sonne, les élèves rentrent en classe.",
        "Je suis fatigué : j'ai trop couru."]),
    "propositions coordonnées": ("Les propositions coordonnées sont reliées par une conjonction de coordination "
                                 "(mais, ou, et, donc, or, ni, car).", [
        "Il pleut, donc nous restons à la maison.", "J'ai froid mais je ne mets pas de manteau.",
        "Léa lit et son frère dessine.", "Tu viens avec nous ou tu restes ici ?",
        "Je me dépêche car le bus va partir."]),
    "proposition subordonnée": ("Une proposition subordonnée dépend de la proposition principale. Elle "
                                "commence par un mot subordonnant : qui, que, dont, où, quand, si, parce que…", [
        "Je mange quand j'ai faim.", "Le livre que tu m'as prêté est passionnant.",
        "Nous sortirons s'il fait beau.", "Je pense que tu as raison.", "La maison où j'habite est ancienne."]),
}


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def occurrences(sentence, words):
    """Number of times a word or group of words occurs in the sentence, as whole words."""
    return len(re.findall(r"(?<![\w'])" + re.escape(words) + r"(?![\w'])", sentence))


class Builder:
    def __init__(self):
        self.items = []
        self.ids = set()

    def add(self, item):
        assert item["id"] not in self.ids, item["id"]
        self.ids.add(item["id"])
        self.items.append(item)

    def homophones(self, groups):
        for pair, tip, sentences in groups:
            for k, (sentence, answer) in enumerate(sentences, 1):
                assert sentence.count("___") == 1, sentence
                self.add({"id": f"homophone-{slug(pair)}-{k}", "title": sentence.replace("___", answer),
                          "sentence": sentence, "answer": answer, "notion": pair, "reminder": tip})
        return [p for p, _, _ in groups]

    def forms(self, prefix, label, tip, table):
        """Sentences where the same word takes several forms; the infinitive is shown after the sentence."""
        notions = []
        for word, sentences in table.items():
            assert len({f for _, f in sentences}) == len(sentences), word
            notion = f"{label} ({word})"
            notions.append(notion)
            for k, (sentence, form) in enumerate(sentences, 1):
                assert sentence.count("___") == 1, sentence
                self.add({"id": f"{prefix}-{slug(word)}-{k}", "title": sentence.replace("___", form), "sentence": f"{sentence} ({word})",
                          "answer": form, "notion": notion, "reminder": tip})
        return notions

    def words(self, prefix, attr, notion, tips, sentences):
        """Words or groups of words in a sentence, and their category (nature, function…)."""
        for k, (sentence, words) in enumerate(sentences, 1):
            for word, value in words.items():
                assert occurrences(sentence, word) == 1, (sentence, word)
                self.add({"id": f"{prefix}-{k}-{slug(word)}", "title": f"{sentence} — « {word} » : {value}",
                          "word": f"« {word} » dans : {sentence}", attr: value, "notion": notion,
                          "reminder": tips[value]})

    def sentences(self, prefix, attr, notion, table):
        for value, (tip, sentences) in table.items():
            for k, sentence in enumerate(sentences, 1):
                self.add({"id": f"{prefix}-{slug(value)}-{k}", "title": f"{sentence} — {value}",
                          "phrase": sentence, attr: value, "notion": notion, "reminder": tip})


ATTRIBUTES = {
    "title": {"label": "Exemple", "type": "text", "role": "title"},
    "sentence": {"label": "Phrase", "type": "text"},
    "answer": {"label": "Réponse", "type": "text"},
    "word": {"label": "Mot ou groupe de mots", "type": "text"},
    "phrase": {"label": "Phrase", "type": "text"},
}


def cm1():
    b = Builder()
    pairs = b.homophones(HOMOPHONES_CM1)
    triples = b.homophones(HOMOPHONES_CM1_3)
    endings = b.forms("terminaison", "-é, -er, -ez ou -ait", ENDINGS_TIP, ENDINGS)
    agreement = b.forms("accord-sujet-verbe", "accord sujet-verbe", SUBJECT_VERB_TIP, SUBJECT_VERB)
    b.words("nature", "nature", "nature des mots", NATURE_TIPS, NATURE_SENTENCES)
    b.words("fonction", "function", "fonctions", FUNCTION_TIPS, FUNCTION_SENTENCES_CM1)
    b.sentences("type", "sentenceType", "types de phrases", SENTENCE_TYPES)
    question_types = [
        {"id": "homophones-cm1", "given": "sentence", "find": "answer", "mode": "single", "choices": 2,
         "where": {"notion": pairs}, "prompt": "Choisis le mot qui convient."},
        {"id": "terminaisons", "given": "sentence", "find": "answer", "mode": "single", "choices": 4,
         "where": {"notion": endings}, "prompt": "Choisis la bonne terminaison."},
        {"id": "accord-sujet-verbe", "given": "sentence", "find": "answer", "mode": "single", "choices": 2,
         "where": {"notion": agreement}, "prompt": "Accorde le verbe avec son sujet (présent)."},
        {"id": "nature", "given": "word", "find": "nature", "mode": "single",
         "prompt": "Quelle est la nature de ce mot ?"},
        {"id": "type-de-phrase", "given": "phrase", "find": "sentenceType", "mode": "single",
         "prompt": "Quel est le type de cette phrase ?"},
        {"id": "homophones-cm1-3", "given": "sentence", "find": "answer", "mode": "single", "choices": 3,
         "where": {"notion": triples}, "prompt": "Choisis le mot qui convient.",
         "unlock": {"after": ["homophones-cm1"], "mastery": 35}},
        {"id": "fonction", "given": "word", "find": "function", "mode": "single",
         "prompt": "Quelle est la fonction de ce groupe de mots ?",
         "unlock": {"after": ["nature"], "mastery": 35}},
    ]
    attributes = {**ATTRIBUTES,
                  "nature": {"label": "Nature", "type": "text"},
                  "function": {"label": "Fonction", "type": "text"},
                  "sentenceType": {"label": "Type de phrase", "type": "text"}}
    return b.items, question_types, attributes, \
        "Homophones, terminaisons, accord sujet-verbe, nature, fonctions et types de phrases (CM1)."


def cm2():
    b = Builder()
    pairs = b.homophones(HOMOPHONES_CM2)
    fut_cond = b.forms("futur-conditionnel", "futur ou conditionnel", FUTURE_CONDITIONAL_TIP, FUTURE_CONDITIONAL)
    participles = b.forms("participe", "accord du participe passé", PARTICIPLE_TIP, PARTICIPLES)
    b.words("fonction", "function", "fonctions", FUNCTION_TIPS, FUNCTION_SENTENCES_CM2)
    b.words("cc", "circumstance", "compléments circonstanciels", CIRCUMSTANCE_TIPS, CIRCUMSTANCE_SENTENCES)
    b.words("expansion", "expansion", "expansions du nom", EXPANSION_TIPS, EXPANSION_SENTENCES)
    b.sentences("structure", "structure", "phrase simple ou complexe", SENTENCE_STRUCTURES)
    question_types = [
        {"id": "homophones-cm2", "given": "sentence", "find": "answer", "mode": "single", "choices": 2,
         "where": {"notion": pairs}, "prompt": "Choisis le mot qui convient."},
        {"id": "futur-conditionnel", "given": "sentence", "find": "answer", "mode": "single", "choices": 2,
         "where": {"notion": fut_cond}, "prompt": "Futur ou conditionnel ? Choisis la bonne forme."},
        {"id": "accord-participe", "given": "sentence", "find": "answer", "mode": "single", "choices": 4,
         "where": {"notion": participles}, "prompt": "Accorde le participe passé."},
        {"id": "fonction", "given": "word", "find": "function", "mode": "single",
         "prompt": "Quelle est la fonction de ce groupe de mots ?"},
        {"id": "expansion", "given": "word", "find": "expansion", "mode": "single",
         "prompt": "Qu'est-ce qui complète le nom ?"},
        {"id": "structure", "given": "phrase", "find": "structure", "mode": "single",
         "prompt": "Comment cette phrase est-elle construite ?"},
        {"id": "complement-circonstanciel", "given": "word", "find": "circumstance", "mode": "single",
         "prompt": "De quel complément circonstanciel s'agit-il ?",
         "unlock": {"after": ["fonction"], "mastery": 35}},
    ]
    attributes = {**ATTRIBUTES,
                  "function": {"label": "Fonction", "type": "text"},
                  "circumstance": {"label": "Complément circonstanciel", "type": "text"},
                  "expansion": {"label": "Expansion du nom", "type": "text"},
                  "structure": {"label": "Construction de la phrase", "type": "text"}}
    return b.items, question_types, attributes, \
        "Homophones, futur ou conditionnel, participe passé, fonctions, expansions du nom et phrase complexe (CM2)."


def main():
    for level, make in (("cm1", cm1), ("cm2", cm2)):
        items, question_types, attributes, description = make()
        attributes["notion"] = {"label": "Notion", "type": "text", "role": "group"}
        attributes["reminder"] = {"label": "À retenir", "type": "text", "role": "info"}
        dataset = {
            "id": f"grammaire-{level}",
            "title": f"Grammaire {level.upper()}",
            "description": description,
            "language": "fr",
            "itemLabel": "exercice",
            "attributes": attributes,
            "questionTypes": question_types,
            "items": items,
        }
        out = ROOT / "data" / f"grammaire-{level}.fr.json"
        out.write_text(json.dumps(dataset, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{len(items)} items written to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
