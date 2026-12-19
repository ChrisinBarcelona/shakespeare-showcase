"""Extract the showcase scenes from the Folger Shakespeare texts.

Source: The Folger Shakespeare (Folger Shakespeare Library, ed. Barbara Mowat and
Paul Werstine), TEI files as packaged by DraCor: https://github.com/dracor-org/shakedracor
(tei/<play>.xml). Folger texts are licensed CC BY-NC.

Usage: python3 extract.py <path to shakedracor/tei> [scenes.json]

Each scene is written as {play, act, scene, title, source, url, first, last, items}
(first/last = Folger line numbers of the passage).
items are {"d": stage direction} or {"s": speaker, "l": [lines], "n": first Folger line number}.
Stage directions inside a speech become "[...]" lines. Prose is split at Folger's line breaks.
"""
import os
import xml.etree.ElementTree as ET, json, re, sys

NS = '{http://www.tei-c.org/ns/1.0}'
TEI = sys.argv[1] if len(sys.argv) > 1 else '/tmp/shakedracor/tei'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'scenes.json'

# Folger slugs (file name in shakedracor = slug on folger.edu)
PLAY = {
    'macbeth': 'Macbeth', 'hamlet': 'Hamlet', 'a-midsummer-nights-dream': "A Midsummer Night's Dream",
    'the-taming-of-the-shrew': 'The Taming of the Shrew', 'richard-iii': 'Richard III',
    'coriolanus': 'Coriolanus', 'as-you-like-it': 'As You Like It', 'romeo-and-juliet': 'Romeo and Juliet',
}
# id: (play file, act, scene, location, first Folger line or None, last Folger line or None)
WANT = {
    'mac13': ('macbeth', 1, 3, 'A heath near Forres.', None, None),
    'mac32': ('macbeth', 3, 2, 'The palace.', None, None),
    'mac11': ('macbeth', 1, 1, 'An open place.', None, None),
    'mac55': ('macbeth', 5, 5, 'Dunsinane. Within the castle.', None, None),
    'ham13': ('hamlet', 1, 3, "A room in Polonius' house.", None, None),
    # Our cut: "To be or not to be" (3.1.64) to the end of Ophelia's "O, what a noble mind" (3.1.174)
    'ham31': ('hamlet', 3, 1, 'A room in the castle.', '3.1.64', '3.1.174'),
    'ham34': ('hamlet', 3, 4, "The Queen's closet.", None, None),
    'ham45': ('hamlet', 4, 5, 'Elsinore. A room in the castle.', None, None),
    'ham47': ('hamlet', 4, 7, 'Another room in the castle.', None, None),
    'ham51': ('hamlet', 5, 1, 'A churchyard.', None, None),
    'ham52': ('hamlet', 5, 2, 'A hall in the castle.', None, None),
    'mnd21': ('a-midsummer-nights-dream', 2, 1, 'A wood near Athens.', None, None),
    # Puck anoints Lysander. The Titania bower that opens the scene is cut with the
    # rest of the enchantment plot (see RANGE_CUTS), so it starts on Lysander and Hermia lost
    'mnd22': ('a-midsummer-nights-dream', 2, 2, 'Another part of the wood.', None, None),
    'mnd32': ('a-midsummer-nights-dream', 3, 2, 'Another part of the wood.', None, None),
    'mnd41': ('a-midsummer-nights-dream', 4, 1, 'The same. Lysander, Demetrius, Helena and Hermia lying asleep.', None, None),
    'shr21': ('the-taming-of-the-shrew', 2, 1, "Padua. A room in Baptista's house.", None, None),
    'r312': ('richard-iii', 1, 2, 'London. Another street.', None, None),
    'cor45': ('coriolanus', 4, 5, "Antium. A hall in Aufidius's house.", None, None),
    'ayl21': ('as-you-like-it', 2, 1, 'The Forest of Arden.', None, None),
    # Our cut: Benvolio's "Good morrow, cousin" (1.1.163) to the end of the scene (1.1.247)
    'rom11': ('romeo-and-juliet', 1, 1, 'Verona. A public place.', '1.1.163', None),
    'rom13': ('romeo-and-juliet', 1, 3, "A room in Capulet's house.", None, None),
    # Our cut: Mercutio's "Nay, gentle Romeo" (1.4.13) to Benvolio's "Strike, drum" (1.4.121), with Chris's internal cuts below
    'rom14': ('romeo-and-juliet', 1, 4, 'A street.', '1.4.13', None),
    # The Capulet feast, played entire (replaced the wordless party mosaic, 9 Nov 2026)
    'rom15': ('romeo-and-juliet', 1, 5, "A hall in Capulet's house.", None, None),
    # The balcony scene: only Juliet's "Ay me" and "O Romeo, Romeo, wherefore art thou Romeo?" are played (see KEEP_ONLY)
    'rom22': ('romeo-and-juliet', 2, 2, "Capulet's orchard.", None, None),
    # Our cut: the tomb, from Romeo's "How oft when men are at the point of death" (5.3.88)
    # to Juliet's death (5.3.175); Friar Lawrence's scene with Balthasar is marked cut
    # 5.3 entire, for reference: the Paris half and everything after Juliet's death are cut
    'rom53': ('romeo-and-juliet', 5, 3, 'A churchyard; in it a monument belonging to the Capulets.', None, None),
}
# Speeches flagged as cut in our version: (id, first words of the speech)
CUTS = [('ham31', 'To be or not to be'),
        ('rom14', 'And to sink in it'), ('rom14', 'Is love a tender thing'), ('rom14', 'If love be rough with you'),
        ('rom14', 'Come knock and enter'), ('rom14', 'A torch for me'),
        ('rom53', 'Saint Francis'), ('rom53', 'Here’s one'), ('rom53', 'Bliss be upon you'), ('rom53', 'It doth so'),
        ('rom53', 'Who is it'), ('rom53', 'Romeo.'), ('rom53', 'How long hath'), ('rom53', 'Full half'),
        ('rom53', 'Go with me'), ('rom53', 'I dare not'), ('rom53', 'Stay then'), ('rom53', 'As I did sleep'),
        ('rom53', 'Lead boy'),
        # As You Like It 2.1: only "Now, my co-mates" and Amiens's reply are played
        ('ayl21', 'Come shall we go'), ('ayl21', 'Indeed my lord'), ('ayl21', 'But what said Jaques'),
        ('ayl21', 'O yes'), ('ayl21', 'And did you leave him'), ('ayl21', 'We did my lord'),
        ('ayl21', 'Show me the place'), ('ayl21', 'I’ll bring you'),
        # Midsummer 3.2: the Titania/Bottom report and "Then fate o'errules" are cut. Oberon's
        # opening speech is split instead of cut whole, so his greeting to Puck is kept (see SPLITS)
        ('mnd32', 'My mistress with a monster'), ('mnd32', 'Then fate o’errules'),
        # Midsummer 3.2: Hermia's "Now I but chide" and Demetrius's "So should the murdered look" go
        ('mnd32', 'Now I but chide'), ('mnd32', 'So should the murdered look'),
        # Hamlet 3.4: the exit couplet goes; the scene now ends on the Queen's "No more!"
        ('ham34', 'Come sir to draw toward an end'),
        # Romeo 1.3: Lady Capulet's "A fortnight and odd days" and the Nurse's laughing encore
        ('rom13', 'A fortnight and odd days.'), ('rom13', 'Enough of this. I pray thee hold thy peace.'),
        ('rom13', 'Yes madam yet I cannot choose but laugh'), ('rom13', 'And stint thou too I pray thee nurse say I.'),
        # Hamlet 4.5: the pelican exchange and the King's "Why, now you speak" go; "None but his
        # enemies" runs straight into the noise and Ophelia's return
        ('ham45', 'Will you know them, then?'), ('ham45', 'To his good friends thus wide'), ('ham45', 'Why, now you speak')]
# Scenes where everything is cut except the speeches beginning with these words
KEEP_ONLY = [('rom22', ['Ay me', 'O Romeo, Romeo'])]
# Speeches where only the end is kept: (id, first words of the speech, text the kept part starts with)
# Line-level cuts inside a speech: (scene, first words cut, last words cut). The cut lines stay
# visible, marked Cut, and the rest of the speech carries on.
LINE_CUTS = [
    # Midsummer 3.2: Demetrius keeps only "O, why rebuke you him that loves you so?"; Hermia's
    # "Out, dog!" stops at "Henceforth be never numbered among men."
    ('mnd32', 'Lay breath so bitter on your bitter foe!', 'Lay breath so bitter on your bitter foe!'),
    ('mnd32', 'O, once tell true!', 'never adder stung.'),
    # Midsummer 3.2: Demetrius's sleep couplet "Which now in some slight measure… make some stay" goes
    ('mnd32', 'Which now in some slight measure it will pay,', 'If for his tender here I make some stay.'),
    ('ham34', 'Take thy fortune.', 'To Queen.'),
    ('ham34', 'There’s letters sealed;', 'prating knave.—'),
    # Macbeth 1.3: the Weird Sisters' charm keeps only "Thrice to thine…" (said three times, see REPEATS)
    ('mac13', 'The Weïrd Sisters, hand in hand,', 'Thus do go about, about,'),
    ('mac13', 'Peace, the charm’s wound up.', 'Peace, the charm’s wound up.'),
    ('mac32', 'Naught’s had, all’s spent,', 'Than by destruction dwell in doubtful joy.'),
    ('r312', 'Set down, set down your honorable load,', '[They set down the bier.]'),
    ('r312', 'Lo, in these windows that let forth thy life', 'I pour the helpless balm of my poor eyes.'),
    ('r312', 'Cursèd the blood that let this blood from hence.', 'Than I am made by my young lord and thee.—'),
    ('r312', '[They take up the bier.]', 'Rest you, whiles I lament King Henry’s corse.'),
    ('shr21', 'I pray you do.', 'and now, Petruchio, speak.'),
    ('cor45', 'Here I clip', 'Worthy Martius,'),
    ('mac13', 'and, when he reads', 'And poured them down before him.'),
    ('mac13', 'Only to herald thee into his sight,', 'Not pay thee.'),
    ('mac13', 'In which addition, hail, most worthy thane,', 'For it is thine.'),
    ('ham13', 'Marry, well bethought.', 'As it behooves my daughter and your honor.'),
    ('ham13', 'These blazes, daughter,', 'Than may be given you.'),
    ('mnd21', 'Swifter than the moon’s sphere.', 'Our queen and all her elves come here anon.'),
    ('mnd21', 'She never had so sweet a changeling.', 'Crowns him with flowers and makes him all her joy.'),
    ('mnd21', 'But they do square, that all their elves for fear', 'Creep into acorn cups and hide them there.'),
    ('mnd21', 'Are not you he\nThat frights', 'and they shall have good luck.'),
    ('mnd21', 'I jest to Oberon and make him smile', 'A merrier hour was never wasted there.'),
    ('mnd21', 'Why art thou here,', 'To give their bed joy and prosperity?'),
    ('mnd21', 'Didst not thou lead him through the glimmering night', 'With Ariadne and Antiopa?'),
    ('mnd21', 'By pavèd fountain or by rushy brook,', 'To dance our ringlets to the whistling wind,'),
    ('mnd21', 'Therefore the winds, piping to us in vain,', 'For lack of tread, are undistinguishable.'),
    ('mnd21', 'The human mortals want their winter here.', 'And thorough this distemperature we see'),
    ('mnd21', 'As it should pierce a hundred thousand hearts.', 'In maiden meditation, fancy-free.'),
    ('mnd21', 'Why should Titania cross her Oberon?', 'Why should Titania cross her Oberon?'),
    ('mnd21', 'And in the spicèd Indian air by night', 'As from a voyage, rich with merchandise.'),
    ('mnd21', 'If not, shun me, and I will spare your haunts.', 'If not, shun me, and I will spare your haunts.'),
    ('mnd21', 'The next thing then she, waking, looks upon', '( As I can take it with another herb),'),
    ('mnd21', 'I know a bank where the wild thyme blows,', 'Take thou some of it, and seek through this grove.'),
    ('mnd21', 'Effect it with some care, that he may prove', 'And look thou meet me ere the first cock crow.'),
    ('mnd32', 'This falls out better than I could devise.', 'This falls out better than I could devise.'),
    # Midsummer 3.2 (Dec 2026): Hermia enters straight on "Thou art not by mine eye, Lysander, found"
    # (dark night and the ear go); Lysander answers her with "Why seek'st thou me?" (the fiery oes go);
    # Helena's "Injurious Hermia" loses the schooldays, the double cherry and the heraldry
    ('mnd32', 'Dark night, that from the eye his function takes,', 'It pays the hearing double recompense.'),
    ('mnd32', 'Lysander’s love, that would not let him bide,', 'Than all yon fiery oes and eyes of light.'),
    ('mnd32', 'All schooldays’ friendship, childhood innocence?', 'Due but to one, and crownèd with one crest.'),
    # Macbeth 5.5 ends on "Signifying nothing."; the Messenger's entrance goes with the report
    ('mac55', '[Enter a Messenger.]', 'Thou com’st to use thy tongue: thy story quickly.'),
    # Romeo 1.3: the Nurse's toddler story goes, and with it the Lammastide count-up. She keeps
    # the Susan lines and "Thou wast the prettiest babe"; the Servingman keeps his first half-line
    ('rom13', 'Now, by my maidenhead at twelve year old,', 'I bade her come.—'),
    ('rom13', '( and yet, to my teen', 'be it spoken, I have but four)'),
    ('rom13', 'How long is it now to Lammastide?', 'How long is it now to Lammastide?'),
    ('rom13', 'Even or odd, of all days in the year,', 'Even or odd, of all days in the year,'),
    ('rom13', 'That shall she. Marry, I remember it well.', 'And, pretty fool, it stinted and said “ Ay.”'),
    ('rom13', 'Peace. I have done. God mark thee to his grace,', 'Peace. I have done. God mark thee to his grace,'),
    ('rom13', 'The fish lives in the sea, and ’tis much pride', 'That in gold clasps locks in the golden story.'),
    ('rom13', 'you called, my young lady asked for, the', 'follow straight.'),
    # Romeo 1.4: Queen Mab keeps her coach and the hag; the gallop through sleepers' dreams goes
    ('rom14', 'Her chariot is an empty hazelnut,', 'And sleeps again.'),
    # Romeo 1.1: the oxymoron catalogue goes; one oxymoron is left, "Still-waking sleep". The scene
    # then ends on "a preserving sweet." — "Farewell, my coz." goes with the Rosaline talk (RANGE_FROM)
    ('rom11', 'Where shall we dine?', 'Feather of lead, bright smoke, cold fire, sick health,'),
    ('rom11', 'Farewell, my coz.', 'Farewell, my coz.'),
    # Hamlet 1.3: Laertes' "double blessing" couplet goes with Polonius' precepts (see RANGE_FROM),
    # and nobody announces the entrance either: Laertes stops on "I stay too long."
    ('ham13', 'A double blessing is a double grace.', 'Occasion smiles upon a second leave.'),
    ('ham13', 'But here my father comes.', 'But here my father comes.'),
    # Hamlet 5.2: his parody of Osric's euphuism goes, leaving only "a soul of great article"
    ('ham52', 'Sir, his definement suffers no perdition in', 'verity of extolment,'),
    ('ham52', 'and his infusion of such dearth and rareness', 'nothing more.'),
    # Romeo 1.5: the corns and the walk-a-bout go; Capulet keeps the visor and "'tis gone"
    ('rom15', 'Ladies that have their toes', 'Am I come near you now?—'),
    # Romeo 1.5: the music and the dance start the feast, then we go straight to Romeo —
    # the housekeeping and the thirty-years reminiscing with the Cousin go (see RANGE_FROM)
    ('rom15', 'A hall, a hall, give room!— And foot it, girls.—', 'Were in a mask?'),
    # Romeo 1.5: Romeo keeps the torches and the cheek of night, then the closing couplet —
    # the Ethiop jewel, the snowy dove and the measure go
    ('rom15', 'As a rich jewel in an Ethiop’s ear—', 'And, touching hers, make blessèd my rude hand.'),
    # Romeo 1.5: Capulet stops at "Take no note of him" — the instruction to put on a fair presence goes
    ('rom15', 'It is my will, the which if thou respect,', 'An ill-beseeming semblance for a feast.'),
    # Romeo 1.5: "He shall be endured" runs straight into "I say he shall"; the cock-a-hoop line goes
    ('rom15', 'What, goodman boy?', 'What, goodman boy?'),
    ('rom15', 'You will set cock-a-hoop, you’ll be the man!', 'You will set cock-a-hoop, you’ll be the man!'),
    # Romeo 1.5: the saucy-boy scolding goes; Capulet answers Tybalt with "Be quiet, or—"
    ('rom15', 'Go to, go to.', 'Well said, my hearts.— You are a princox, go.'),
    # Romeo 1.5: Tybalt withdraws on the threat alone — the patience-perforce couplet goes
    ('rom15', 'Patience perforce with willful choler meeting', 'Makes my flesh tremble in their different greeting.'),
    # Romeo 1.5: the Nurse is never sent off, so she is not "returning", and with the call from
    # within cut she has nothing to answer: the scene ends on "The strangers all are gone."
    ('rom15', '[, returning]', '[, returning]'),
    ('rom15', 'Anon, anon.', 'Anon, anon.'),
    # Romeo 5.3: the death speech starts on "O my love, my wife" — the lightning-before-death goes
    ('rom53', 'How oft when men are at the point of death', 'Call this a light’ning?—'),
    # Romeo 5.3: Friar Lawrence is silent in the tomb. Both his speeches go, and with them
    # Juliet's "O comfortable friar," and her answer to him, so she wakes to "where is my lord?"
    ('rom53', '[, moving toward the tomb]', 'The lady stirs.'),
    ('rom53', 'O comfortable friar,', 'O comfortable friar,'),
    ('rom53', 'I hear some noise.', 'I dare no longer stay.'),
    ('rom53', 'Go, get thee hence, for I will not away.', '[He exits.]'),
    # Hamlet 4.5: Gertrude's guilty aside goes; "Let her come in" leads straight to Ophelia
    ('ham45', '[Aside.] To my sick soul', 'It spills itself in fearing to be spilt.'),
    # Hamlet 4.5: Ophelia's Valentine song stops on "To be your Valentine" — the second verse goes
    ('ham45', 'Then up he rose and donned his clothes', 'Never departed more.'),
    # Hamlet 4.5: "By Gis" ends on "By Cock, they are to blame" — the tumbled-me verse goes
    ('ham45', 'Quoth she', 'An thou hadst not come to my bed.”'),
    # Hamlet 4.5: Laertes doesn't hold his followers at the door — "Where is this king?—"
    # runs straight into "O, thou vile king, give me my father!"
    ('ham45', 'Sirs, stand you all without.', 'Sirs, stand you all without.'),
    ('ham45', 'No, let’s come in!', 'No, let’s come in!'),
    ('ham45', 'I pray you, give me leave.', 'I pray you, give me leave.'),
    ('ham45', 'We will, we will.', 'We will, we will.'),
    ('ham45', 'I thank you. Keep the door.', '[Followers exit.]'),
    # Hamlet 4.5: the a-down-a and the false steward go; Laertes' "It could not move thus" leads to rosemary
    ('ham45', 'You must sing “ A-down a-down”— and you', 'daughter.'),
    ('ham45', 'This nothing’s more than matter.', 'This nothing’s more than matter.'),
    # Hamlet 4.5: the herb of grace goes; "here's some for me" runs on to the daisy
    ('ham45', 'we\nmay call it herb of grace', 'your rue with a difference.'),
    # Hamlet 4.5: the King's catalogue of sorrows loses Hamlet's remove, Polonius' hasty burial
    # and Laertes' return from France; "Where is my Switzers?" goes
    ('ham45', 'and he most violent author', 'In hugger-mugger to inter him;'),
    ('ham45', 'Last, and as much containing as all these,', 'In ear and ear.'),
    ('ham45', 'Where is my Switzers?', 'Where is my Switzers?'),
    # Hamlet 4.5: the Messenger is down to "Save yourself, my lord. Laertes, in a riotous head,
    # o'erbears your officers." The rabble's cry, the noise and the Queen's reply go (see RANGE_FROM)
    ('ham45', 'The ocean, overpeering of his list,', 'Than young'),
    ('ham45', 'The rabble call him', '“ Laertes shall be king! Laertes king!”'),
    # Hamlet 4.5: "There's such divinity doth hedge a king" goes
    ('ham45', 'There’s such divinity doth hedge a king', 'Acts little of his will.—'),
]
# Everything from the start of the scene to the speech beginning with these words, stage directions included, is cut
RANGE_CUTS = [('ham34', 'Polonius hides behind the arras.'), ('cor45', 'I know thee not. Thy name?'), ('shr21', '[, to Hortensio as Litio]'),
              ('rom53', 'He dies.'),
              # Midsummer 2.2: Titania's bower, the fairy song and Oberon charming her eyes go
              # with the enchantment plot. The scene opens on Lysander and Hermia lost in the wood.
              ('mnd22', 'He exits.')]
# Everything from the speech beginning with these words to the end of the scene (or up to and including the
# speech beginning with the optional third entry) is cut
RANGE_FROM = [('ham45', 'The rabble call him', 'How cheerfully on the false trail they cry.'), ('ham34', 'A king of shreds and patches', 'There’s letters sealed;'), ('shr21', 'Now, Signior Petruchio'),
              # Macbeth 5.5: the Birnam Wood report and "Ring the alarum bell" are cut; "They exit." stays
              ('mac55', 'Gracious my lord', 'If thou speak’st false,'),
              # Romeo 1.1: everything from "Soft, I will go along." to the end — all the Rosaline
              # talk and Benvolio's cure — is cut; "They exit." stays
              ('rom11', 'Soft, I will go along.', 'I’ll pay that doctrine or else die in debt.'),
              # Romeo 1.5: Capulet and his cousin on their dancing days — cut with the housekeeping above
              ('rom15', 'By ’r Lady, thirty years.', 'Will you tell me that?'),
              # Romeo 1.5: the servingmen's Potpan opening goes, napkins and all
              ('rom15', 'Servingmen come forth with napkins.', 'They move aside.'),
              # Coriolanus 4.5: the servingmen's post-mortem goes, so the scene ends on Aufidius
              # welcoming Coriolanus. That takes all three servingmen out of the show.
              ('cor45', 'Two of the Servingmen come forward.', 'In, in, in, in!'),
              # Romeo 1.5: Capulet's banquet farewell goes
              ('rom15', 'Nay, gentlemen, prepare not to be gone.', 'Nay, gentlemen, prepare not to be gone.'),
              # Romeo 1.5: Juliet asks once and the Nurse answers with Romeo's name — Tiberio,
              # Petruchio and "go ask his name" go
              ('rom15', 'The son and heir of old Tiberio.', 'Go ask his name. The Nurse goes. If he be marrièd,'),
              # Romeo 1.5: the scene ends on "a loathèd enemy" into the Nurse's "Anon, anon" —
              # the rhyme and the call from within go
              ('rom15', 'What’s this? What’s this?', 'One calls within “ Juliet.”'),
              # Midsummer 2.2: Lysander and Hermia lying down — "Fair love, you faint" to "They sleep." —
              # goes; the entrance stays, so Puck finds them already asleep
              ('mnd22', 'Fair love, you faint', 'They sleep.'),
              # Hamlet 1.3: Polonius' precepts and the leave-taking go; he enters and stays silent
              # until "What is 't, Ophelia, he hath said to you?"
              ('ham13', 'Yet here, Laertes?', 'The time invests you.'),
              # Midsummer 3.2 (Dec 2026): "Away, you Ethiop!" and Demetrius's taunt go, so Hermia's grip
              # runs straight into "Hang off, thou cat"
              ('mnd32', 'Away, you Ethiop!', '[, to Hermia]'),
              # Midsummer 3.2 (Dec 2026): "Do you not jest?" is answered by Lysander's "Ay, by my life" —
              # Helena's "Yes, sooth", the bond exchange, "Should I hurt her" and Hermia's "greater harm
              # than hate" go
              ('mnd32', 'Yes, sooth, and so do you.', 'What, can you do me greater harm than hate?'),
              # Romeo 5.3: the watch, the Prince and the Friar's recap are reference only
              ('rom53', 'This is the place, there where the torch doth burn.')]
# Our names for Folger's speakers, per scene (Chris, Dec 2026): the Fairy of "Over hill,
# over dale" is Mustardseed, and Robin is Puck. The verse itself keeps Folger's words.
RELABEL = [
    ('mnd21', 'ROBIN', 'PUCK'),
    ('mnd21', 'FAIRY', 'MUSTARDSEED'),
]
RELABEL_DIRECTIONS = [
    ('mnd21', 'Enter a Fairy at one door and Robin Goodfellow at another.',
     'Enter Mustardseed at one door and Puck at another.'),
    ('mnd21', '[Enter Robin.]', '[Enter Puck.]'),
    ('mnd21', '[Robin gives him the flower.]', '[Puck gives him the flower.]'),
    ('mnd21', '[He gives Robin part of the flower.]', '[He gives Puck part of the flower.]'),
]
# Stage directions reworded for our staging: (scene, Folger wording, our wording)
DIRECTIONS = [('ham45', 'Enter Laertes with others.', 'Enter Laertes.')]
# Our own stage directions, added after the direction given: (scene, after, new direction)
ADD_DIRECTIONS = [('ham45', 'Enter Laertes.', 'Shouts from off stage.')]
# Our own stage directions inside a speech, after the line given: (scene, line, new direction).
# The speech is split there and carries on after the direction.
MID_DIRECTIONS = [('mnd32', 'Here, therefore, for a while I will remain.', 'Oberon casts a sleeping spell on Demetrius.')]
# Speeches sung rather than spoken: (id, first words of any line in the speech[, start, end]).
# Marked "sung" on the script, shown in pink with a note icon. With start/end, only lines
# start..end-1 are sung (stored as "sl"); the rest of the speech stays spoken.
SUNG = [('mnd22', 'Through the forest have I gone,'),
        # Hamlet 4.5: Ophelia's songs
        ('ham45', 'How should I your true love know'),
        ('ham45', 'Say you? Nay, pray you, mark.', 1, 6),
        ('ham45', 'Pray you, mark.', 1, 3),
        ('ham45', 'Larded all with sweet flowers;'),
        ('ham45', 'Pray let’s have no words of this', 2, 7),
        ('ham45', 'Then up he rose and donned his clothes'),
        ('ham45', 'Indeed, without an oath', 1, 6),
        ('ham45', 'Quoth she'),
        ('ham45', 'They bore him barefaced on the bier', 0, 4),
        ('ham45', 'There’s a daisy.', 3, 4),
        ('ham45', 'And will he not come again?', 0, 11)]
# Lines said more than once in our version: (scene, first line of the speech, times)
REPEATS = [('mac13', 'Thrice to thine and thrice to mine', 3)]
SPLITS = [('rom14', 'Tut', 'Come, we burn daylight'), ('rom53', 'In faith, I will', 'How oft when men are at the point of death'),
          ('mnd32', 'I wonder if Titania', 'How now, mad spirit?')]
ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII']


def norm(t):
    return re.sub(r'\s+', ' ', t).strip()


def speech_lines(sp):
    """Return (lines, first line number) for a <sp>, prose split at <lb>."""
    out, first, last = [], None, None

    def num(n):
        nonlocal first, last
        if n and not n.startswith('SD'):
            first = first or n
            last = n

    def walk(el):
        tag = el.tag.replace(NS, '')
        if tag == 'speaker':
            return
        if tag == 'stage':
            out.append('[' + norm(''.join(el.itertext())) + ']')
            return
        if tag == 'l':
            num(el.get('n'))
            # a direction inside a verse line ("Keep the door. [Followers exit.] O, thou vile king")
            # stays in the line but keeps its brackets, so it isn't read out as text
            parts = [el.text or '']
            for x in el:
                if x.tag.replace(NS, '') == 'stage':
                    t = norm(''.join(x.itertext()))
                    t = re.sub(r'^\(\s*(.*?)\s*\)$', r'\1', t)
                    parts.append(' [' + t + '] ')
                else:
                    parts.append(''.join(x.itertext()))
                parts.append(x.tail or '')
            out.append(norm(''.join(parts)))
            return
        if tag == 'p':  # prose: split at line breaks
            cur = []
            if el.text: cur.append(el.text)
            for x in el:
                xt = x.tag.replace(NS, '')
                if xt == 'lb':
                    num(x.get('n'))
                    if norm(''.join(cur)): out.append(norm(''.join(cur)))
                    cur = []
                elif xt == 'stage':
                    if norm(''.join(cur)): out.append(norm(''.join(cur)))
                    cur = []
                    out.append('[' + norm(''.join(x.itertext())) + ']')
                else:
                    cur.append(''.join(x.itertext()))
                if x.tail: cur.append(x.tail)
            if norm(''.join(cur)): out.append(norm(''.join(cur)))
            return
        for x in el:  # lg, q, etc.
            walk(x)

    for x in sp:
        walk(x)
    return [l for l in out if l], first, last


def lnum(n):
    a = [int(x) for x in n.split('.')]
    return tuple(a)


out = {}
for k, (f, a, s, loc, start, end) in WANT.items():
    root = ET.parse(f'{TEI}/{f}.xml').getroot()
    act = next(d for d in root.iter(NS + 'div') if d.get('type') == 'act' and d.get('n') == str(a))
    sc = next(d for d in act if d.get('type') == 'scene' and d.get('n') == str(s))
    items, started, final = [], start is None, None
    for el in sc:
        tag = el.tag.replace(NS, '')
        if tag == 'stage':
            sn = (el.get('n') or '').replace('SD ', '')
            if end and sn and lnum(sn) > lnum(end):
                break
            if started:
                items.append({'d': norm(''.join(el.itertext()))})
        elif tag == 'sp':
            sp = norm(''.join(el.find(NS + 'speaker').itertext())) if el.find(NS + 'speaker') is not None else ''
            lines, first, last = speech_lines(el)
            if not started and first and lnum(first) >= lnum(start):
                started = True
            if not started:
                continue
            if end and first and lnum(first) > lnum(end):
                break
            if not sp:  # e.g. 'A noise within' carries no speaker: treat as a stage direction
                items.append({'d': ' '.join(lines)})
                continue
            items.append({'s': sp, 'l': lines, 'n': first})
            final = last
    for ck, words, keep in SPLITS:
        if ck == k:
            j = next(j for j, it in enumerate(items) if it.get('l') and it['l'][0].startswith(words))
            it = items[j]
            text = '\n'.join(it['l'])
            head, tail = text.split(keep, 1)
            items[j:j + 1] = [dict(it, l=head.strip().split('\n'), cut=True), {'s': it['s'], 'l': (keep + tail).split('\n'), 'n': None}]
    for ck, start, end in LINE_CUTS:
        if ck == k:
            j = next(j for j, it in enumerate(items) if it.get('l') and start in '\n'.join(it['l']))
            it = items[j]
            text = '\n'.join(it['l'])
            i0 = text.index(start)  # not "a": that is the act number, still needed below
            i1 = text.index(end, i0) + len(end)
            head, mid, tail = text[:i0].strip(), text[i0:i1].strip(), text[i1:].strip()
            parts = []
            if head:
                parts.append(dict(it, l=head.split('\n')))
            parts.append({'s': it['s'], 'l': mid.split('\n'), 'n': None if head else it.get('n'), 'cut': True})
            if tail:
                parts.append({'s': it['s'], 'l': tail.split('\n'), 'n': None})
            items[j:j + 1] = parts
    for ck, words, times in REPEATS:
        if ck == k:
            it = next(it for it in items if it.get('l') and it['l'][0] == words and not it.get('cut'))
            it['l'] = it['l'] * times
    for ck, last in RANGE_CUTS:
        if ck == k:
            for it in items:
                it['cut'] = True
                if (it.get('l') and it['l'][0].startswith(last)) or (it.get('d') or '').startswith(last):
                    break
    for ck, first, *upto in RANGE_FROM:
        if ck == k:
            on = False
            for it in items:
                # a range can open on a stage direction as well as a line
                on = on or bool(it.get('l') and it['l'][0].startswith(first)) or (it.get('d') or '').startswith(first)
                if on:
                    it['cut'] = True
                    # the end marker can be a stage direction as well as a line, so a range can
                    # close on something like "One calls within 'Juliet.'"
                    if upto and ((it.get('l') and it['l'][0].startswith(upto[0]))
                                 or (it.get('d') or '').startswith(upto[0])):
                        break
    for ck, old, new in DIRECTIONS:
        if ck == k:
            for it in items:
                if it.get('d') == old:
                    it['d'] = new
    for ck, after, new in ADD_DIRECTIONS:
        if ck == k:
            j = next(j for j, it in enumerate(items) if it.get('d') == after)
            items.insert(j + 1, {'d': new})
    for ck, line, new in MID_DIRECTIONS:
        if ck == k:
            j = next(j for j, it in enumerate(items) if it.get('l') and line in it['l'])
            it = items[j]
            x = it['l'].index(line) + 1
            items[j:j + 1] = [dict(it, l=it['l'][:x]), {'d': new}] + (
                [dict(it, l=it['l'][x:], n=None)] if it['l'][x:] else [])
    for ck, words in CUTS:
        if ck == k:
            hit = [it for it in items if it.get('l') and it['l'][0].replace(',', '').startswith(words.replace(',', ''))]
            assert hit, (k, words)
            hit[0]['cut'] = True
    for ck, keep in KEEP_ONLY:
        if ck == k:
            for it in items:
                if not (it.get('l') and any(it['l'][0].startswith(w) for w in keep)):
                    it['cut'] = True
    for ck, words, *rng in SUNG:
        if ck == k:
            hit = [it for it in items if it.get('l') and any(x.startswith(words) for x in it['l'])]
            assert len(hit) == 1, (k, words, len(hit))
            hit[0]['sung'] = True
            if rng:
                hit[0]['sl'] = list(rng)
    # last, so every cut above can still be written against Folger's own labels
    for ck, old, new in RELABEL:
        if ck == k:
            for it in items:
                if it.get('s') == old:
                    it['s'] = new
    for ck, old, new in RELABEL_DIRECTIONS:
        if ck == k:
            for it in items:
                if it.get('d') == old:
                    it['d'] = new
                if it.get('l'):
                    it['l'] = [x.replace(old, new) for x in it['l']]
    nums = [it['n'] for it in items if it.get('n')]
    out[k] = {
        'play': PLAY[f], 'act': a, 'scene': s, 'title': f'SCENE {ROMAN[s]}.  {loc}',
        'source': 'Folger Shakespeare',
        'url': f'https://www.folger.edu/explore/shakespeares-works/{f}/read/{a}/{s}/',
        'first': nums[0] if nums else None, 'last': final, 'items': items,
    }

# Romeo and Juliet is archived (Nov 2026): it is off the BCN Studio version of the show and
# comes back for the Gaudí run. Its scenes are still extracted with all the cuts above, but
# they are written to archive/romeo-and-juliet/scenes.json, not to the live scenes.json.
ARCHIVED = ('rom11', 'rom13', 'rom14', 'rom15', 'rom22', 'rom53')
archived = {k: out.pop(k) for k in ARCHIVED if k in out}
if archived:
    arch = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'archive', 'romeo-and-juliet', 'scenes.json')
    json.dump(archived, open(arch, 'w'), ensure_ascii=False, indent=1)

json.dump(out, open(OUT, 'w'), ensure_ascii=False)

for k, v in out.items():
    c = {}
    for it in v['items']:
        if 's' in it and not it.get('cut'):
            w = sum(len(re.sub(r'\[.*?\]', '', l).split()) for l in it['l'])
            c[it['s']] = c.get(it['s'], 0) + w
    print(k, v['first'], sorted(c.items(), key=lambda x: -x[1]))
