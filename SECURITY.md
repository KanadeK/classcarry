# Security policy

## Supported version

The latest GitHub Release is supported. Pre-release commits on `main` may change before a tag.

## Reporting

Use GitHub's private security-advisory flow for the
[ClassCarry repository](https://github.com/KanadeK/classcarry/security/advisories/new). Include the
affected version, input file if safe to share, exact command, observed output, and impact. Do not
include student-identifying data, credentials, tokens, or one-time login codes.

## Security boundary

ClassCarry reads local JSON and writes local JSON, CSV, and HTML. It performs no runtime network
requests and executes no input-derived code. Input text is escaped in HTML; formula-like CSV cells
are neutralized. Existing output paths are never overwritten.
