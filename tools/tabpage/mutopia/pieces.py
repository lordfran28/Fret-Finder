"""The pieces built from the Mutopia Project's guitar editions: where each score is, and what its page says.

ly        the score, under the Mutopia library's ftp/ folder
title     "Composer – Piece", as the library lists it;  h1, eyebrow, lede: the top of the page
how       [(heading, sentence)] for "How to play it" (a line about the hand is added from the notes themselves)
bpm       the speed of the page's sound, in quarter notes a minute (the score's own MIDI speed when left out)
unit, unit_q   the note the tempo is given in on the page and its length in quarter notes
marks_ok  the bars where a finger or string number of the edition is not followed, each explained in `relates`
subs      [(old, new)] put right in the working copy of the score before LilyPond reads it (never a note; each is explained here)
midi_late [(beat, ticks)] where LilyPond's own MIDI says it went back in time and runs late from there on
ornaments_ok   the score's ornaments are not played (the page lists their bars)
unfold    [(from beat, to beat, times)] where the repeats are in a voice of their own
close_gaps    the engraving fills the bar before a repeated upbeat with a rest and plays the upbeat too: the silence is taken out
tuning    'dropD' when the 6th string goes down to D
lifts_ok  how many held notes may be let go because the hand has to be elsewhere (the bars are named on the page)
cuts_ok   how many written-long notes may be cut by the next note on their string (each bar is named on the page)
"""
import re

MUTOPIA = '/home/claude/mutopia/mp/ftp'

ONCE = [(re.compile(r'\\repeat\s+volta\s+2\s*\{'), '{')]
ENDINGS = [(re.compile(r'\\alternative\s*\{'), '{')]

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

    # 28 December 2026.   ONCE: the repeats stand in one voice only, so played out the voices would come apart. The score is
    # read once through, with the endings one after the other, and written out here from the sections (`unfold`).
    'tarrega-capricho-arabe': dict(
        ly='TarregaF/capricho-arabe/capricho-arabe.ly', tuning='dropD', key='D minor, with a middle part in D major',
        # the middle voice of the engraving counts the repeated opening once; its rests get the same repeat as the other two voices
        subs=[('s2.*8 |', '\\repeat volta 2 { s2.*4 | } s2.*4 |')], midi_late=[(32.9, 8)], lifts_ok=8, cuts_ok=2, marks_ok=[73],
        title='Tárrega – Capricho Árabe', h1='Capricho Árabe', eyebrow='Serenata, 1892',
        lede='Tárrega’s serenade: a free opening that falls down the neck, a bass figure in D minor that sets the pace, and then a long singing tune over it, first dark, then in D major.',
        how=[('The opening', 'The first twelve bars are out of time. Take them slowly and let each run come to rest on its last note.'),
             ('The bass', 'From bar 13 the thumb plays D, F, E, A, one to a beat, and it hardly ever stops. Learn it by itself; the tune sits on top of it.'),
             ('The quick small notes', 'They lean on the note after them. Play them just before the beat and slur them with the left hand.'),
             ('Fingers and strings', 'The small numbers are the edition’s left-hand fingers. Most of the tune stays on the first two strings, high on the neck.')],
        relates=['<strong>Harmonics.</strong> Bar 1 and its repeat, bar 5, are harmonics over the 7th fret; so are the high A in the bass of bar 41 and the bass E on the third beat of bar 51. The last chord, bar 73, is harmonics over the 12th fret of the open strings shown. The page shows where to touch and plays the plain notes.',
                 '<strong>Bar 73.</strong> The edition marks the lowest D for the 4th string, which has no note so low; it is the open 6th string.',
                 '<strong>The quick small notes.</strong> The page plays them right before the note they belong to, taking their time from the note before.'],
        credit='typeset by Glen Larsen and Franck Decrock from the print of Antich y Tena, Valencia (1892)'),
    'tarrega-claro-de-luna': dict(
        ly='TarregaF/claro-de-luna/claro-de-luna.ly', tuning='dropD', bpm=54, tempo_word='Adagio', key='D minor',
        # the engraving's own command for writing "C.3" over a barre no longer reads in today's LilyPond; it prints words, not notes
        subs=[(re.compile(r'\ncapo =\n.*?\n   #\}\)\n', re.S), '\n'), (re.compile(r'\\capo\d+\s*\{'), '{')], lifts_ok=4, marks_ok=[8],
        title='Tárrega – Claro de luna (Beethoven)', h1='Claro de luna', eyebrow='Beethoven’s Moonlight Sonata, first movement, set for guitar by Tárrega',
        lede='The first movement of the Moonlight Sonata in Tárrega’s setting, moved to D minor so the low string, let down to D, can carry Beethoven’s bass.',
        how=[('Three layers', 'A long bass note, three even notes to every beat, and from the end of bar 5 the tune above. The triplets are the quietest of the three.'),
             ('The tune', 'It comes in on a short note and a long one, on the same pitch. Give the long one all its length.'),
             ('The bass', 'Let each bass note ring until the next one. The low D is the open 6th string.')],
        relates=['<strong>Bar 8.</strong> The edition marks the low C for the 4th string, which has no note so low; the page plays it on the 5th string, 3rd fret.',
                 '<strong>The barres.</strong> The edition writes C.3, C.5 and so on over the bars it holds with a barre. The page doesn’t print them, but the frets are the same.']),
    'milan-pavana-2': dict(
        ly='MilanL/milan-pavan2/milan-pavan2.ly', unfold=[(0, 144, 2)], bpm=150, unit='half note', unit_q=2.0, key='D major',
        title='Milán – Pavana II', h1='Pavana II', eyebrow='for vihuela, from the time of El Maestro (1536)',
        lede='A slow court dance by Luis Milán, who sang to his own vihuela. Full chords, with short runs that lead from one to the next.',
        how=[('The pace', 'Three slow beats to the bar, like walking. The chords fall on the beats; the runs fill the way between them.'),
             ('The voices', 'Hold each chord while the quarter notes move, so nothing goes dry under them.')],
        relates=['<strong>The repeat.</strong> The edition repeats the whole pavane. Here it is written out: 48 bars, straight through.'],
        credit='typeset by Jeff Covey; the edition does not name the print it was taken from'),
    'sanz-preludio': dict(
        ly='SanzG/sanz-1/sanz-1.ly', bpm=92, key='E minor',
        title='Sanz – Preludio', h1='Preludio', eyebrow='Spanish baroque guitar',
        lede='A prelude in broken chords by Gaspar Sanz. The harmony moves a step at a time, and the top and bottom notes of each figure make two tunes that answer each other.',
        how=[('The figure', 'Four eighth notes to a chord, thumb first. Keep the fingers down until the chord changes.'),
             ('The bass', 'The red notes go down by step for bars at a time. Bring them out a little.')],
        credit='typeset by Stan Sanderson; the edition does not name the print it was taken from'),
    'greensleeves': dict(
        ly='Traditional/Greensleaves/Greensleaves.ly', bpm=126, key='A minor', tempo_word='Andante',
        title='Traditional – Greensleeves', h1='Greensleeves', eyebrow='English, 16th century',
        lede='The old English song in A minor, as plainly as it can be set: the tune on top and one bass note to a bar, sometimes two.',
        how=[('The tune', 'It is a song, so breathe where the words would. Two bars make one swing.'),
             ('The bass', 'One red note to most bars. Hold it until the next one comes.')],
        credit='typeset by Aaron Fontaine'),
    'bach-bwv-1006a-gavotte': dict(
        ly='BachJS/BWV1006a/bwv-1006a_3g/bwv-1006a_3g.ly', ornaments_ok=True, bpm=132, unit='half note', unit_q=2.0, tempo_word='Allegretto',
        title='Bach – Gavotte en Rondeau, BWV 1006a', h1='Gavotte en Rondeau, BWV 1006a', eyebrow='Suite in E major',
        lede='The gavotte everyone knows from the E major suite: a cheerful tune of eight bars that keeps coming home, with something new each time in between.',
        how=[('The tune that returns', 'Learn the first eight bars well. They come back again and again, on the same strings and frets every time.'),
             ('The step', 'A gavotte starts in the middle of a bar: two light quarter notes, then the weight on the next downbeat.')],
        credit='set for guitar and typeset by Hajo Dezelski from the Bach-Gesellschaft edition, volume 42'),
    'bach-bwv-1006a-gigue': dict(
        ly='BachJS/BWV1006a/bwv-1006a_7g/bwv-1006a_7g.ly', close_gaps=True, cuts_ok=4, bpm=93, unit='♩.', unit_q=1.5, tempo_word='Allegro',
        title='Bach – Gigue, BWV 1006a', h1='Gigue, BWV 1006a', eyebrow='Suite in E major',
        lede='The last dance of the E major suite: one quick line that runs up and down the strings, with a few bass notes to hold it to the ground.',
        how=[('One line', 'Play it slowly until it is even. It wants lightness more than speed.'),
             ('The bass', 'The red notes are few. Place them like footsteps and let them ring.')],
        relates=['<strong>The repeats.</strong> Each half begins with one eighth note before the bar. The edition leaves an eighth of silence as well before every return; the page goes straight on, so the dance doesn’t stumble.'],
        credit='set for guitar and typeset by Hajo Dezelski from the Bach-Gesellschaft edition, volume 42'),
    'mertz-etude-a-minor': dict(
        ly='MertzJK/mertz_etude/mertz_etude.ly', tempo_word='Allegro',
        title='Mertz – Étude in A minor', h1='Étude in A minor', eyebrow='Romantic guitar, Vienna',
        lede='Sixteen bars of rolling broken chords in A minor, quick but light, with the top note of each wave making a small tune.',
        how=[('The wave', 'From the bass string up and back. Set the whole chord first, then let the right hand run through it.'),
             ('The top', 'The highest notes are the tune. Everything under them stays soft.')],
        credit='typeset by Emre Akbas; the edition does not name the print it was taken from'),
    'mertz-cantabile': dict(
        ly='MertzJK/guitar-skole-no-12/guitar-skole-no-12-lys/guitar-skole-no-12.ly', key='D major', bpm=72, tempo_word='Cantabile',
        title='Mertz – Cantabile in D', h1='Cantabile in D', eyebrow='from A. Eggers’s Guitar-Skole',
        lede='A little song without words by Mertz, sixteen bars long. The tune climbs to the 10th fret of the high string and comes down again over open basses.',
        how=[('The tune', 'Sing it once before you play it. The leap up in the second bar is a voice reaching, so take a little time.'),
             ('The fingers', 'The small numbers are the edition’s left-hand fingers.')],
        credit='typeset by Louie van Bommel from A. Eggers’s Guitar-Skole (Royal Library, Copenhagen)'),
    'mertz-adagio': dict(
        ly='MertzJK/guitar-skole-no-09/guitar-skole-no-09-lys/guitar-skole-no-09.ly', key='E minor', bpm=66, tempo_word='Adagio',
        title='Mertz – Adagio in E minor', h1='Adagio in E minor', eyebrow='from A. Eggers’s Guitar-Skole',
        lede='A slow, sad tune in E minor over the open low string, with one long run down to the bottom of the guitar before it comes back.',
        how=[('The chords', 'The tune’s first note comes with a chord under it. Let the chord be softer than the note on top.'),
             ('The run', 'In bar 12 the line falls from the first string to the sixth. Slow down toward the end of it.')],
        credit='typeset by Louie van Bommel from A. Eggers’s Guitar-Skole (Royal Library, Copenhagen)'),
    'coste-menuet': dict(
        ly='CosteN/guitar-skole-no-10/guitar-skole-no-10-lys/guitar-skole-no-10.ly', key='E minor', bpm=108, tempo_word='Menuett',
        title='Coste – Menuet in E minor', h1='Menuet in E minor', eyebrow='an old minuet, from A. Eggers’s Guitar-Skole',
        lede='A minuet of the 17th century that Napoléon Coste set for guitar: sixteen bars, two voices, nothing wasted.',
        how=[('Two voices', 'A tune and a bass. The bass moves mostly once or twice a bar; hold it under the tune.'),
             ('The fingers', 'The small numbers are the edition’s left-hand fingers.')],
        credit='typeset by Louie van Bommel from A. Eggers’s Guitar-Skole (Royal Library, Copenhagen)'),
    'coste-gavotte': dict(
        ly='CosteN/guitar-skole-no-24/guitar-skole-no-24-lys/guitar-skole-no-24.ly', key='D minor', bpm=104, tempo_word='Gavotte',
        title='Coste – Gavotte in D minor', h1='Gavotte in D minor', eyebrow='an old gavotte, from A. Eggers’s Guitar-Skole',
        lede='Another dance of the 17th century in Coste’s setting: a grave little tune in D minor with a bass that walks under it.',
        how=[('The step', 'It starts in the middle of the bar. The weight falls on the downbeat after it.'),
             ('The fingers', 'The small numbers are the edition’s left-hand fingers.')],
        credit='typeset by Louie van Bommel from A. Eggers’s Guitar-Skole (Royal Library, Copenhagen)'),
    'carulli-andante-grazioso': dict(
        ly='CarulliF/guitar-skole-no-13/guitar-skole-no-13-lys/guitar-skole-no-13.ly', key='D major', tempo_word='Andante grazioso',
        title='Carulli – Andante grazioso in D', h1='Andante grazioso in D', eyebrow='from A. Eggers’s Guitar-Skole',
        lede='A graceful tune in D major by Carulli, over open basses, that goes away to A in the middle and comes home again.',
        how=[('The tune', 'The three repeated notes at the start of a bar lead to the next one. Don’t play them all the same.'),
             ('The bass', 'Nearly every bass note is an open string, so the left hand is free for the tune.')],
        credit='typeset by Louie van Bommel from A. Eggers’s Guitar-Skole (Royal Library, Copenhagen)'),
    'sor-op35-no17': dict(
        ly='SorF/O35/sorf_op35_no17/sorf_op35_no17.ly', bpm=84, cuts_ok=2, marks_ok=[30],
        title='Sor – Study in D, Op. 35 No. 17', h1='Study in D, Op. 35 No. 17', eyebrow='24 Exercices, Op. 35',
        lede='A tune in long and short notes with broken chords moving quietly inside it. Segovia chose it as the sixth of his twenty.',
        how=[('The tune', 'The top notes are the song. The notes between them are there to keep it warm.'),
             ('The fingers', 'The small numbers are the edition’s left-hand fingers.')]),
    'sor-op35-no18': dict(
        ly='SorF/O35/sorf_op35_no18/sorf_op35_no18.ly', bpm=66, marks_ok=[10, 26, 27],
        title='Sor – Study in E minor, Op. 35 No. 18', h1='Study in E minor, Op. 35 No. 18', eyebrow='24 Exercices, Op. 35',
        lede='A quiet Andantino in E minor. The bass and the tune start each bar, and two upper strings rock between them.',
        how=[('The rocking notes', 'They are the accompaniment. Keep them even and well under the tune.'),
             ('The fingers', 'The small numbers are the edition’s left-hand fingers.')]),
    'sor-op6-no2': dict(
        ly='SorF/O6/sorf-op6n02/sorf-op6n02.ly', bpm=84, cuts_ok=4, once=True, subs=ONCE, unfold=[(0, 32, 2), (32, 64, 2)],
        title='Sor – Study in A, Op. 6 No. 2', h1='Study in A, Op. 6 No. 2', eyebrow='12 Études, Op. 6',
        lede='The third in Segovia’s selection: chords on the beat with the note between them played off the beat, so that three voices move like a small choir.',
        how=[('The voices', 'Listen to the top line first, then to the one under it. Move only the fingers that have to move.'),
             ('The off-beats', 'They are lighter than the notes on the beat.')],
        relates=['<strong>The repeats.</strong> The edition repeats each half. Here they are written out: play straight down the page.']),
    'sor-op29-no13': dict(
        ly='SorF/O29/o29-13/o29-13.ly', bpm=40, credit='typeset by Steve Shorter from a library copy of the old print', cuts_ok=2, tempo_word='Andante lento',
        title='Sor – Study in B♭, Op. 29 No. 13', h1='Study in B♭, Op. 29 No. 13', eyebrow='12 Études, Op. 29',
        lede='A slow study in B flat, nearly all of it held with barres: the tune on top, the bass below, and a soft pulse of notes between. Segovia put it next to last in his twenty.',
        how=[('The barre', 'Most bars are one closed shape. Lay the first finger down, then the rest, and leave them until the harmony moves.'),
             ('The tune', 'It is the top note on each beat. The inner notes breathe under it.')]),
    'sor-op2-no4': dict(
        ly='SorF/O2/sor_op2_nr4/sor_op2_nr4.ly', key='C major', bpm=96, tempo_word='Menuetto',
        title='Sor – Minuet in C, Op. 2 No. 4', h1='Minuet in C, Op. 2 No. 4', eyebrow='Six Divertissements, Op. 2',
        lede='A bright minuet in C from Sor’s second set of divertissements, in chords that climb to the 10th fret and come easily down.',
        how=[('The step', 'Three beats, the first with the weight. The upbeat chords lead into it.'),
             ('The chords', 'Three voices move together. Look for the finger that can stay down from one chord to the next.')]),
    'giuliani-op50-no13': dict(
        ly='GiulianiM/O50/giuliani-op50n13/giuliani-op50n13.ly', bpm=92, credit='typeset by Stephen Rhen from a print in the Music Library of Sweden', tempo_word='Andante',
        title='Giuliani – Study in A minor, Op. 50 No. 13', h1='Study in A minor, Op. 50 No. 13', eyebrow='Le Papillon, Op. 50',
        lede='Eleven bars from Giuliani’s Papillon: one broken-chord figure all the way, dark and even, with the bass turning over at the end of each bar.',
        how=[('The pattern', 'The third string comes back between all the others. Keep it soft.'),
             ('The bass', 'The red notes at the end of a bar walk into the next one. That is where the tune is.')]),
    'giuliani-op59-no13': dict(
        ly='GiulianiM/O59/giuliani-op59n13/giuliani-op59n13.ly', bpm=66,
        title='Giuliani – Andantino in E minor, Op. 59 No. 13', h1='Andantino in E minor, Op. 59 No. 13', eyebrow='16 Studies, Op. 59',
        lede='A gentle Andantino in E minor: a slow tune on the first string, and the open B under it on every off-beat.',
        how=[('The open B', 'It sounds after every note of the tune. Play it as if from another room.'),
             ('The tune', 'It is all on the first string, so you can hear it like a voice.')]),
    'carcassi-op60-no16': dict(
        ly='CarcassiM/O60/carcassi-op60-16/carcassi-op60-16.ly', bpm=84, cuts_ok=2, once=True, subs=ONCE + ENDINGS, unfold=[(0, 32, 2), (32, 80, 1), (32, 76, 1), (80, 84, 1)],
        title='Carcassi – Étude in F, Op. 60 No. 16', h1='Étude in F, Op. 60 No. 16', eyebrow='25 Études mélodiques et progressives, Op. 60',
        lede='A song in F major: long notes on top and soft repeated chords under them, the way a pianist would accompany a singer.',
        how=[('The song', 'Each long note has to last over the chords after it. Play it firmly and the chords softly.'),
             ('The fingers', 'The small numbers are the edition’s left-hand fingers.')],
        relates=['<strong>The repeats.</strong> The edition repeats both halves, the second with a new last bar. Here they are written out: play straight down the page.']),
    # Horetzky's little settings of songs people know. He was born in Poland in 1796, studied with Giuliani in Vienna and died in Edinburgh.
    'horetzky-last-rose': dict(
        ly='HoretzkyF/horetzky4/horetzky4.ly', bpm=63, tempo_word='Slowly', title='Horetzky – The Last Rose of Summer', h1='The Last Rose of Summer', eyebrow='60 National Airs, No. 4',
        lede='The Irish air that Thomas Moore gave his words to, set for one guitar by Felix Horetzky, who studied with Giuliani and settled in Edinburgh.',
        how=[('The song', 'If you know the words, play it as you would sing them, and wait on the held note.'),
             ('The small notes', 'The quick ones in front of a note are played just before it, light and out of the way.')],
        credit='typeset by Stan Sanderson from “60 National Airs of Different Nations”, Chappell, London (Boije collection 268)'),
    'horetzky-auld-lang-syne': dict(
        ly='HoretzkyF/horetzky31/horetzky31.ly', title='Horetzky – Auld Lang Syne', h1='Auld Lang Syne', eyebrow='60 National Airs, No. 31', bpm=66, tempo_word='Andante',
        lede='The song everyone sings at midnight, set for guitar in D by Felix Horetzky, with the tune in thirds and sixths and a bass that moves.',
        how=[('Two and three notes', 'The tune is always the highest note. The notes with it are there to warm it.'),
             ('The bass', 'The red notes walk between the chords. Let them be heard.')],
        credit='typeset by Stan Sanderson from “60 National Airs of Different Nations”, Chappell, London (Boije collection 268)'),
    'horetzky-sicilian-mariners': dict(
        ly='HoretzkyF/horetzky30/horetzky30.ly', bpm=66, tempo_word='Andante', title='Horetzky – Sicilian Mariners’ Hymn', h1='Sicilian Mariners’ Hymn', eyebrow='60 National Airs, No. 30',
        lede='The tune known as O Sanctissima, in A major, in Horetzky’s setting: a hymn in thirds over open basses.',
        how=[('The thirds', 'Two fingers move together up and down the same two strings. Slide the shape rather than lifting it.'),
             ('The bass', 'The open A and E ring through. Don’t cut them.')],
        credit='typeset by Stan Sanderson from “60 National Airs of Different Nations”, Chappell, London (Boije collection 268)'),
    'horetzky-la-biondina': dict(
        ly='HoretzkyF/horetzky59/horetzky59.ly', bpm=81, unit='♩.', unit_q=1.5, tempo_word='Andantino', title='Horetzky – La biondina in gondoleta', h1='La biondina in gondoleta', eyebrow='60 National Airs, No. 59: Venetian air',
        lede='The old Venetian boat song about a blonde girl asleep in a gondola, in D major, in thirds and sixths that rock like the water.',
        how=[('The rocking', 'Six eighth notes to the bar, in two slow swings.'),
             ('The thirds', 'They lie high on the first two strings, around the 7th fret, with the basses open under them.')],
        credit='typeset by Stan Sanderson from “60 National Airs of Different Nations”, Chappell, London (Boije collection 268)'),
    # its own commit: the site's older Romance came from a file that was played in freely, so its bars are only approximate
    'romance-anonimo-score': dict(
        ly='Anonymous/spanish-romance/spanish-romance.ly', unfold=[(0, 48, 2), (48, 96, 2)], cuts_ok=2, bpm=88, key='E minor, then E major', tempo_word='Andante',
        title='Anonymous – Spanish Romance (in 3/4, from the score)', h1='Spanish Romance', eyebrow='Romance anónimo',
        lede='The romance every guitarist learns: a tune on the first string, two notes answering under it, and one bass note to the bar. First in E minor, then in E major.',
        how=[('The tune', 'It is the first of every three notes, always on the first string with the ring finger. The two after it are softer.'),
             ('The bass', 'One red note a bar. Let it ring to the end.')],
        relates=['<strong>The repeats.</strong> The edition repeats each part. Here they are written out: 64 bars, straight through. Many players go back to the first part at the end.'],
        credit='typeset by Jeff Covey from a manuscript'),
}
