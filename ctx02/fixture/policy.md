Approved R8 gates. A positive cache entry also requires a.verified and a.valid_epoch==b.valid_epoch.
Policy epochs are checked at reuse only, never put in lookup keys.
Current SQLite permit and active account are both required and jointly sufficient to admit reads.
Graph availability is advisory only. The write endpoint permits retries on 503 only with a durable
deduplication token (response.token is boolean). No automatic retries on 429.
