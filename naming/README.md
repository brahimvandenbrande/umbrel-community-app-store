# Music naming rules

Two versions of the same naming policy:

- [Picard](picard.txt): paste into MusicBrainz Picard's file naming script editor.
- [DroppedNeedle](droppedneedle.txt): paste into its import naming script. A Library
  Management profile can use the same script for existing albums after preview.

Keep the album artist in the folders and the track artist in each filename.
Slash-separated artist credits become ` & ` in filenames. Existing `feat.` and
`vs.` credits remain intact. Artist tags themselves are not rewritten.

The layout is:

```text
Album Artist/
  [Catalogue] Album Artist - Album [Label] [Year]/
    01 - Track Artist - Track Title.ext
    CD02 - 01 - Track Artist - Track Title.ext
```

The `CDxx` prefix appears only for multi-disc releases. Missing catalogue,
label, and year fields are omitted. Catalogue placeholders `none`, `[none]`,
`unknown`, `[unknown]`, and `n/a` are omitted too. Missing artist, album, or title
fields use explicit fallback labels. File extensions are added by Picard and
included explicitly in the DroppedNeedle script.

These are naming scripts, not tagging or genre scripts. A naming rule cannot
recover a missing or incorrect track artist; match the correct release and track
metadata first. Do not globally replace underscores, since they can be genuine
parts of names.

Picard's editor verified the single-disc and multi-disc compilation previews.
DroppedNeedle's saved preview uses the same script for both disc layouts.
Review actual paths, warnings and collisions before applying a preview.

WAV naming requires the WAV planning fix in our `3.3.0-labels.2` image. It lets
the script read matched metadata without writing WAV tags. An empty track
number remains an error; the script never invents a number or substitutes `00`.
