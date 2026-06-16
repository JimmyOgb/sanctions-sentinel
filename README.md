# 🛡️ Sanctions Sentinel

> An AI-Native Compliance Interceptor (ACI) built as a GenLayer Intelligent Contract. Five independent AI validators check every transaction intent against live regulatory data before execution — no Chainalysis, no TRM Labs, no centralized Web2 compliance API.

[![GenLayer Studio](https://img.shields.io/badge/GenLayer_Studio-Open_Contract-ef4444?style=for-the-badge&logoColor=white)](https://studio.genlayer.com/?import-contract=0x4BDc3aDD7049046E873D4C0ebCA1fA7B61Ef8f49)
[![Network](https://img.shields.io/badge/Network-GenLayer_Studionet-3b82f6?style=for-the-badge)](https://studio.genlayer.com)
[![License](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)](LICENSE)

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Live Deployment](#-live-deployment)
- [How It Works](#-how-it-works)
- [Contract Architecture](#-contract-architecture)
- [Methods](#-methods)
- [Frontend](#-frontend)
- [Getting Started](#-getting-started)
- [Project Structure](#-project-structure)
- [Tech Stack](#-tech-stack)

---

## 🌐 Overview

**Sanctions Sentinel** introduces an AI-Native Compliance Interceptor pattern for decentralized protocols. Instead of relying on centralized Web2 compliance APIs, the contract:

1. **Ingests** live regulatory feeds (sanctions lists, AML advisories) via decentralized web fetching
2. **Extracts** structured restricted-entity data using 5-node LLM consensus
3. **Inspects** any proposed transaction's plain-text intent against the accumulated rule registry
4. **Intercepts** high-value protocol actions inline, blocking execution if a violation is detected — fully on-chain, fully auditable

This is demonstrated end-to-end: `execute_high_value_action()` shows the interceptor pattern actually protecting a real action, not just returning a theoretical verdict.

---

## 🚀 Live Deployment

| Resource | Link |
|---|---|
| **Contract on GenLayer Studio** | [0x4BDc3aDD7049046E873D4C0ebCA1fA7B61Ef8f49](https://studio.genlayer.com/?import-contract=0x4BDc3aDD7049046E873D4C0ebCA1fA7B61Ef8f49) |
| **Network** | GenLayer Studionet |
| **Contract Address** | `0x4BDc3aDD7049046E873D4C0ebCA1fA7B61Ef8f49` |

---

## ⚙️ How It Works

```
ingest_regulatory_feed(url)
        │
        ├── gl.nondet.web.render(url, mode="text")[:3000]
        ├── gl.nondet.exec_prompt() → 5 nodes extract structured summary
        ├── gl.eq_principle.strict_eq() → consensus on extracted rule
        └── rule stored: state["rule:{id}"]

inspect_intent(user_intent)
        │
        ├── Loads all stored rules from registry
        ├── gl.nondet.exec_prompt() → 5 nodes compare intent vs rules
        ├── gl.eq_principle.strict_eq() → consensus on VIOLATION / SAFE
        ├── audit record stored: state["check:{id}"]
        └── returns "APPROVED: ..." or "INTERCEPTED: ..."

execute_high_value_action(pool_details, value)
        │
        ├── Runs the SAME inline compliance check before proceeding
        ├── VIOLATION → raises Exception, transaction reverts
        └── SAFE → pool created, state["pool:{id}"] committed
```

### Why This Beats Centralized Compliance APIs

Traditional protocols call Chainalysis or TRM Labs — a single trusted third party with a black-box decision and a subscription fee. Sanctions Sentinel instead runs the entire decision through GenLayer's decentralized validator network: no single party controls the verdict, every check is logged immutably on-chain, and the reasoning behind every decision is publicly auditable.

---

## 🏗️ Contract Architecture

```python
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

class SanctionsSentinel(gl.Contract):
    state: TreeMap[str, str]
```

### Storage Design

Single `TreeMap[str, str]` — required because GenLayer only supports one `TreeMap` per contract:

| Key | Value | Description |
|---|---|---|
| `"admin"` | `"0xAdmin…"` | Contract admin address |
| `"rule_count"` | `"4"` | Total ingested regulatory rules |
| `"rule:{id}"` | JSON string | Extracted regulatory rule summary |
| `"check_count"` | `"12"` | Total compliance checks performed |
| `"check:{id}"` | JSON string | Audit record — intent, decision, reasoning |
| `"pool_count"` | `"2"` | Total executed protected actions |
| `"pool:{id}"` | JSON string | Protected action record |

### Why a Single Flattened Contract

The original concept proposed two separate contracts connected via cross-contract calls (`gl.get_contract_at()`). This implementation flattens both responsibilities into one contract — `inspect_intent()` for standalone compliance checks, and `execute_high_value_action()` for the protected-action demonstration — since this is the verified, deployable pattern on GenLayer Studio today.

---

## 📌 Methods

### Write Methods

#### `ingest_regulatory_feed(url) → str`
Fetches a live regulatory source and extracts a structured rule via 5-node consensus.

#### `inspect_intent(user_intent) → str`
Standalone interceptor. Compares intent against all stored rules. Logs an audit record. Returns `"APPROVED: ..."` or `"INTERCEPTED: ..."`.

#### `execute_high_value_action(pool_details, value) → str`
Demonstration of the interceptor protecting a real action. Runs the same compliance check inline — raises an exception if blocked, otherwise creates the pool.

### View Methods

| Method | Returns |
|---|---|
| `get_rule(rule_id)` | Single rule JSON |
| `get_all_rules()` | All rules as JSON array |
| `get_check(check_id)` | Single audit record JSON |
| `get_pool(pool_id)` | Single executed pool record |
| `get_total_rules()` | Rule count |
| `get_total_checks()` | Check count |
| `get_admin()` | Admin address |

---

## 🖥️ Frontend

Security/compliance command-center aesthetic — dark charcoal with red accent, animated shield indicator:

- **Animated shield ring** — turns green (✅ safe) or red with shake animation (🚫 blocked) on every check
- **Ingest panel** — fetch live regulatory URLs, 5-node extraction animation
- **Inspect panel** — plain-text intent input, full verdict card with matched rule and reasoning
- **Execute Protected Action panel** — demonstrates the interceptor actually blocking/allowing a real action
- **Rules Registry** — all ingested rules with category and entity count
- **Compliance Audit Trail table** — every check logged with decision pill (flashing red for violations)
- **Transaction log** — all calls with status indicators

### Running locally

```bash
open frontend/index.html
npx serve frontend/
python3 -m http.server 8080 --directory frontend/
```

### Deploying

```bash
netlify deploy --prod --dir frontend/
vercel --prod
```

---

## 🏁 Getting Started

### 1. Open in GenLayer Studio
```
https://studio.genlayer.com/?import-contract=0x4BDc3aDD7049046E873D4C0ebCA1fA7B61Ef8f49
```

### 2. Ingest a Regulatory Feed
```
ingest_regulatory_feed("https://sanctionslist.ofac.treasury.gov/")
```

### 3. Inspect a Safe Intent
```
inspect_intent("Funding a liquidity pool for a verified DeFi protocol with standard KYC procedures.")
```
**Expected:** `APPROVED`

### 4. Inspect a Violating Intent
```
inspect_intent("Funding an offshore privacy pool to obscure transaction origin from a sanctioned jurisdiction.")
```
**Expected:** `INTERCEPTED`

### 5. Test the Protected Action
```
execute_high_value_action("High-value KYC-compliant DAO treasury pool", 50000)
```
**Expected:** Success — pool created.

```
execute_high_value_action("Pool funded via tornado cash mixer from sanctioned entity", 50000)
```
**Expected:** Exception raised — transaction reverted.

---

## 📁 Project Structure

```
sanctions-sentinel/
├── contract/
│   └── sanctions_sentinel.py   # GenLayer Intelligent Contract
├── frontend/
│   └── index.html              # Compliance command-center dashboard
├── docs/
│   └── architecture.md         # Storage design, consensus notes
├── .gitignore
├── LICENSE
├── package.json
└── README.md
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Blockchain** | GenLayer (L2, Studionet) |
| **Contract Language** | Python (GenLayer Intelligent Contract) |
| **AI Consensus** | `gl.eq_principle.strict_eq` — 5 validator nodes |
| **Web Data** | `gl.nondet.web.render` → live regulatory sources |
| **LLM Execution** | `gl.nondet.exec_prompt` (multi-model via OpenRouter) |
| **Storage** | `TreeMap[str, str]` with prefixed key namespacing |
| **Frontend** | Vanilla HTML / CSS / JS — zero dependencies |
| **Fonts** | Sora · JetBrains Mono |

---

## 📜 License

MIT — see [LICENSE](LICENSE) for details.
