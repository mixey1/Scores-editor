\version "2.26.0"
\language "english"

\include "./includes/header-paper.ily"

\include "includes/invention-no8-Eb-parts.ily"

\header {
  title = "Movement 1"
  composer = "Anonymous"
}

\score {
  \header {
    opus = "BWV 779 (transposed to Movement 1)"
  }
  \new PianoStaff \with {
    instrumentName = \markup \huge "Score"
  } <<
    \new Staff = "righthand" { \rightHand }
    \new Staff = "lefthand" { \clef bass \leftHand }
  >>
  \layout {}
}

\score {
  \header {
    midiOutputFile = "invention-no8-F-maj-parts-Eb-maj"
  }
  <<
    \new Staff = "righthand" { \set Staff.midiInstrument = "acoustic grand" \rightHand }
    \new Staff = "lefthand" { \set Staff.midiInstrument = "acoustic bass" \leftHand }
  >>
  \midi {
    \tempo 4 = 120
  }
}