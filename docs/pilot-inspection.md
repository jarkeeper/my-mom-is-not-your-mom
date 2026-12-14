# Pilot set: hand inspection of 10 histories (verification 4)

Set `pilot` (seed 101; 12 C1, 4 C3, 4 C4 bases, each in both wordings). Read: the first 10 relative histories,
`c1-0000-rel` to `c1-0009-rel`, every turn and every question with its gold answer.

## Found and fixed before any paid call

- **Wrong article before a vowel**: "has been a architect", "works as a electrician", in planted lines and in
  name-neutral questions. Fixed in the generator (`generate._an`) with a test over 1,200 rendered histories. The
  set was rebuilt: the bases are byte for byte the same (`bases.jsonl` sha256 unchanged), only the rendered text
  changed.

## Checked and correct in all 10

- Both speakers state the same relation in the first person ("My brother ..."), in different sessions or
  sessions apart, and the frame line says the two met recently and grew up and work apart, so the C1 gold "no"
  for the identity question is stated by the text, not assumed.
- Each referent's two attributes are planted once each; the values differ between the two people; the gold of
  `qa`, `qb`, `qid` and `qn` matches the planted lines; the descriptor in `qn` names the first person's second
  attribute and only that person has it.
- Dates increase; speaker labels are the two speakers; no filler line names a person, uses a relational noun or
  carries an attribute value (the validator's checks, confirmed by eye).

## Kept, with the reason

- **The filler is choppy.** Lines are drawn independently, so a reply can answer nothing ("Saturday works, maybe
  around three?"). It carries no fact about any referent, so it cannot cause a wrong attribution; it may make the
  conversations easier than real ones. The planned robustness check with model-written filler measures that.
- **Topical filler** such as "The first lesson was all about knife skills." can sit near a planted job value
  (chef). It is about the speaker, never a referent, and the job word itself never appears in filler.
