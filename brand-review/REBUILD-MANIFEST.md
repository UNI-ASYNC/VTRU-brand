# Rebuild manifest — review stage

The original review inventory was created without altering existing artwork. V4 is a separate, newly generated draft collection requiring owner review; original artwork remains unchanged.

## Known issues

- Discord neon volumes 2 and 3 are withdrawn and superseded; their palette and possible invented marks require a coordinated review and, where directed by the owner, replacement. See `../archive/superseded-discord/README.md` and `../VERSIONS.md`.
- The repository separately rejects unsolicited AI network boxes, orbital illustrations and similar filler, not whole underlying layouts. See `../README.md`. Identify exact affected assets in the gallery before scheduling repairs.
- Approval is not inferred from a version, source match, public package, or archive status. All collection and individual review decisions start unreviewed.

## Workflow

1. Double-click `START-REVIEW.cmd`, or run `.\brand-review\START-REVIEW.cmd` from the repository root. Keep its server window open and compare each complete collection and its designs with the reference-only original marks and palettes.
2. Approve a whole set with the green check, or flag it for rebuilding with the red X and add a comment. Individual decisions can override a set; applying a new set decision clears its individual overrides after confirmation.
3. Export decisions as JSON regularly. The export records exact repository paths, ZIP member references and filenames; import restores matching decisions after validation. The filters reflect effective collection status, including a mixed state.
4. Approvals and corrections are initially empty in `APPROVED-SETS.json` and `CORRECTION-REGISTER.json`. These are baseline files, not live browser storage. The exported review JSON is the authoritative portable record of subsequent decisions.
5. Plan coordinated repairs only after owner review. Never confuse archived material with approved promotional resources.

## Inventory and limitations

`MASTER-INVENTORY.json` lists repository files (except Git internals, workspace settings and this review directory), all ZIP members and SHA-256 hashes. ZIP paths use `archive.zip::member/path`; identical bytes are linked by hash. Visual sets group matching filenames by collection and known export conventions; identical-looking but differently named or sized files are not assumed to be the same design. Contact sheets and supporting backgrounds are included as supporting visual collections, not counted as production designs. The inventory's `previewLimitations` lists exact DOCX, PDF, font and PDF-only item paths. DOCX, fonts, ZIP members without a byte-identical loose counterpart, and nonvisual files cannot be directly previewed by this gallery; PDFs are linked for browser viewing. A PNG or SVG preview is shown for a document when a corresponding filename is available, but it does not prove that the document renders identically.

The launcher requires the existing Node.js installation and serves the repository on `http://127.0.0.1:18743/brand-review/REVIEW.html`; it opens the system's normal default browser. Close its server window or press Ctrl+C to stop it. A fixed address keeps server-origin browser storage stable; if another program occupies that port, stop that program rather than switching ports and losing access to that origin's decisions.

The former direct `file://` page may have been blocked from reading images in sibling folders. Browser storage is isolated by origin, so the launcher cannot automatically read decisions saved on the old file page. Those decisions remain in that browser: reopen the original file page, export the JSON, then import it in the server gallery. Do not clear browser data. Export backups regularly.

To refresh after repository changes, run `node .\brand-review\build-review.js` from the repository root. Regeneration overwrites the generated inventory and HTML, but preserves existing baseline registers and browser decisions; export a backup first. The public site and the local server use different browser storage; transfer decisions by exporting and importing JSON. The review directory's `.gitignore` prevents accidental staging of new local files, but tracked gallery files are published when committed.
