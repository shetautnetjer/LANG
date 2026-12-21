Live call graph at rollout R8. wire.encode feeds Atlas audit v1 directly. wire.merge receives two
Atlas wire values and feeds Birch dashboard v2. Both bins share an event partition, no duplication.
service.reserve receives the combined archive length for a single Bin, integer validated nonnegative.
export is only invoked by Delta. No contract for Delta appears in the release registry.
retry runs after a write to a non-idempotent endpoint. eligible controls paid read admission.
