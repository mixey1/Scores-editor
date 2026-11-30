%...+....1....+....2....+....3....+....4....+....5....+....6....+....7....+....

\version "2.26.0"
\language "english"

\include "global-variables.ily"

% Четырехголосный хорал (SATB)
soprano = \relative c'' {
  \time 4/4
  \key g \major
  c4 d e f | g2 g' | a4 b c d | e2 e |
}

alto = \relative c' {
  \time 4/4
  \key g \major
  e4 g c d | e2 e | d4 c b a | g2 g |
}

tenor = \relative c {
  \time 4/4
  \key g \major
  g4 b d e | g,2 g | g4 fis e d | c2 c |
}

bass = \relative c {
  \clef bass
  \time 4/4
  \key g \major
  g4 d' b g | e2 e | a4 e c a | d2 d |
}

chorusMusic = 
\score { 
  \header {
    opus = "SATB Chorale"
  }
  \new ChoirStaff <<
    \new Staff = "sopran" { \soprano }
    \new Staff = "alto" { \alto }
    \new Staff = "tenor" { \tenor }
    \new Staff = "bass" { \clef bass \bass }
  >>
  \layout {}
}

chorusMidi = 
\score { 
  \header {
    midiOutputFile = "choral-test"
  }
  <<
    \new Staff { \set Staff.midiInstrument = #"flute" \soprano }
    \new Staff { \set Staff.midiInstrument = #"clarinet" \alto }
    \new Staff { \set Staff.midiInstrument = #"cello" \tenor }
    \new Staff { \set Staff.midiInstrument = #"double bass" \clef bass \bass }
  >>
  \midi { \tempo 4 = 100 }
}
