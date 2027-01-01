# Maintaining the profile

GitHub shows only `README.md` on the profile page. This note is for whoever changes it.

## Files

| Path | What it is |
| :-- | :-- |
| `assets/header-{dark,light}.svg` | Header for wide screens, generated |
| `assets/header-compact-{dark,light}.svg` | Header for screens up to 600 px wide, generated |
| `scripts/render_header.py` | Generates the four header files |
| `.github/workflows/contribution-graph.yml` | Redraws the contribution images daily |

## Header

```bash
uv run scripts/render_header.py
```

Needs the Inter and JetBrains Mono fonts (Ubuntu: `fonts-inter`, `fonts-jetbrains-mono`). Text is drawn as outlines because an SVG
shown through `<img>` cannot load fonts. The animation is CSS inside the SVG: a pulse runs along the pipeline every 7 seconds, and
nothing moves when the viewer asks for reduced motion. Edit the text, colours or geometry at the top of the script, never the SVG files.

The README picks a file with `<picture>`: the first `<source>` whose media query matches wins, so the narrow-and-dark source comes first.

## Contribution graph

`Platane/snk` draws the grid with the same palette as the header. It runs with a read-only token; a second job copies the two SVG
files to the orphan `output` branch with a single force-pushed commit, so `main` gets no daily bot commits. Run the workflow once by
hand (`workflow_dispatch`) after the first merge: until then the images in the README are missing.

The colours appear only in the workflow's `outputs:` block. Dots go from no contribution to the most, exactly five values.

## Decisions

- **snk, not a 3D calendar.** `yoshi389111/github-profile-3d-contrib` (v0.9.3) always adds star and fork counts, a radar chart and
  a language pie to the image; none of it can be turned off. With single-digit star counts that is noise, so it was left out.
- **No stats cards.** The previous README showed stats and streak cards from self-hosted Vercel deployments, including private
  contribution counts. They were removed as numbers that say little about the work.
- **Certifications.** Only credentials that verify today are listed. On 2027-01-01 Oracle's verification links for the four Oracle
  certifications returned "This badge has been removed as the certificate is invalid", so they are no longer shown.
- **Third-party actions** are pinned to full commit SHAs, with the release tag in a comment. When updating, review the diff between the
  pinned commit and the new release before changing the SHA.
