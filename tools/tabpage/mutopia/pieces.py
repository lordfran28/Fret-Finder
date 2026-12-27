"""The pieces built from the Mutopia Project's guitar editions: where each score is, and what its page says.

ly        the score, under the Mutopia library's ftp/ folder
title     "Composer – Piece", as the library lists it;  h1, eyebrow, lede: the top of the page
how       [(heading, sentence)] for "How to play it" (a line about the hand is added from the notes themselves)
bpm       the speed of the page's sound, in quarter notes a minute (the score's own MIDI speed when left out)
unit, unit_q   the note the tempo is given in on the page and its length in quarter notes
marks_ok  the bars where a finger or string number of the edition is not followed, each explained in `relates`
cuts_ok   how many written-long notes may be cut by the next note on their string (each bar is named on the page)
"""
MUTOPIA = '/home/claude/mutopia/mp/ftp'

PIECES = {
    'sor-op35-no22': dict(
        ly='SorF/O35/sorf_op35_no22/sorf_op35_no22.ly',
        title='Sor – Study in B minor, Op. 35 No. 22', h1='Study in B minor, Op. 35 No. 22', eyebrow='24 Exercices, Op. 35',
        lede='The best known of Sor’s studies, from the set he published in 1828: a slow tune in half notes on top, a quiet broken chord under it, and a bass that hardly moves.',
        how=[('The tune', 'It is the first note of each bar and it is written to last: let it ring over the notes that follow, and play those softer.'),
             ('The bass', 'The thumb’s notes are red. The low B that opens the piece is struck once and held through two bars.')]),
    'carcassi-op60-no7': dict(
        ly='CarcassiM/O60/carcassi-op60-07/carcassi-op60-07.ly',
        title='Carcassi – Étude in A minor, Op. 60 No. 7', h1='Étude in A minor, Op. 60 No. 7', eyebrow='25 Études mélodiques et progressives, Op. 60',
        lede='The seventh of Carcassi’s twenty-five studies, and the one most players learn first: the thumb plays a bass note, and three quick notes answer it on the upper strings, four times a bar.',
        how=[('The pattern', 'Thumb, then three fingers, over and over. Where the three notes are the same note, they are played ring, middle, index on one string.'),
             ('The bass', 'The red notes are the thumb’s. They carry the tune; bring them out and keep the three notes after each one light and even.')],
        unfold=[(0, 32, 1), (32, 112, 2)], tempo_word='Allegro',
        relates=['<strong>The repeat.</strong> The edition plays the first 8 bars once and repeats the 20 that follow. Here they are written out: 48 bars, straight through.'],
        credit='typeset by Jeff Covey'),
    'aguado-study-a-minor': dict(
        ly='AguadoD/aminor-study/aminor-study.ly',
        title='Aguado – Study in A minor', h1='Study in A minor', eyebrow='Nuevo método para guitarra, part 2, exercise 10',
        lede='A singing little exercise from Aguado’s method of 1843, as printed in Paris a few years later: a bass note on each beat and three notes rocking above it.',
        how=[('The pattern', 'Thumb on the beat, then index, middle, index above it. Hold each bass note for the whole beat.'),
             ('The fingers', 'The small numbers beside the frets are Aguado’s own left-hand fingers.')],
        marks_ok=[23, 31], bpm=84,
        relates=['<strong>Bars 23 and 31.</strong> The edition marks the high D near the end of the bar for the 5th string, where that note can’t be reached; its typesetter notes that the old print is unclear at this spot. The page plays it on the 2nd string at the 3rd fret, with the 4th finger the print gives.'],
        credit='typeset by Glen Larsen from the Paris print of Schonenberger (about 1846)'),
    'sor-op35-no1': dict(
        ly='SorF/O35/sorf_op35_no1/sorf_op35_no1.ly',
        title='Sor – Study in C, Op. 35 No. 1', h1='Study in C, Op. 35 No. 1', eyebrow='24 Exercices, Op. 35',
        lede='The first of the twenty-four: two voices in plain quarter and half notes, a tune above and a bass below, each as simple as it can be.',
        how=[('Two voices', 'The upper line sings and the red notes answer under it. Hold every half note for its two beats while the other voice moves.'),
             ('The fingers', 'The small numbers are the edition’s left-hand fingers; they keep the hand still.')],
        bpm=112, tempo_word='Andante', key='C major'),
    'sor-op35-no2': dict(
        ly='SorF/O35/sorf_op35_no2/sorf_op35_no2.ly',
        title='Sor – Study in C, Op. 35 No. 2', h1='Study in C, Op. 35 No. 2', eyebrow='24 Exercices, Op. 35',
        lede='A small dance in three, each bar begun by the note before it. The tune is on top, the bass under it, and now and then a third note between them.',
        how=[('The lilt', 'Three eighth notes to the bar, the first a little heavier. Every phrase starts on the last eighth of a bar.'),
             ('The fingers', 'The small numbers are the edition’s left-hand fingers.')],
        bpm=92, unit='♪', unit_q=0.5, tempo_word='Andantino', key='C major'),
    'sor-op6-no1': dict(
        ly='SorF/O6/sorf-op6n01/sorf-op6n01.ly',
        title='Sor – Study in D, Op. 6 No. 1', h1='Study in D, Op. 6 No. 1', eyebrow='12 Études, Op. 6',
        lede='The first of Sor’s twelve studies of about 1815, the fourth in Segovia’s well-known selection: a bass line that walks in quarter notes while two upper strings keep answering together off the beat.',
        how=[('Bass and answer', 'The thumb plays on the beat; the two upper notes come together between the beats. Keep the bass moving like a tune and the answers soft.')],
        cuts_ok=1, credit='typeset by Glen Larsen from N. Simrock’s Berlin print (plate 9106)'),
    'sor-op6-no5': dict(
        ly='SorF/O6/sorf-op6n05/sorf-op6n05.ly',
        title='Sor – Study in C, Op. 6 No. 5', h1='Study in C, Op. 6 No. 5', eyebrow='12 Études, Op. 6',
        lede='The fifth of the twelve studies: slow broken chords, two bass notes and then four quick notes on the upper strings, twice in every bar.',
        how=[('The chords', 'Set the whole chord before its first note and keep the fingers down, so the six notes ring together.')],
        credit='typeset by Glen Larsen from N. Simrock’s Berlin print (plate 9106)'),
    'sor-op60-no1': dict(
        ly='SorF/O60/sor_op60-01/sor_op60-01.ly',
        title='Sor – Lesson in C, Op. 60 No. 1', h1='Lesson in C, Op. 60 No. 1', eyebrow='25 Leçons progressives, Op. 60',
        lede='The first lesson of Sor’s introduction to the guitar: one note at a time in plain quarter notes, with a chord to close each half.',
        how=[('One line', 'A single line of quarter notes. Alternate two right-hand fingers and keep every note the same length.')],
        bpm=120, credit='typeset by Fabrice De Volder'),
    'sor-op60-no2': dict(
        ly='SorF/O60/sor_op60-02/sor_op60-02.ly',
        title='Sor – Lesson in C, Op. 60 No. 2', h1='Lesson in C, Op. 60 No. 2', eyebrow='25 Leçons progressives, Op. 60',
        lede='The second lesson: still one line, now in three, with a few eighth notes among the quarters.',
        how=[('One line', 'Three beats to the bar. The eighth notes go two to a beat; nothing else changes.')],
        bpm=108, credit='typeset by Fabrice De Volder'),
    'sor-op60-no3': dict(
        ly='SorF/O60/sor_op60-03/sor_op60-03.ly',
        title='Sor – Lesson in C, Op. 60 No. 3', h1='Lesson in C, Op. 60 No. 3', eyebrow='25 Leçons progressives, Op. 60',
        lede='The third lesson stays on the lower strings: a single line that the thumb can play from beginning to end.',
        how=[('The low strings', 'Nearly all of it lies on the three bass strings. Play it with the thumb, or with two fingers in turn.')],
        bpm=112, credit='typeset by Fabrice De Volder'),
    'sor-op60-no4': dict(
        ly='SorF/O60/sor_op60-04/sor_op60-04.ly',
        title='Sor – Lesson in C minor, Op. 60 No. 4', h1='Lesson in C minor, Op. 60 No. 4', eyebrow='25 Leçons progressives, Op. 60',
        lede='The fourth lesson: one line in three, with a dotted, skipping rhythm, and each half begun on the beat before the bar.',
        how=[('The rhythm', 'The dotted eighth takes three quarters of the beat and the sixteenth after it is quick. Count it before you play it.')],
        bpm=92, key='C minor', credit='typeset by Fabrice De Volder'),
    'sor-op60-no8': dict(
        ly='SorF/O60/sor_op60-08/sor_op60-08.ly',
        title='Sor – Lesson in C, Op. 60 No. 8', h1='Lesson in C, Op. 60 No. 8', eyebrow='25 Leçons progressives, Op. 60',
        lede='The eighth lesson: chords taken apart slowly, the bass note first and the upper notes after it, each one held while the next sounds.',
        how=[('The chords', 'Leave each finger down after its note, so the whole chord is ringing by the end of the bar.')],
        bpm=104),
    'sor-op60-no9': dict(
        ly='SorF/O60/sor_op60-09/sor_op60-09.ly',
        title='Sor – Lesson in C, Op. 60 No. 9', h1='Lesson in C, Op. 60 No. 9', eyebrow='25 Leçons progressives, Op. 60',
        lede='The ninth lesson: the open G string sounds between the notes of the tune, so the hand always has time to find the next one.',
        how=[('The open G', 'The same open string comes back after each note of the tune. Play it softer than the notes around it.')],
        bpm=104),
    'sor-op60-no10': dict(
        ly='SorF/O60/sor_op60-10/sor_op60-10.ly',
        title='Sor – Lesson in C, Op. 60 No. 10', h1='Lesson in C, Op. 60 No. 10', eyebrow='25 Leçons progressives, Op. 60',
        lede='The tenth lesson: one line of eighth notes that falls across the strings and climbs back, begun on the last beat of a bar.',
        how=[('One line', 'Where the notes lie on different strings, let each ring into the next.')],
        bpm=96),
    'sor-op60-no12': dict(
        ly='SorF/O60/sor_op60-12/sor_op60-12.ly',
        title='Sor – Lesson in G, Op. 60 No. 12', h1='Lesson in G, Op. 60 No. 12', eyebrow='25 Leçons progressives, Op. 60',
        lede='The twelfth lesson, in G: a light tune in two with a second note under many of its beats, begun on the last eighth of a bar.',
        how=[('Two parts', 'Two beats to the bar. The thumb’s notes are red; keep them steady and let the tune run above.')],
        bpm=84),
    'sor-op60-no13': dict(
        ly='SorF/O60/sor_op60-13/sor_op60-13.ly',
        title='Sor – Lesson in C, Op. 60 No. 13', h1='Lesson in C, Op. 60 No. 13', eyebrow='25 Leçons progressives, Op. 60',
        lede='The thirteenth lesson: pairs of notes moving together in eighth notes, two beats to the bar.',
        how=[('Two notes at a time', 'Most eighth notes are a pair, the thumb and a finger together. Move both left-hand fingers at the same moment.')],
        bpm=80),
    'carcassi-op60-no8': dict(
        ly='CarcassiM/O60/carcassi-op60-08/carcassi-op60-08.ly',
        title='Carcassi – Étude in E, Op. 60 No. 8', h1='Étude in E, Op. 60 No. 8', eyebrow='25 Études mélodiques et progressives, Op. 60',
        lede='The eighth study, in E major: a bass note on each beat and three quick notes after it.',
        how=[('The pattern', 'Thumb on the beat, then three fingers. The red notes are the thumb’s; hold each for its whole beat.')],
        unfold=[(0, 16, 2), (16, 48, 2)], tempo_word='Moderato',
        relates=['<strong>The repeats.</strong> The edition repeats its first 8 bars and then its last 16. Here both are written out: 48 bars, straight through.'],
        bpm=60, credit='typeset by Jeff Covey'),
}
