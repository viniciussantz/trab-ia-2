from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .engine import InferenceEngine
from .model import Condition, Fact, KnowledgeBase, Rule
from .store import KnowledgeBaseStore


DEFAULT_KB = Path("domain/medical/knowledge_base.json")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="knowledge-shell")
    parser.add_argument("--kb", default=str(DEFAULT_KB), help="Path to the knowledge base file")

    subparsers = parser.add_subparsers(dest="command", required=True)

    consult = subparsers.add_parser("consult", help="Run a diagnostic consultation")
    consult.add_argument("--mode", choices=["forward", "backward", "hybrid"], default="hybrid")

    subparsers.add_parser("facts", help="List initial facts")
    subparsers.add_parser("rules", help="List rules")

    add_fact = subparsers.add_parser("add-fact", help="Add or update an initial fact")
    add_fact.add_argument("attribute")
    add_fact.add_argument("value")

    remove_fact = subparsers.add_parser("remove-fact", help="Remove an initial fact")
    remove_fact.add_argument("attribute")

    add_rule = subparsers.add_parser("add-rule", help="Add a production rule")
    add_rule.add_argument("rule_id")
    add_rule.add_argument("--when", action="append", required=True, help="Condition in the form attr=value")
    add_rule.add_argument("--then", action="append", required=True, help="Conclusion in the form attr=value")
    add_rule.add_argument("--description", default="")

    remove_rule = subparsers.add_parser("remove-rule", help="Remove a production rule")
    remove_rule.add_argument("rule_id")

    return parser


def normalize_argv(argv: list[str]) -> list[str]:
    if "--kb" not in argv:
        return argv

    kb_index = argv.index("--kb")
    if kb_index == 0 or kb_index == len(argv) - 1:
        return argv

    if any(arg in {"consult", "facts", "rules", "add-fact", "remove-fact", "add-rule", "remove-rule"} for arg in argv[:kb_index]):
        value = argv[kb_index + 1]
        remainder = argv[:kb_index] + argv[kb_index + 2 :]
        return ["--kb", value, *remainder]

    return argv


def load_kb(path: str) -> KnowledgeBase:
    store = KnowledgeBaseStore()
    return store.load(path)


def save_kb(kb: KnowledgeBase, path: str) -> None:
    store = KnowledgeBaseStore()
    store.save(kb, path)


def parse_fact_expression(expression: str) -> Fact:
    attribute, value = expression.split("=", 1)
    return Fact(attribute.strip(), value.strip())


def parse_condition_expression(expression: str) -> Condition:
    attribute, value = expression.split("=", 1)
    return Condition(attribute.strip(), value.strip())


def main() -> None:
    parser = build_parser()
    args = parser.parse_args(normalize_argv(sys.argv[1:]))

    kb = load_kb(args.kb)

    if args.command == "facts":
        for attribute, value in sorted(kb.facts.items()):
            print(f"{attribute} = {value}")
        return

    if args.command == "rules":
        for rule in kb.rules:
            conditions = " E ".join(condition.describe() for condition in rule.when)
            conclusions = ", ".join(f"{fact.attribute} = {fact.value}" for fact in rule.then)
            print(f"{rule.id}: SE {conditions} ENTÃO {conclusions}")
        return

    if args.command == "add-fact":
        kb.set_fact(args.attribute, args.value)
        save_kb(kb, args.kb)
        print(f"Fato salvo: {args.attribute} = {args.value}")
        return

    if args.command == "remove-fact":
        kb.remove_fact(args.attribute)
        save_kb(kb, args.kb)
        print(f"Fato removido: {args.attribute}")
        return

    if args.command == "add-rule":
        rule = Rule(
            id=args.rule_id,
            description=args.description,
            when=[parse_condition_expression(item) for item in args.when],
            then=[parse_fact_expression(item) for item in args.then],
        )
        kb.remove_rule(rule.id)
        kb.add_rule(rule)
        save_kb(kb, args.kb)
        print(f"Regra salva: {rule.id}")
        return

    if args.command == "remove-rule":
        kb.remove_rule(args.rule_id)
        save_kb(kb, args.kb)
        print(f"Regra removida: {args.rule_id}")
        return

    if args.command == "consult":
        engine = InferenceEngine(kb)
        engine.set_input_provider(input)
        goals = kb.goals or [fact for rule in kb.rules for fact in rule.then if fact.attribute == "diagnosis"]
        if args.mode == "forward":
            engine.run_forward()
        elif args.mode == "backward":
            for goal in goals:
                engine.prove(goal)
        else:
            engine.run_hybrid(goals)

        diagnoses = [fact for fact in goals if engine.has_fact(fact.attribute, fact.value)]
        if diagnoses:
            print("Diagnósticos encontrados:")
            for diagnosis in diagnoses:
                print(f"- {diagnosis.attribute} = {diagnosis.value}")
                print(f"  {engine.explain_how(diagnosis.attribute, diagnosis.value)}")
            for attribute in ["treatment", "recommendation", "severity"]:
                values = engine.get_values(attribute)
                if values:
                    labels = {
                        "treatment": "Tratamentos",
                        "recommendation": "Recomendações",
                        "severity": "Severidade",
                    }
                    print(f"{labels.get(attribute, attribute.capitalize())}:")
                    for value in values:
                        print(f"- {attribute} = {value}")
                        print(f"  {engine.explain_how(attribute, value)}")
        else:
            print("Nenhum diagnóstico pôde ser confirmado.")
        return


if __name__ == "__main__":
    main()
