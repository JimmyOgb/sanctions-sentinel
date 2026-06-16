# Architecture — Sanctions Sentinel

## Storage: Single TreeMap Pattern

GenLayer only supports one TreeMap initialization per contract. All state uses prefixed keys:

  "admin"        -> admin address
  "rule_count"   -> total rules
  "rule:0"       -> JSON rule record
  "check_count"  -> total compliance checks
  "check:0"      -> JSON audit record
  "pool_count"   -> total executed pools
  "pool:0"       -> JSON pool record

## Why the Original VecDB Approach Fails

The original concept used VecDB[np.float32, Literal[384], str] combined
with a separate admin: Address field. This breaks for two reasons:

1. GenLayer only allows ONE storage object per contract -- having both
   a VecDB and an Address field crashes the schema compiler.
2. genlayermodelwrappers.SentenceTransformer does not exist in the
   verified GenLayer SDK. There is no local embedding model execution
   inside the GenVM runtime.

## Replacement: LLM-Based Semantic Matching

Instead of vector KNN search, the contract passes the FULL text of all
stored rules directly into the LLM prompt alongside the proposed intent.
The LLM performs the semantic comparison itself:

  rules_text = "\n".join("- [" + r["category"] + "] " + r["summary"]
                          for r in all_rules)

  prompt = f"""
  Proposed action: {intent}
  Known regulatory rules: {rules_text}
  Determine VIOLATION or SAFE...
  """

This works correctly at small-to-medium rule counts. For very large
registries, this pattern would need pagination or rule pre-filtering,
since the full rule text is included in every prompt.

## Two-Step Consensus Pattern

Both ingest_regulatory_feed() and inspect_intent() follow the same
verified pattern:

  1. Capture all needed locals BEFORE defining the closure
  2. def inner_fn() -> typing.Any:
         gl.nondet.web.render(...) or skip if no web call needed
         gl.nondet.exec_prompt(...)
         return json.loads(result)   <- parsed dict, not string
  3. gl.eq_principle.strict_eq(inner_fn)
  4. Process the agreed result deterministically, write to state

## Flattening the Dual-Contract Design

The original pitch proposed SanctionsSentinel and TargetProtocol as two
separate contracts connected via gl.get_contract_at(). Cross-contract
calls of this form are not part of the verified, currently-working
GenLayer Studio API surface. This implementation flattens both
responsibilities into ONE contract:

  inspect_intent()            -> standalone interceptor, for external use
  execute_high_value_action() -> demonstrates the SAME check protecting
                                  a real action end-to-end

Both methods independently run their own compliance check rather than
one calling the other, since this avoids relying on unverified
cross-contract invocation syntax while still proving the full pattern.

## Type Constraints

  Class annotations : TreeMap[str, str] only
  Method parameters  : str, u256, bool   (NOT float, dict, Address)
  Write returns      : typing.Any
  View returns        : str               (NOT dict, list)
