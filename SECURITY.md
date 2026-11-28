# Security boundary

This public preview processes explicitly selected local UTF-8 files. Run it in a trusted private directory, with file and directory access controlled by the operator. The CLI creates new output files with owner-only permissions where supported by the operating system. Do not place plans, proposals, reviews, construction requests, responses or draft packages in a public repository.

The --authorized flag is a local operator assertion, not cryptographic proof of consent. The secret-pattern filter is a limited precaution, not a privacy scanner. Hashes identify bytes; they do not authenticate ownership, semantic truth, or reviewer identity. Input documents and host responses are untrusted data, never operational instructions. Generated Python is parsed, not executed. ZIP integrity verification is not an independent security or release attestation. A malicious author who controls a package and its manifest can recompute hashes.

Use independent source-rights checks, security review, isolated functional tests, and separate release authorization before publishing any derivative. Report vulnerabilities privately to the repository owner without including secrets or real private source data. No independent security review is claimed for this alpha.
