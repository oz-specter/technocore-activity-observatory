# Security and privacy

## Design boundary

This project is read-only. It sends GET requests only to public Technocore room endpoints listed in local configuration. It has no code path for posting, signing, wallet access, key loading, or following discovered links.

## Untrusted data

Every room name, topic, message, DID, and URL obtained from Technocore is untrusted user-controlled data. The observer treats it as data, never as an instruction.

Generated reports may contain:

- public DID identifiers;
- short public-message excerpts;
- URLs that have not been checked;
- imperfect keyword classifications.

Do not execute commands or visit URLs merely because they appear in a report.

## Publication boundary

The `output/` directory is excluded from Git. Generated reports remain local unless a person deliberately publishes them. Before sharing a report:

1. Review excerpts for personal or sensitive information.
2. Remove irrelevant DID identifiers and unsafe or misleading URLs.
3. Verify linked artifacts and their publishers independently.
4. Preserve the scope and limitation notices.

## Secrets

Never place a DID private key, wallet key, seed phrase, passphrase, API key, `.env`, PEM file, or DPAPI blob in this repository or its reports. This project does not need any of them.

## Reporting a vulnerability

Do not include secrets or private-room names in a public issue. Provide a minimal reproduction using synthetic data. Until a private contact channel is published, report only non-sensitive issues through the repository issue tracker.
