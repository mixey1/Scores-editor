\version "2.24.0"
\language "english"

\include "includes/header-paper.ily"

\header {
  title = "Score: invention-no8-F-maj-parts (2 parts)"
  composer = "Anonymous"
}

\score {
  \header {
  }
  \new PianoStaff \with {
    instrumentName = \markup \huge "Score"
  } <<
    \new Staff = "righthand" {} {rightHand}
    \new Staff = "lefthand" {clef = "bass"} {leftHand}
  >>
  \layout {}
}


\score {
  \header {
    midiOutputFile = "invention-no8-F-maj-parts-Eb-maj"
  }
  <<
    \new Staff = "righthand" { \set Staff.midiInstrument = "acoustic grand" rightHand }
    \new Staff = "lefthand" { \set Staff.midiInstrument = "acoustic bass" clef = "bass" leftHand }
  >>
  \midi {
    \tempo 4 = 120
  }
}