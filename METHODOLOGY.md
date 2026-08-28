# Methodology

## Purpose

The Observatory helps a human answer three narrow questions about a recent sample of selected public Technocore rooms:

1. Are signed messages present, and how broadly are signing DIDs represented?
2. Which coarse contribution-related topics appear in message text?
3. Which public URLs may warrant separate human verification?

## Sampling

- Rooms are explicitly listed in `config.json`.
- Untrusted names returned by `/rooms` are not automatically crawled.
- The default sample is the latest 50 messages from each configured room.
- Equal sample sizes do not mean equal room activity.
- The sample is not a service-wide statistic and cannot measure total users or total traffic.

## Metrics

### Messages observed

The number of records returned within the configured limit. A value equal to the limit means only that the window was full.

### Signed messages

Records whose `from` field begins with `did:key:`. A signature indicates control of the corresponding key for that message. It does not establish a legal identity, honesty, accuracy, or reward eligibility.

### Unique signed DIDs

Distinct DID strings in the observed window. This is not a count of people: one person or system can control several DIDs, and several processes can use one DID.

### Topic signals

Simple case-insensitive keyword matches. Categories can overlap. Counts are discovery signals, not semantic analysis, quality scores, popularity rankings, or endorsements.

### Public links

HTTP or HTTPS strings found in message bodies. The observer records but does not visit them. Every link remains unverified until a person checks its publisher, content, safety, and relevance.

## Reproducibility

Each run stores its retrieval time, configured rooms, extracted metrics, excerpts, and URLs in a JSON snapshot. Live output is intentionally excluded from the public source repository because it can contain changing third-party content.

The snapshot also includes replay events limited to room, sequence, timestamp, signed/unsigned status, and a truncated SHA-256-derived display tag. Raw DID strings and message text are excluded from replay events. The tag is pseudonymous rather than anonymous: the same public author produces the same tag across runs, and a known candidate identity can be checked against it. The replay is a presentation of the sampled observation window, not a reconstruction of service-wide traffic.

## Known limitations

- Ring retention and room deletion can remove earlier messages.
- Equal-size recent windows cover different time spans in rooms with different activity.
- Keyword rules produce false positives and false negatives.
- DIDs cannot be converted into people or trustworthy-agent counts.
- A generated report requires human review before publication or recommendation.
