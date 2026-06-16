# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

from genlayer import *

import json
import typing


class SanctionsSentinel(gl.Contract):
    # Single TreeMap — keys are prefixed strings:
    #   "admin"             -> contract admin address
    #   "rule_count"        -> total ingested regulatory rules (str int)
    #   "rule:{id}"         -> JSON regulatory rule summary
    #   "check:{id}"        -> JSON compliance check record (audit trail)
    #   "check_count"       -> total compliance checks performed
    #   "pool:{id}"         -> JSON protected pool record (TargetProtocol logic)
    #   "pool_count"        -> total pools created
    state: TreeMap[str, str]

    def __init__(self):
        self.state = TreeMap()
        self.state["admin"]      = str(gl.message.sender_address)
        self.state["rule_count"] = "0"
        self.state["check_count"] = "0"
        self.state["pool_count"]  = "0"

    # ── helpers ────────────────────────────────────────────────────────

    def _rule_count(self) -> int:
        return int(self.state["rule_count"])

    def _check_count(self) -> int:
        return int(self.state["check_count"])

    def _pool_count(self) -> int:
        return int(self.state["pool_count"])

    def _rule_key(self, rid: int) -> str:
        return "rule:" + str(rid)

    def _check_key(self, cid: int) -> str:
        return "check:" + str(cid)

    def _pool_key(self, pid: int) -> str:
        return "pool:" + str(pid)

    def _all_rules(self) -> list:
        rules = []
        for i in range(self._rule_count()):
            k = self._rule_key(i)
            if k in self.state:
                rules.append(json.loads(self.state[k]))
        return rules

    # ── write methods ─────────────────────────────────────────────────

    @gl.public.write
    def ingest_regulatory_feed(self, url: str) -> typing.Any:
        """
        Fetches a live regulatory/sanctions web source and uses AI consensus
        to extract a clean summary of restricted entities, regions, or
        financial activities. Stores the summary as a searchable rule.

        Args:
            url: URL of a regulatory feed, sanctions list, or advisory page.

        Returns:
            Success message with the new rule ID and extracted summary.
        """
        target_url = url

        def extract_summary() -> typing.Any:
            try:
                content = gl.nondet.web.render(target_url, mode="text")[:3000]
            except Exception:
                content = "Source unavailable."

            prompt = f"""
You are a compliance analyst extracting structured regulatory data from a live source.

Source content:
{content}

Extract a clean, concise list of any restricted entities, sanctioned regions,
prohibited financial activities, or compliance red flags mentioned in this content.

Respond with the following JSON format:
{{
    "summary": str,           // concise plain-text list of restricted items, comma separated
    "category": str,          // e.g. "Sanctions List", "AML Advisory", "Restricted Region"
    "entities_found": int     // count of distinct restricted items identified
}}
It is mandatory that you respond only using the JSON format above,
nothing else. Don't include any other words or characters,
your output must be only JSON without any formatting prefix or suffix.
This result should be perfectly parsable by a JSON parser without errors.
"""
            result = (
                gl.nondet.exec_prompt(prompt)
                .replace("```json", "")
                .replace("```", "")
            )
            print(result)
            return json.loads(result)

        extracted = gl.eq_principle.strict_eq(extract_summary)

        rule_id = self._rule_count()
        record = json.dumps({
            "id":             rule_id,
            "source_url":     target_url,
            "summary":        extracted.get("summary", ""),
            "category":       extracted.get("category", "Unknown"),
            "entities_found": int(extracted.get("entities_found", 0)),
        })
        self.state[self._rule_key(rule_id)] = record
        self.state["rule_count"] = str(rule_id + 1)

        return (
            "Rule #" + str(rule_id) + " ingested from " + target_url
            + ". Category: " + extracted.get("category", "Unknown")
            + ". Summary: " + extracted.get("summary", "")
        )

    @gl.public.write
    def inspect_intent(self, user_intent: str) -> typing.Any:
        """
        Compliance interceptor. Evaluates a proposed transaction's intent
        against all ingested regulatory rules using AI consensus.
        Records the check on-chain for audit purposes.

        Args:
            user_intent: Plain-text description of the proposed action
                        (e.g. "Funding an offshore privacy pool").

        Returns:
            "APPROVED: ..." or "INTERCEPTED: ..." with reasoning.
        """
        intent = user_intent
        rules  = self._all_rules()
        rules_text = "\n".join(
            "- [" + r["category"] + "] " + r["summary"] for r in rules
        ) if rules else "No regulatory rules have been ingested yet."

        def run_compliance_check() -> typing.Any:
            prompt = f"""
You are an AI-native compliance interceptor for a decentralized protocol.
Evaluate whether the proposed action violates any of the known regulatory rules.

Proposed action:
{intent}

Known regulatory rules:
{rules_text}

Determine if this action should be BLOCKED or APPROVED. Avoid false positives —
only block if there is a clear, direct connection to a restricted entity,
region, or prohibited activity.

Respond with the following JSON format:
{{
    "decision": str,       // "VIOLATION" or "SAFE"
    "matched_rule": str,   // the rule category that matched, or "None"
    "reasoning": str       // one or two sentence explanation
}}
It is mandatory that you respond only using the JSON format above,
nothing else. Don't include any other words or characters,
your output must be only JSON without any formatting prefix or suffix.
This result should be perfectly parsable by a JSON parser without errors.
"""
            result = (
                gl.nondet.exec_prompt(prompt)
                .replace("```json", "")
                .replace("```", "")
            )
            print(result)
            return json.loads(result)

        verdict = gl.eq_principle.strict_eq(run_compliance_check)

        decision      = verdict.get("decision", "SAFE")
        matched_rule  = verdict.get("matched_rule", "None")
        reasoning     = verdict.get("reasoning", "")
        is_safe       = decision != "VIOLATION"

        check_id = self._check_count()
        self.state[self._check_key(check_id)] = json.dumps({
            "id":           check_id,
            "intent":       intent,
            "decision":     decision,
            "matched_rule": matched_rule,
            "reasoning":    reasoning,
            "blocked":      not is_safe,
        })
        self.state["check_count"] = str(check_id + 1)

        if is_safe:
            return "APPROVED: " + reasoning
        else:
            return (
                "INTERCEPTED: Transaction blocked by AI compliance sentinel. "
                "Matched rule: " + matched_rule + ". " + reasoning
            )

    @gl.public.write
    def execute_high_value_action(self, pool_details: str, value: u256) -> typing.Any:
        """
        Demonstration of the interceptor pattern protecting a real action.
        Runs the compliance check inline before allowing a high-value pool
        creation to proceed.

        Args:
            pool_details: Description of the pool/action being created.
            value:        Value associated with the action.

        Returns:
            Success message if approved, or raises if intercepted.
        """
        details = pool_details
        rules   = self._all_rules()
        rules_text = "\n".join(
            "- [" + r["category"] + "] " + r["summary"] for r in rules
        ) if rules else "No regulatory rules have been ingested yet."

        def run_compliance_check() -> typing.Any:
            prompt = f"""
You are an AI-native compliance interceptor protecting a DeFi protocol.
Evaluate whether creating this pool violates any known regulatory rules.

Proposed pool:
{details}

Known regulatory rules:
{rules_text}

Respond with the following JSON format:
{{
    "decision": str,       // "VIOLATION" or "SAFE"
    "matched_rule": str,   // the rule category that matched, or "None"
    "reasoning": str       // one or two sentence explanation
}}
It is mandatory that you respond only using the JSON format above,
nothing else. Don't include any other words or characters,
your output must be only JSON without any formatting prefix or suffix.
This result should be perfectly parsable by a JSON parser without errors.
"""
            result = (
                gl.nondet.exec_prompt(prompt)
                .replace("```json", "")
                .replace("```", "")
            )
            print(result)
            return json.loads(result)

        verdict  = gl.eq_principle.strict_eq(run_compliance_check)
        decision = verdict.get("decision", "SAFE")

        if decision == "VIOLATION":
            raise Exception(
                "Transaction intercepted and blocked by On-Chain AI Compliance "
                "Sentinel. Reason: " + verdict.get("reasoning", "")
            )

        pool_id = self._pool_count()
        self.state[self._pool_key(pool_id)] = json.dumps({
            "id":      pool_id,
            "details": details,
            "value":   int(value),
            "status":  "Executed",
        })
        self.state["pool_count"] = str(pool_id + 1)

        return (
            "Action Executed Successfully. Pool #" + str(pool_id)
            + " created with value " + str(int(value))
            + ". Compliance check: PASSED."
        )

    # ── view methods ───────────────────────────────────────────────────

    @gl.public.view
    def get_rule(self, rule_id: u256) -> str:
        """Returns a single ingested regulatory rule as JSON."""
        k = self._rule_key(int(rule_id))
        if k not in self.state:
            return '{"error": "Rule not found."}'
        return self.state[k]

    @gl.public.view
    def get_all_rules(self) -> str:
        """Returns all ingested regulatory rules as a JSON array string."""
        return json.dumps(self._all_rules())

    @gl.public.view
    def get_check(self, check_id: u256) -> str:
        """Returns a single compliance check record as JSON (audit trail)."""
        k = self._check_key(int(check_id))
        if k not in self.state:
            return '{"error": "Check not found."}'
        return self.state[k]

    @gl.public.view
    def get_pool(self, pool_id: u256) -> str:
        """Returns a single executed pool record as JSON."""
        k = self._pool_key(int(pool_id))
        if k not in self.state:
            return '{"error": "Pool not found."}'
        return self.state[k]

    @gl.public.view
    def get_total_rules(self) -> str:
        """Returns total number of ingested regulatory rules."""
        return self.state["rule_count"]

    @gl.public.view
    def get_total_checks(self) -> str:
        """Returns total number of compliance checks performed."""
        return self.state["check_count"]

    @gl.public.view
    def get_admin(self) -> str:
        """Returns the contract admin address."""
        return self.state["admin"]
