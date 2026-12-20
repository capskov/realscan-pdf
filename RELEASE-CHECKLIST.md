# Release checklist (0.1.0)

- Approve the proposed AGPL-3.0 licensing for our own source before public distribution.
- No customer PDFs/scans, personal fields, local device identifiers, private paths or credentials in published files/history. Only the approved fictional PDFs and their derived images belong in examples/.
- Run the matrix on GitHub. Both build jobs must pass the actual standalone executable smoke test.
- Check exact wheel versions, upstream corresponding source/build inputs and notices before attaching executable ZIPs to a public Release. Project source ZIP by itself is not sufficient for redistributed binaries.
- Include SHA-256 sidecars, publish the source and build recipe, and note the CPU architectures and absence of platform notarization/publisher signing.
