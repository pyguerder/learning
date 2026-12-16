#!/usr/bin/env python3
"""Build the "Biologie marine" (marine biology, diving course) dataset: data/biologie-marine.fr.json.

The dataset mixes three kinds of cards in a single item list, told apart by the `kind` attribute:
  - "Groupe"      : the 15 large groups of the course (name, recognition criterion, diving sign);
  - "Sous-groupe" : e.g. bivalves, pinnipeds, each belonging to a group;
  - "Espèce"      : species (or vernacular pseudo-species), with a photo, belonging to a
                    sub-group (or directly to a group).
Each question type is restricted to one kind with `where`, so its options (and distractors)
are all of the same kind.

The group of every card is stored in `group` (role "group"): a group card belongs to itself,
which lets the card screen's group filter show a group with its sub-groups and species.
Species also get a copy of their group's sign, for the "which sign for this photo?" question.

Species photos come from Wikidata (P18) or a hand-picked Commons file; no image is copied
into the repository. Sign images are local files in data/images/signes/<slug>.<ext>
(credits in SIGN_CREDITS); a group without a sign file simply gets no sign questions.

Usage: python3 tools/build_biologie_marine.py
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wikimedia as wm  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT_JSON = ROOT / "data" / "biologie-marine.fr.json"
SIGN_DIR = ROOT / "data" / "images" / "signes"
SIGN_EXTS = (".svg", ".webp", ".jpg", ".png")
THUMB_WIDTH = 500

KIND_GROUP, KIND_SUBGROUP, KIND_SPECIES = "Groupe", "Sous-groupe", "Espèce"

# (name, alias, recognition criterion, how to make the sign). Validated with the author.
GROUPS = [
    ("Bryozoaires", None,
     "Lophophore rétractile ; colonie de minuscules logettes",
     "Les doigts d'une main posés en travers de ceux de l'autre, comme un grillage. "
     "Autre signe : l'auriculaire qui se plie, car c'est fragile."),
    ("Crustacés", None,
     "Carapace qui mue ; pattes articulées",
     "Une pince avec le pouce et l'index, qui s'écartent et se resserrent."),
    ("Échinodermes", None,
     "Symétrie d'ordre 5 ; système aquifère",
     "Une étoile : la main tendue vers le bas, les cinq doigts bien écartés."),
    ("Tuniciers", "Urochordés",
     "Tunique épaisse ; 2 siphons qui se ferment au toucher",
     "Le poing fermé, pouce et auriculaire tendus : les deux siphons."),
    ("Poissons cartilagineux", None,
     "Nageoires non repliables ; fentes branchiales visibles",
     "Le signe « poisson » (main verticale, pouce en haut, qui ondule), puis la main verticale sur le front : l'aileron."),
    ("Poissons osseux", None,
     "Nageoires repliables en éventail ; ouïes sous un opercule",
     "La main verticale, pouce en haut, qui ondule vers l'avant comme un poisson."),
    ("Végétaux", None,
     "Photosynthèse ; absents en profondeur faute de lumière",
     "L'index et le majeur levés en V."),
    ("Mammifères", None,
     "Respirent de l'air ; sang chaud ; allaitent leurs petits",
     "La main à plat, paume vers le bas, qui ondule de haut en bas comme la queue d'un dauphin."),
    ("Chéloniens", "Tortues",
     "Carapace soudée au squelette ; bec corné sans dents",
     "Une main à plat sur le dos de l'autre (la carapace), les deux pouces qui tournent (les pattes)."),
    ("Spongiaires", "Éponges",
     "Pores et oscules qui ne se ferment pas au toucher",
     "Une main à plat ; le poing de l'autre main frotte le dessus, comme quand on se lave avec une éponge."),
    ("Cnidaires", None,
     "Cellules urticantes ; bouche unique entourée de tentacules",
     "L'index pointé vers le bas qui pique la paume de l'autre main, tenue à plat."),
    ("Cténaires", "Cténophores",
     "Cellules collantes ; corps transparent et fragile",
     "Une main à plat ; le pouce de l'autre main vient se coller dessus : ça colle."),
    ("Plathelminthes", "Vers plats, planaires",
     "Ver plat ; corps fin sans anneaux, souvent coloré",
     "La main à plat, horizontale, doigts serrés et tendus."),
    ("Annélides", None,
     "Corps formé d'anneaux ; vit souvent dans un tube",
     "La main ouverte, doigts écartés (le panache), qui descend et se ferme d'un coup."),
    ("Mollusques", None,
     "Manteau qui fabrique la coquille ; langue râpeuse",
     "Se pincer la joue entre le pouce et le côté de l'index : c'est mou."),
]

# (name, alias, group name)
# "Le saviez-vous ?": one anecdote per group, shown on its card.
TRIVIA = {
    "Bryozoaires": "Leur nom vient du grec bryon, « mousse », et zôon, « animal » : ce sont des « animaux-mousses ».",
    "Crustacés": "Le plus grand crustacé, le crabe-araignée géant du Japon, peut dépasser 3,5 m d'envergure, pattes écartées.",
    "Échinodermes": "Leur nom vient du grec echinos, « hérisson », et derma, « peau » : des animaux à la peau épineuse.",
    "Tuniciers": "Leur larve ressemble à un têtard : ce sont les invertébrés les plus proches parents des vertébrés.",
    "Poissons cartilagineux": "Les requins sont apparus il y a plus de 400 millions d'années, avant les premiers arbres.",
    "Poissons osseux": "Avec plus de 30 000 espèces, les poissons osseux comptent à eux seuls environ la moitié des espèces de vertébrés connues.",
    "Végétaux": "La posidonie n'est pas une algue mais une plante à fleurs : elle fleurit et donne des fruits, les « olives de mer ».",
    "Mammifères": "Leurs ancêtres vivaient sur la terre ferme : cétacés, phoques ou lamantins sont des mammifères terrestres retournés à la mer.",
    "Chéloniens": "Il existe 7 espèces de tortues marines dans le monde ; 3 fréquentent la Méditerranée : caouanne, tortue verte et tortue luth.",
    "Spongiaires": "L'éponge de bain naturelle est le squelette souple d'une éponge du genre Spongia, pêchée en Méditerranée depuis l'Antiquité.",
    "Cnidaires": "Leur nom vient du grec knidê, « ortie » : comme elle, ils piquent.",
    "Cténaires": "Leur nom signifie « porteurs de peignes » : leurs rangées de cils décomposent la lumière en reflets arc-en-ciel.",
    "Plathelminthes": "Ils n'ont pas de branchies : grâce à leur corps très plat, ils respirent par toute la surface de leur peau.",
    "Annélides": "Leur nom vient du latin anellus, « petit anneau » ; le panache du spirographe se rétracte au moindre passage d'une ombre.",
    "Mollusques": "Leur nom vient du latin mollis, « mou » ; avec environ 85 000 espèces, c'est le deuxième groupe d'animaux après les arthropodes.",
}

# "En bref": a short presentation of each group, shown on its card.
SUMMARY = {
    "Bryozoaires": "Colonies de minuscules individus, les zoïdes, de moins d'un millimètre, chacun abrité dans une "
                   "logette souvent calcaire. Colonies encroûtantes ou dressées, souvent très fragiles, fixées sur "
                   "les roches, les feuilles de posidonie ou les laminaires ; beaucoup préfèrent l'ombre des "
                   "surplombs et des grottes. Fréquents dans les premières dizaines de mètres, ils existent "
                   "pourtant jusque dans les abysses. Surtout marins, quelques espèces en eau douce. Reproduction "
                   "sexuée, ou par bourgeonnement qui fait grandir la colonie. Prédateurs : nudibranches, oursins, "
                   "pycnogonides, certains crabes.",
    "Crustacés": "Arthropodes protégés par une carapace rigide, qu'ils doivent quitter en muant pour grandir. "
                 "Crabes, homards, langoustes, crevettes, galathées, bernard-l'ermite, mais aussi balanes fixées "
                 "aux rochers. La plupart sont nocturnes et se cachent le jour dans les failles ; beaucoup sont "
                 "charognards ou prédateurs. Les femelles portent souvent leurs œufs sous l'abdomen. Prédateurs : "
                 "poissons, poulpes, seiches.",
    "Échinodermes": "Exclusivement marins : étoiles de mer, oursins, ophiures, holothuries et crinoïdes. Leur "
                    "squelette est fait de plaques calcaires sous la peau, souvent garnies d'épines. Ils se "
                    "déplacent grâce à des centaines de petits pieds, les podia, actionnés par leur système "
                    "aquifère, et régénèrent facilement un bras perdu. Reproduction sexuée, les gamètes étant "
                    "libérés dans l'eau. Prédateurs : poissons comme les sars, étoiles de mer, gros gastéropodes "
                    "comme le triton.",
    "Tuniciers": "Animaux filtreurs, fixés comme les ascidies ou flottant en pleine eau comme les salpes. Leur "
                 "corps est enveloppé d'une tunique faite d'une forme de cellulose. L'eau entre par un siphon, "
                 "traverse une corbeille qui retient les particules, puis ressort par l'autre siphon. Solitaires "
                 "ou en colonies, le plus souvent hermaphrodites ; les espèces coloniales se multiplient aussi par "
                 "bourgeonnement. Prédateurs : quelques poissons, gastéropodes et vers plats.",
    "Poissons cartilagineux": "Requins, raies et chimères ont un squelette en cartilage et non en os. Leur peau "
                              "est couverte de minuscules écailles en forme de dents, les denticules. Ils n'ont ni "
                              "opercule ni vessie natatoire : beaucoup doivent nager pour ne pas couler, tandis "
                              "que les raies se posent sur le fond. Fécondation interne ; certains pondent des "
                              "œufs protégés par une coque, comme la roussette, d'autres donnent naissance à des "
                              "petits. Croissance lente et peu de jeunes : beaucoup d'espèces sont menacées.",
    "Poissons osseux": "Squelette en os, écailles fines et ouïes protégées par un opercule. La plupart ont une "
                       "vessie natatoire qui leur permet de flotter sans effort. Ils occupent tous les milieux : "
                       "pleine eau, roches, sable, herbiers. Le plus souvent, fécondation externe et ponte de très "
                       "nombreux œufs ; certains changent de sexe au cours de leur vie, comme les mérous ou les "
                       "girelles. Prédateurs : autres poissons, oiseaux et mammifères marins.",
    "Végétaux": "Algues vertes, brunes et rouges, et plantes à fleurs marines comme la posidonie, qui ne vit "
                "qu'en Méditerranée. Ils fabriquent leur matière par photosynthèse et produisent de l'oxygène : "
                "on les trouve donc là où la lumière pénètre, surtout près de la surface. Les herbiers de "
                "posidonie abritent et nourrissent de nombreuses espèces et protègent les plages de l'érosion. "
                "Reproduction sexuée ou végétative. Consommés par les oursins, les saupes et certains mollusques.",
    "Mammifères": "Quatre sous-groupes : les cétacés mysticètes, ou baleines à fanons, qui filtrent l'eau ; "
                  "les cétacés odontocètes, ou cétacés à dents, comme les dauphins, l'orque ou le cachalot ; les "
                  "pinnipèdes comme les phoques et les otaries ; les siréniens comme le dugong et les lamantins. "
                  "Ils se sont diversifiés après la disparition des dinosaures, il y a 66 millions d'années. Ils "
                  "respirent de l'air avec des poumons et doivent remonter à la surface ; les femelles mettent au "
                  "monde un petit qu'elles allaitent. Sang chaud, protégé du froid par une épaisse couche de "
                  "graisse. Épiderme très sensible. Audition très développée chez les cétacés : les odontocètes "
                  "chassent par écholocation, et les groupes de cétacés ont leurs propres dialectes. En apnée, le "
                  "cœur ralentit ; un réseau admirable, maillage de vaisseaux autour des veines et des artères, "
                  "aide à garder la chaleur et réserve le sang au cœur et au cerveau ; les muscles produisent "
                  "leur énergie sans oxygène. Le cachalot tient jusqu'à 2 heures en apnée. Régime selon l'espèce : "
                  "plancton et krill, poissons, poulpes, calmars, crustacés, bébés tortues ; l'orque chasse aussi "
                  "d'autres cétacés et des pinnipèdes, le phoque léopard des oiseaux. En Méditerranée : grand "
                  "dauphin, dauphin bleu et blanc, rorqual commun, cachalot, globicéphale et, très rare, phoque "
                  "moine. Prédateurs : orques, requins, et surtout l'homme.",
    "Chéloniens": "Reptiles marins qui respirent de l'air : plastron sous le ventre, carapace dorsale couverte "
                  "d'écailles de kératine, sauf chez la tortue luth dont la carapace est un cuir épais. Forme "
                  "hydrodynamique, pointes à 35 km/h. Présentes dans les mers chaudes et tempérées. Bonne vue sous "
                  "l'eau, odorat utile pour repérer la nourriture, trois paupières, pas d'oreille externe mais "
                  "une plaque de peau qui capte les sons graves. Le mâle a une queue plus longue et des griffes "
                  "aux nageoires pour s'accrocher à la femelle ; celle-ci pond 50 à 200 œufs par ponte sur la "
                  "plage où elle est née, et la température du sable fixe le sexe des petits. Environ 2 mois "
                  "d'incubation ; à peine 1 petit sur 1 000 atteint l'âge adulte. Régime selon l'espèce : "
                  "méduses pour la luth, algues pour la tortue verte, crabes et mollusques pour la caouanne. "
                  "Apnées de quelques minutes en chasse, de plusieurs heures au repos. Prédateurs : requins, "
                  "orques, oiseaux, crabes et poissons pour les petits, et surtout l'homme.",
    "Spongiaires": "Animaux très simples, sans système digestif, nerveux ni sanguin. L'eau entre par de "
                   "nombreux petits pores inhalants, traverse des chambres tapissées de choanocytes, cellules à "
                   "flagelle qui créent le courant et capturent les particules organiques, puis rejoint l'atrium "
                   "et ressort par un grand orifice exhalant, l'oscule. Squelette de spicules calcaires ou "
                   "siliceux et de fibres de spongine. Formes encroûtantes, sphériques, tubulaires ou ramifiées. "
                   "Presque tous marins, rares espèces d'eau douce. Reproduction sexuée ou par bourgeonnement. "
                   "Prédateurs : étoiles de mer, nudibranches, tortues.",
    "Cnidaires": "Méduses, anémones, gorgones, coraux et hydraires. Fixés ou libres, souvent en colonies, ils "
                 "capturent leurs proies avec des tentacules garnis de cellules urticantes, les cnidocytes, qui "
                 "injectent un venin paralysant. Certains, comme le corail rouge ou les gorgones, construisent un "
                 "squelette calcaire ou corné. Reproduction sexuée ou par bourgeonnement. Prédateurs : "
                 "nudibranches, qui récupèrent parfois les cellules urticantes pour se défendre, tortues, "
                 "poissons-lunes.",
    "Cténaires": "Animaux gélatineux et transparents, un peu visqueux et collants, présents dans toutes les "
                   "mers et océans. Presque tous pélagiques, de la surface aux abysses, où vivent de nombreuses "
                   "espèces. Deux types : les cténophores tentaculés, comme la groseille de mer, et les "
                   "cténophores nus, sans tentacules, comme le béroé. De quelques centimètres à 1,5 m pour la ceinture de Vénus. "
                   "Corps fait d'une gelée riche en collagène et de tissus conjonctifs. Ni cerveau, ni cœur, ni "
                   "organes excréteurs ou respiratoires : quelques neurones, une bouche, un pharynx, un estomac "
                   "et un anus. Ils nagent grâce à huit rangées de cils en peigne qui décomposent la lumière en "
                   "reflets irisés ; beaucoup sont aussi bioluminescents. Un organe d'équilibre, le statocyste, "
                   "commande les peignes pour régler l'orientation et la vitesse. Les tentacules, garnis de "
                   "filaments, les tentilles, et de cellules collantes, les colloblastes, se rétractent dans "
                   "des gaines. Ils ne piquent pas, à de rares exceptions près. Fort pouvoir de régénération. "
                   "Hermaphrodites. Ils mangent du plancton, d'autres cténophores et des méduses ; le "
                   "cténophore américain Mnemiopsis, introduit par les navires, a bouleversé la mer Noire. "
                   "Prédateurs : autres cténophores comme le béroé, méduses, poissons, tortues.",
    "Plathelminthes": "Vers plats sans anneaux, au corps mince et mou qui glisse sur le fond ou ondule en pleine "
                      "eau. Les espèces marines sont souvent très colorées, pour avertir les prédateurs de leur "
                      "mauvais goût ou de leur toxicité. Une seule ouverture, la bouche, sous le ventre. "
                      "Carnivores, ils mangent ascidies, éponges, bryozoaires et petits invertébrés. "
                      "Hermaphrodites. Faciles à confondre avec les nudibranches, qui portent des rhinophores "
                      "et des branchies.",
    "Annélides": "Vers au corps formé d'anneaux, les métamères. En mer, ce sont surtout des polychètes : des "
                 "errants, comme les néréis ou le ver de feu, urticant, et des sédentaires qui vivent dans un "
                 "tube, comme le spirographe ou la serpule. Les sédentaires filtrent l'eau avec leur panache, "
                 "qui sert aussi à respirer et se rétracte au moindre danger. Reproduction sexuée ; certains se "
                 "multiplient aussi par division. Prédateurs : poissons, crustacés.",
    "Mollusques": "Corps mou, protégé par une coquille fabriquée par le manteau, parfois réduite ou absente. "
                  "Trois grands groupes : gastéropodes comme les escargots de mer et les nudibranches, bivalves "
                  "comme les moules et la grande nacre, céphalopodes comme la pieuvre, la seiche et le calmar. "
                  "La plupart râpent leur nourriture avec leur radula ; les bivalves, eux, filtrent l'eau. "
                  "Prédateurs : poissons, étoiles de mer, poulpes, oiseaux.",
}

SUBGROUPS = [
    ("Hydraires", None, "Cnidaires"),
    ("Anthozoaires", None, "Cnidaires"),
    ("Cétacés mysticètes", "Baleines à fanons", "Mammifères"),
    ("Cétacés odontocètes", "Cétacés à dents", "Mammifères"),
    ("Pinnipèdes", None, "Mammifères"),
    ("Siréniens", None, "Mammifères"),
    ("Cténophores tentaculés", None, "Cténaires"),
    ("Cténophores nus", "Sans tentacules", "Cténaires"),
    ("Bivalves", None, "Mollusques"),
    ("Gastéropodes à coquille", None, "Mollusques"),
    ("Nudibranches", None, "Mollusques"),
    ("Limaces de mer à parapodes", None, "Mollusques"),
]

# (name, alias, sub-group or group name, Wikidata QID or None, Commons file or None)
# The photo is the Commons file if given, otherwise the Wikidata P18 image.
SPECIES = [
    # Bryozoaires
    ("Membranipora", None, "Bryozoaires", "Q2906141", None),  # Membranipora membranacea
    ("Dentelle de Neptune", None, "Bryozoaires", "Q1340412", None),  # Reteporella grimaldii
    ("Electra", None, "Bryozoaires", "Q6405424",  # Electra posidoniae
     "Electra posidoniae su una foglia di Posidonia oceanica.jpg"),
    ("Bugule", None, "Bryozoaires", "Q4255986", "Bugula neritina.jpg"),  # Bugula neritina
    ("Rose de mer", None, "Bryozoaires", "Q4259029", None),  # Pentapora fascialis
    ("Faux corail", None, "Bryozoaires", "Q1114960", None),  # Myriapora truncata
    ("Smittine corne de cerf", None, "Bryozoaires", "Q4177249", None),  # Smittina cervicornis
    ("Adéonelle", None, "Bryozoaires", "Q4260979", None),  # Adeonella calveti
    # Crustacés
    ("Dromie", "Crabe à éponge", "Crustacés", "Q900924", "Dromia personata Schwammkrabbe 2.jpg"),
    ("Cigale de mer", None, "Crustacés", "Q1493127", None),  # Scyllarides latus
    # Spongiaires
    ("Éponge carnivore", None, "Spongiaires", "Q61476395", "Lycopodina hypogea PLOS.png"),  # ex-Asbestopluma
    ("Crambe crambe", None, "Spongiaires", "Q1883674", "Crambe crambe Roter Krustenschwamm.jpg"),
    ("Cornée noire", None, "Spongiaires", "Q2672326", None),  # Sarcotragus spinosulus, no free photo yet
    # Cnidaires
    ("Plumulaire", None, "Hydraires", "Q2321491", None),  # Plumularia setacea
    ("Corail rouge", None, "Anthozoaires", "Q531601", None),  # Corallium rubrum
    ("Gorgone", "Gorgone rouge", "Anthozoaires", "Q146668", None),  # Paramuricea clavata
    # Échinodermes
    ("Gorgonocéphale", None, "Échinodermes", "Q920794", None),  # Astrospartus mediterraneus
    ("Ophiure", "Ophiure fragile", "Échinodermes", "Q937173",  # Ophiothrix fragilis
     "Ophiothrix fragilis Banyuls.jpg"),
    ("Comatule", None, "Échinodermes", "Q839481", None),  # Antedon mediterranea
    # Cténaires
    ("Groseille de mer", None, "Cténophores tentaculés", "Q1552292",  # Pleurobrachia pileus
     "Sea gooseberry in Gullmarsfjorden.jpg"),
    ("Béroé", None, "Cténophores nus", "Q496747", "Beroe ovata (I0855) (15311747649).jpg"),  # Beroe ovata
    ("Ceinture de Vénus", None, "Cténophores tentaculés", "Q2469009", "Cestum veneris in Hawaii.png"),  # Cestum veneris
    # Poissons osseux
    ("Mérou", "Mérou brun", "Poissons osseux", "Q192167", None),  # Epinephelus marginatus
    ("Congre", None, "Poissons osseux", "Q212552", None),  # Conger conger
    ("Thon", "Thon rouge", "Poissons osseux", "Q214415", "Atlantic Bluefin Tuna.jpg"),  # Thunnus thynnus
    # Mammifères
    ("Orque", "Épaulard", "Cétacés odontocètes", "Q26843", "Killerwhales jumping.jpg"),  # Orcinus orca
    ("Narval", None, "Cétacés odontocètes", "Q159426", None),  # Monodon monoceros
    ("Béluga", None, "Cétacés odontocètes", "Q132072", None),  # Delphinapterus leucas
    ("Cachalot", None, "Cétacés odontocètes", "Q81214", None),  # Physeter macrocephalus
    ("Grand dauphin", None, "Cétacés odontocètes", "Q174199", None),  # Tursiops truncatus
    ("Dauphin bleu et blanc", None, "Cétacés odontocètes", "Q215332", None),  # Stenella coeruleoalba
    ("Rorqual commun", None, "Cétacés mysticètes", "Q179020", None),  # Balaenoptera physalus
    ("Baleine bleue", None, "Cétacés mysticètes", "Q42196",  # Balaenoptera musculus
     "Anim1755 - Flickr - NOAA Photo Library.jpg"),
    ("Baleine à bosse", "Mégaptère", "Cétacés mysticètes", "Q132905",  # Megaptera novaeangliae
     "Humpback whales in singing position.jpg"),
    ("Baleine grise", None, "Cétacés mysticètes", "Q179154", None),  # Eschrichtius robustus
    ("Baleine boréale", None, "Cétacés mysticètes", "Q174652", None),  # Balaena mysticetus
    ("Phoque veau-marin", "Phoque commun", "Pinnipèdes", "Q26913", None),  # Phoca vitulina
    ("Phoque gris", None, "Pinnipèdes", "Q27370", "Halichoerus grypus male.jpg"),  # Halichoerus grypus
    ("Phoque moine", "Phoque moine de Méditerranée", "Pinnipèdes", "Q208549",  # Monachus monachus
     "Monachus monachus DSC 0274.jpg"),
    ("Phoque léopard", "Léopard de mer", "Pinnipèdes", "Q186663", None),  # Hydrurga leptonyx
    ("Otarie de Californie", None, "Pinnipèdes", "Q379732", None),  # Zalophus californianus
    ("Dugong", None, "Siréniens", "Q129544", None),  # Dugong dugon
    ("Lamantin", "Lamantin des Caraïbes", "Siréniens", "Q40261", None),  # Trichechus manatus
    # Chéloniens
    ("Tortue verte", None, "Chéloniens", "Q199458", None),  # Chelonia mydas
    ("Tortue caouanne", "Caouanne", "Chéloniens", "Q192095", None),  # Caretta caretta
    ("Tortue luth", None, "Chéloniens", "Q120043", None),  # Dermochelys coriacea
    # Annélides
    ("Sabelle", None, "Annélides", "Q1171262", "Lpfauenröhrenwurm.jpg"),  # Sabella pavonina
    ("Spirographe", None, "Annélides", "Q1417852", None),  # Sabella spallanzanii
    # Mollusques
    ("Arche de Noé", None, "Bivalves", "Q632517", "Arca noae in Banuyls.jpg"),  # Arca noae, covered by a sponge
    ("Datte de mer", None, "Bivalves", "Q2303393",  # Lithophaga lithophaga
     "Datte de mer (Lithophaga lithophaga) (Ifremer 00633-74494 - 29605).jpg"),
    ("Grande nacre", None, "Bivalves", "Q536444", None),  # Pinna nobilis
    ("Cône", "Cône de Méditerranée", "Gastéropodes à coquille", "Q2996208",  # Conus ventricosus
     "Conus mediterraneus 001.jpg"),
    ("Flaveline", "Flabelline", "Nudibranches", "Q286819", None),  # Flabellina affinis
    ("Hervia", None, "Nudibranches", "Q637770", None),  # Cratena peregrina, formerly Hervia peregrina
    ("Coryphelle", None, "Nudibranches", "Q61701251", None),  # Edmundsella pedata, ex-Coryphella pedata
    ("Doris dalmatienne", None, "Nudibranches", "Q2249347", None),  # Peltodoris atromaculata
    ("Doris tricolore", None, "Nudibranches", "Q524481", None),  # Felimare tricolor
    ("Lièvre de mer", "Aplysie", "Limaces de mer à parapodes", "Q520464", None),  # Aplysia punctata
    ("Élysie", "Élysie verte", "Limaces de mer à parapodes", "Q3015747", None),  # Elysia timida
]

# Scientific names to use instead of Wikidata's P225, when Wikidata is wrong.
SCIENTIFIC_OVERRIDES = {
    "Grande nacre": "Pinna nobilis",  # Q536444 has P225 = "Pinna rudis" (error in Wikidata, Dec. 2026)
}

# Credits of the sign images, by group slug (or "*" for all of them).
SIGN_CREDITS = {
    # Generated with Google Gemini from image_generation/sign_prompts.py, arrows added by
    # image_generation/add_arrows.py, assembled by image_generation/finalize_signs.py.
    "*": {"credit": "Image générée par IA (Google Gemini)", "license": "CC0"},
}

QUESTION_TYPES = [
    # ---- groups: criterion and sign
    {"id": "g:criterion>name", "given": "criterion", "find": "name", "mode": "single",
     "where": {"kind": [KIND_GROUP]}, "prompt": "Quel groupe a ce critère ?"},
    {"id": "g:name>criterion", "given": "name", "find": "criterion", "mode": "single",
     "where": {"kind": [KIND_GROUP]}, "prompt": "Quel est le critère de ce groupe ?"},
    {"id": "g:sign>name", "given": "sign", "find": "name", "mode": "single",
     "where": {"kind": [KIND_GROUP]}, "prompt": "Quel groupe désigne ce signe ?"},
    {"id": "g:name>sign", "given": "name", "find": "sign", "mode": "single",
     "where": {"kind": [KIND_GROUP]}, "prompt": "Quel est le signe de ce groupe ?"},
    {"id": "g:criterion<>name", "given": "criterion", "find": "name", "mode": "match",
     "where": {"kind": [KIND_GROUP]}, "prompt": "Associez chaque critère à son groupe",
     "unlock": {"after": ["g:criterion>name", "g:name>criterion"], "mastery": 35}},
    {"id": "g:sign<>name", "given": "sign", "find": "name", "mode": "match",
     "where": {"kind": [KIND_GROUP]}, "prompt": "Associez chaque signe à son groupe",
     "unlock": {"after": ["g:sign>name", "g:name>sign"], "mastery": 35}},
    # ---- sub-groups: which group?
    {"id": "sg:name>group", "given": "name", "find": "group", "mode": "single",
     "where": {"kind": [KIND_SUBGROUP]}, "prompt": "À quel groupe appartient ce sous-groupe ?"},
    {"id": "sg:group>name", "given": "group", "find": "name", "mode": "single",
     "where": {"kind": [KIND_SUBGROUP]}, "prompt": "Quels sous-groupes font partie de ce groupe ?",
     "unlock": {"after": ["sg:name>group"], "mastery": 35}},
    {"id": "sg:name<>group", "given": "name", "find": "group", "mode": "match",
     "where": {"kind": [KIND_SUBGROUP]}, "prompt": "Associez chaque sous-groupe à son groupe",
     "unlock": {"after": ["sg:name>group"], "mastery": 35}},
    # ---- species
    {"id": "e:image>name", "given": "image", "find": "name", "mode": "single",
     "where": {"kind": [KIND_SPECIES]}, "prompt": "Qui est-ce ?"},
    {"id": "e:name>image", "given": "name", "find": "image", "mode": "single",
     "where": {"kind": [KIND_SPECIES]}, "prompt": "Quelle est la bonne photo ?"},
    {"id": "e:image>group", "given": "image", "find": "group", "mode": "single",
     "where": {"kind": [KIND_SPECIES]}, "prompt": "À quel groupe appartient-il ?"},
    {"id": "e:image>subgroup", "given": "image", "find": "subgroup", "mode": "single",
     "where": {"kind": [KIND_SPECIES]}, "prompt": "À quel sous-groupe appartient-il ?",
     "unlock": {"after": ["e:image>group"], "mastery": 35}},
    {"id": "e:image>sign", "given": "image", "find": "sign", "mode": "single",
     "where": {"kind": [KIND_SPECIES]}, "prompt": "Quel signe fais-tu à ton binôme ?",
     "unlock": {"after": ["e:image>group", "g:sign>name"], "mastery": 35}},
    {"id": "e:image<>name", "given": "image", "find": "name", "mode": "match",
     "where": {"kind": [KIND_SPECIES]}, "prompt": "Associez chaque photo à son nom",
     "unlock": {"after": ["e:image>name"], "mastery": 35}},
    {"id": "e:group>name", "given": "group", "find": "name", "mode": "single",
     "where": {"kind": [KIND_SPECIES]}, "prompt": "Lesquels font partie de ce groupe ?",
     "unlock": {"after": ["e:image>group"], "mastery": 35}},
]


def slug(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def sign_image(group_name, problems):
    for ext in SIGN_EXTS:
        path = SIGN_DIR / f"{slug(group_name)}{ext}"
        if path.is_file():
            credits = SIGN_CREDITS.get(slug(group_name)) or SIGN_CREDITS.get("*")
            if not credits:
                problems.append(f"{group_name}: sign image without credits ({path.name})")
                return None
            return {"url": str(path.relative_to(ROOT)), "file": path.name, **credits}
    return None


def main():
    problems = []
    group_names = [g[0] for g in GROUPS]
    subgroup_of = {name: group for name, _, group in SUBGROUPS}
    for name, group in subgroup_of.items():
        assert group in group_names, f"sub-group {name}: unknown group {group}"

    items = []
    signs = {}
    for name, alias, criterion, how in GROUPS:
        sign = sign_image(name, problems)
        signs[name] = sign
        items.append({"id": f"g:{slug(name)}", "kind": KIND_GROUP, "name": name, "alias": alias,
                      "group": name, "criterion": criterion, "sign": sign, "signHow": how,
                      "trivia": TRIVIA[name], "summary": SUMMARY[name]})
    for name, alias, group in SUBGROUPS:
        items.append({"id": f"sg:{slug(name)}", "kind": KIND_SUBGROUP, "name": name, "alias": alias,
                      "group": group})

    # Species photos: Commons override, otherwise Wikidata P18.
    qids = [s[3] for s in SPECIES if s[3]]
    entities = wm.wikidata_entities(qids, props="claims|labels") if qids else {}
    files = {}
    for name, _, _, qid, override in SPECIES:
        f = override or (next(iter(wm.truthy_values(entities[qid], "P18")), None) if qid else None)
        if not f:
            problems.append(f"{name}: no photo")
        files[name] = f
    info = wm.commons_image_info([f for f in files.values() if f], width=THUMB_WIDTH) if files else {}
    for name, alias, parent, qid, _ in SPECIES:
        if parent in subgroup_of:
            subgroup, group = parent, subgroup_of[parent]
        elif parent in group_names:
            subgroup, group = None, parent
        else:
            raise SystemExit(f"species {name}: unknown sub-group or group {parent!r}")
        item = {"id": f"e:{slug(name)}", "kind": KIND_SPECIES, "name": name, "alias": alias,
                "subgroup": subgroup, "group": group, "sign": signs[group]}
        f = files[name]
        if f and f in info:
            if wm.is_free_license(info[f]["license"]):
                item["image"] = info[f]
            else:
                problems.append(f"{name}: non-free license ({info[f]['license']}) for {f}")
        elif f:
            problems.append(f"{name}: file not found on Commons: {f}")
        if qid:
            item["wikidata"] = wm.wikidata_snapshot(entities[qid], ["P225", "P18", "P373"])
            item["scientific"] = SCIENTIFIC_OVERRIDES.get(name) or next(iter(item["wikidata"].get("P225") or []), None)
            category = next(iter(item["wikidata"].get("P373") or []), None)
            if category:  # where to look for other free photos if the first one is not good
                item["commons"] = f"https://commons.wikimedia.org/wiki/Category:{category.replace(' ', '_')}"
        items.append(item)

    ids = [it["id"] for it in items]
    dupes = {i for i in ids if ids.count(i) > 1}
    assert not dupes, f"duplicate IDs: {dupes}"
    items = [{k: v for k, v in it.items() if v is not None} for it in items]

    dataset = {
        "id": "biologie-marine",
        "title": "Biologie marine",
        "description": "Plongée : groupes, critères, signes, sous-groupes et espèces.",
        "language": "fr",
        "itemLabel": "fiches",
        "balanceGroups": True,
        "attributes": {
            "kind": {"label": "Type de fiche", "type": "text", "role": "kind"},
            "name": {"label": "Nom", "type": "text", "role": "title"},
            "alias": {"label": "Autre nom", "type": "text"},
            "image": {"label": "Photo", "type": "image", "square": True},
            "subgroup": {"label": "Sous-groupe", "type": "text"},
            "group": {"label": "Groupe", "type": "text", "role": "group"},
            "criterion": {"label": "Critère", "type": "text"},
            "summary": {"label": "En bref :", "type": "text", "role": "info"},
            "scientific": {"label": "Nom scientifique :", "type": "text", "role": "info"},
            "sign": {"label": "Signe", "type": "image", "square": True},
            "signHow": {"label": "Le signe :", "type": "text", "role": "info"},
            "trivia": {"label": "Le saviez-vous ?", "type": "text", "role": "info"},
        },
        "questionTypes": QUESTION_TYPES,
        "items": items,
    }
    OUT_JSON.write_text(json.dumps(dataset, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    counts = {k: sum(it["kind"] == k for it in items) for k in (KIND_GROUP, KIND_SUBGROUP, KIND_SPECIES)}
    print(f"Wrote {OUT_JSON.relative_to(ROOT)}: {counts}")
    for p in problems:
        print("  -", p)


if __name__ == "__main__":
    main()
