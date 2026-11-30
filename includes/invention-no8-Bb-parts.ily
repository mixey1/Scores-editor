%...+....1....+....2....+....3....+....4....+....5....+....6....+....7....+....

\version "2.26.0"
\language "english"

%...+....1....+....2....+....3....+....4....+....5....+....6....+....7....+....

\version "2.26.0"

fermataOverBarline = {
  \override Score.TextMark.self-alignment-X = #CENTER
  \textEndMark \markup { \musicglyph "scripts.ufermata" }
}

fermataUnderBarline = {
  \tweak direction #DOWN
  \textEndMark \markup { \musicglyph "scripts.dfermata" }
}

upperMidiInstrument = {
  \set Staff.midiInstrument = #"acoustic grand"
}

lowerMidiInstrument = {
  \set Staff.midiInstrument = #"acoustic grand"
}

\version "2.26.0"

%%%
%%% midi-title.ily - Create custom MIDI file names
%%%

%%% Usage

%{

%%% ...-1-Movement 1.midi
\score {
  \header {
    midititle = "Movement 1"
  }
  c
  \midi { }
}

%%% ...-2-Movemet 2.midi
\score {
  \header {
    title = "Movement 2"
  }
  d
  \midi { }
}

%%% completelyDifferentFile.midi
\score {
  \header {
    midiOutputFile = "invention-no8-Bb"
  }
  d
  \midi { }
}

%%% ...-4-mmt3.midi
\score {
  \header {
    title = "Movement 3"
    midiOutputSuffix = "mmt3"
  }
  d
  \midi { }
}

%%% ...-5.midi
\score {
  \header {
    title = "Movement 4"
    midiOutputSuffix = ""
  }
  d
  \midi { }
}

%}

%%% Create a binding to current module so we can get back there
#(module-define! (resolve-module '(lily)) 'mod (current-module))

%%% Change to lily module
#(set-current-module (resolve-module '(lily)))

% New convenience function to obtain midiOutputFile property from header
#(define (midi-filename-from-headers headers)
   (let ((f (ly:modules-lookup headers 'midiOutputFile)))
     (if f (markup->string f) #f)))

% New convenience function to obtain midiOutputSuffix property from header
#(define (midi-suffix-from-headers headers)
   (let ((f (ly:modules-lookup headers 'midiOutputSuffix)))
     (if f (markup->string f) #f)))

#(define-public (write-performances-midis performances basename . rest)
  (let* ((midi-ext (ly:get-option 'midi-extension))
         (n (length performances))                                      ; change: calculate highest number of digits
         (ndigits (1+ (floor (log10 n)))))                              ; used for padding counts
    (let
        loop
      ((perfs performances)
       (count (if (null? rest) 0 (car rest))))
      (if (pair? perfs)
          (let* ((perf (car perfs))
                 (performance-name (performance-name-from-headers       ; change: previously done directly in format,
                                    (ly:performance-headers perf)))     ; now we need this multiple times
                 (midi-filename (midi-filename-from-headers             ; this is new
                                 (ly:performance-headers perf)))
                 (midi-suffix (midi-suffix-from-headers                 ; this is new
                                 (ly:performance-headers perf)))
                 (suffix (or midi-suffix performance-name)))            ; this is new
            (ly:performance-write
             perf
             (if midi-filename                                          ; New case if midiOutputFile is specified            
                 (format #f "~a.~a" midi-filename midi-ext)             ; new branch then use this given file
                 (if (> n 1)                                            ; change from (> count 0) (so first file will also get count)
                     (if (equal? suffix "")                             ; New case if suffix is not specified
                         ((@ (ice-9 format) format)                     ; change: use ice-9 format to allow for variable padding
                          #f "~a-~v,'0d.~a" basename ndigits (1+ count) midi-ext) ; change: use ice-9 format to allow for variable padding, start count with 1
                         ((@ (ice-9 format) format)                     ; New branch if suffix is specified use suffix
                          #f "~a-~v,'0d-~a.~a"
                          basename ndigits (1+ count) suffix midi-ext))
                     (format #f "~a.~a" basename midi-ext)))
             performance-name)
            (loop (cdr perfs) (1+ count)))))))

%%% Done, change back to correct module
#(set-current-module mod)


% === Глобальный блок (ключ, размер, стиль) ===
global = {
  \time 3/4
  \key f \major
  \accidentalStyle piano
}

% === ПРАВАЯ РУКА (верхний голос) ===
rightHand = \transpose f' bf \relative f' {
  \global
  \set Score.tempoHideNote = ##t
  r8 f8 a f c' f, |
  f'8 e16 d  c d c bf  a bf a g |
  \parenthesize f8 a c a f' c |
  \repeat unfold 3 { a'16 c bf c } |
  \repeat unfold 3 { f,16 a g a } |
  \repeat unfold 3 { d,16 f e f } |
  b,8 g d' b f' d |
  g16 a g f  e f e d  c d c bf |
  
  \barNumberCheck 9
  a8 d16 c  b c b a  g a g f |
  e16 f e d  c8 c'16 b c8 e, |
  f8 c' e, c' d, b' |
  c4 r r |
  r8 c e c g' c, |
  c'8 b16 a  g a g f  e f e d |
  c16 bf! c a' c, a' bf, a'  c, a' a, a' |
  bf,8 g bf g d' g, |
  
  \barNumberCheck 17
  g'8 f16 ef  d ef d c  bf c bf a |
  \parenthesize g8 bf d bf g' d |
  bf'8 cs, bf' cs, bf' cs, |
  d8 a f' d a' f |
  g16 f g bf  c, bf' d, bf'  e, bf' c, bf' |
  f16 e f a  b, a' cs, a'  d, a' b, a' |
  e16 d e g  a, g' b, g'  cs, g' a, g' |
  f8 d bf d g, f' |
  
  \barNumberCheck 25
  e8 c a c f, ef' |
  \repeat unfold 3 { d16 f ef f } |
  \repeat unfold 3 { bf, d c d } |
  \repeat unfold 3 { g,16 bf a bf } |
  e,8 c g' e bf' g |
  c16 d c bf  a bf a g  f g f ef |
  d8 g16 f  e f e d  c d c bf |
  a16 bf a g  f8 f'16 e f8 a, |
  
  \barNumberCheck 33
  bf8 f' \tempo 4 = 105 a, f' \tempo 4 = 90 g, e' |
  \tempo 4 = 40 <a, c f>4\fermata \tempo 4 = 120 r r |
  \bar "|."
}

% === ЛЕВАЯ РУКА (нижний голос) ===
leftHand = \transpose f' bf \relative f {
  \clef bass
  \global
  R2.
  r8 f a f c' f, |
  f'8 e16 d  c d c bf  a bf a g |
  f8 a c a f' c |
  \clef treble \repeat unfold 3 { a'16 c bf c } |
  \repeat unfold 3 { f,16 a g a } |
  \repeat unfold 3 { d,16 f e f } |
  \clef bass b,8 g c g e' c |
  
  \barNumberCheck 9
  f16 g f e  d e d c  b c b a |
  g8 c16 b  a b a g  f g f e |
  d16 e d c  g' f e f  g8 g, |
  r8 c e c g' c, |
  c'8 b16 a  g a g f  e f e d |
  c8 e g e c' g |
  ef'8 fs, ef' fs, ef' fs, |
  g8 f16 ef  d ef d c  bf c bf a |
  
  \barNumberCheck 17
  g8 g' bf g d' g, |
  g'8 f16 ef  d ef d c  bf c bf a |
  g16 f g e'  g, e' f, e'  g, e' e, e' |
  f,16 e f d'  f, d' e, d'  f, d' d, d' |
  bf8 g e g c, e |
  a8 f d f b, d |
  g8 e cs e a, cs |
  d,16 d' c d  g, d' a d  bf d g, d' |
  
  \barNumberCheck 25
  c,16 c' bf c  f, c' g c  a c f, c' |
  bf8 d f d bf' f |
  \repeat unfold 3 { d'16 f ef f } |
  \repeat unfold 3 { bf, d c d } |
  \repeat unfold 3 { g, bf a bf } |
  e,8 c f c a' f |
  bf16 c bf a  g a g f  e f e d |
  c8 f16 e  d e d c  bf c bf a |
  
  \barNumberCheck 33
  g16 a g f  c' bf a bf  c8 c, |
  f4\fermata r r |
}

% === Музыкальный блок (PianoStaff) ===
inventionEightMusic = 
\score { 
  \header {
    opus = "BWV 779"
  }
  \new PianoStaff \with { 
    instrumentName = \markup \huge "No. 8"
  } <<
    \new Staff = "upper" \rightHand
    \new Staff = "lower" \leftHand
  >>
  \layout {}
}

% === MIDI-блок ===
inventionEightMidi = 
\score { 
  \header {
    midiOutputFile = "invention-no8-F-maj" % see midi-title.ily
  }
  <<
    \new Staff = "upper" { \upperMidiInstrument \rightHand }
    \new Staff = "lower" { \lowerMidiInstrument \leftHand }
  >>
  \midi {
    \tempo 4 = 120
  }
}
