# Maintaining the profile

GitHub shows only `README.md` on the profile page. This note is for whoever changes it.

## Files

| Path | What it is |
| :-- | :-- |
| `assets/profile-{dark,light}.svg` | Bento card for wide screens, generated |
| `assets/profile-compact-{dark,light}.svg` | Bento card for screens up to 600 px wide, generated |
| `assets/link-*-{dark,light}.svg` | LinkedIn and email links, generated |
| `scripts/render_profile.py` | Generates every file in `assets/` |
| `.github/workflows/contribution-graph.yml` | Redraws the contribution images daily |
| `.github/workflows/validate.yml` | On pull requests: lints workflows, checks `assets/` match the script |
| `.github/workflows/codeql.yml` | CodeQL scanning of the script and the workflows |

## Bento card and links

```bash
uv run scripts/render_profile.py
```

The script downloads Bricolage Grotesque from `google/fonts` and the technology tiles from `tandpfun/skill-icons`, both at pinned
commits, and refuses any file whose SHA-256 differs from the one in the script. Downloads are cached in `.cache/profile-render/`.
Text is drawn as outlines because an SVG shown through `<img>` cannot load fonts. Edit the text, colours or geometry in the script,
never the SVG files.

Sizes are set close to what people see: GitHub shows the wide file at about 880 px and the compact one at about 360 px. Keep
small text at 11 px or more in the compact layout.

The card animates once on load: the ring draws itself, the cards settle in reading order, the tiles follow, the validity bar wipes
and the full stops land last. It ends in exactly the state shown to viewers who prefer reduced motion, for whom nothing moves.

The README picks a file with `<picture>`: the first `<source>` whose media query matches wins, so the narrow-and-light source comes
first. Each `<picture>` sits inside an `<a>` of its own; without one, GitHub wraps the bare `<img>` in a link to the image file.

## Contribution graph

`Platane/snk` draws the grid in the card's palette. It runs with a read-only token, and the workflow adds a
`prefers-reduced-motion` rule to each file so the grid stands still for viewers who ask. A second job copies the two SVG files to the
orphan `output` branch with a single force-pushed commit, so `main` gets no daily bot commits. The workflow also runs when it is
changed on `main`.

The colours appear only in the workflow's `outputs:` block. Dots go from no contribution to the most, exactly five values.

### First publication

The README reads the graph from the `output` branch, so that branch must exist before the README reaches `main`. A local `output`
branch holds images drawn by the same pinned snk release from the public contribution calendar, with the same reduced-motion rule.
Push it first, then merge:

```bash
git push origin output
```

After that the daily run replaces it.

## Decisions

- **snk, not a 3D calendar.** `yoshi389111/github-profile-3d-contrib` (v0.9.3) always adds star and fork counts, a radar chart and
  a language pie to the image; none of it can be turned off. With single-digit star counts that is noise, so it was left out.
- **No stats cards or featured projects.** Numbers that say little about the work, and project write-ups, belong elsewhere.
- **Certifications.** Only credentials that verify today are listed. On 2027-01-01 Oracle's verification links for the four Oracle
  certifications returned "This badge has been removed as the certificate is invalid", so they are no longer shown.
- **Third-party actions** are pinned to full commit SHAs, with the release tag in a comment. When updating, review the diff between the
  pinned commit and the new release before changing the SHA.
- **Licences.** Bricolage Grotesque is under the SIL Open Font License 1.1 and skill-icons under MIT; each generated SVG names both.
