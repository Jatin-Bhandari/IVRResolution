from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from .business import estimate_impact
from .rag import IVRResolver, load_documents

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Proactive banking IVR resolution demo")
    subparsers = parser.add_subparsers(dest="command", required=True)

    resolve = subparsers.add_parser("resolve", help="Resolve a customer query using hybrid RAG")
    resolve.add_argument("query")
    resolve.add_argument("--model", default=os.getenv("OPENAI_MODEL", "gpt-5.6-luna"))

    impact = subparsers.add_parser("impact", help="Estimate annual business impact")
    impact.add_argument("--annual-calls", type=int, default=24_000_000)
    impact.add_argument("--aht-minutes", type=float, default=8.5)
    impact.add_argument("--aht-reduction", type=float, default=10.0)
    impact.add_argument("--agent-cost", type=float, default=24.0)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "impact":
        result = estimate_impact(
            annual_calls=args.annual_calls,
            average_handle_minutes=args.aht_minutes,
            aht_reduction_percent=args.aht_reduction,
            agent_cost_per_hour=args.agent_cost,
        )
        print(json.dumps(result.as_dict(), indent=2))
        return

    resolver = IVRResolver(
        documents=load_documents(PROJECT_ROOT / "data" / "sops.json"),
        model=args.model,
    )
    answer, sources = resolver.resolve(args.query)
    print(answer)
    print("\nRetrieved sources:")
    for source in sources:
        print(f"- [{source.document.id}] {source.document.title} ({source.score:.3f})")
        if source.document.source_url:
            print(f"  Public reference: {source.document.source_url}")
