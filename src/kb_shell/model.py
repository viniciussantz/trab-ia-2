from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Self


@dataclass(slots=True)
class Fact:
    attribute: str
    value: str
    source: str = "user"
    rule_id: str | None = None

    def matches(self, attribute: str, value: str) -> bool:
        return self.attribute == attribute and self.value == value


@dataclass(slots=True)
class Condition:
    attribute: str
    value: str
    operator: str = "=="

    def evaluate(self, facts: dict[str, set[str]]) -> bool:
        current = facts.get(self.attribute)
        if self.operator == "==":
            return current is not None and self.value in current
        if self.operator == "!=":
            return current is not None and self.value not in current
        if self.operator == "in":
            return current is not None and bool(current & {part.strip() for part in self.value.split("|")})
        raise ValueError(f"Unsupported operator: {self.operator}")

    def describe(self) -> str:
        return f"{self.attribute} {self.operator} {self.value}"


@dataclass(slots=True)
class Rule:
    id: str
    when: list[Condition]
    then: list[Fact]
    description: str = ""

    def conclusion_text(self) -> str:
        return "; ".join(f"{fact.attribute} = {fact.value}" for fact in self.then)


@dataclass(slots=True)
class KnowledgeBase:
    name: str
    facts: dict[str, str] = field(default_factory=dict)
    rules: list[Rule] = field(default_factory=list)
    goals: list[Fact] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def set_fact(self, attribute: str, value: str) -> None:
        self.facts[attribute] = value

    def remove_fact(self, attribute: str) -> None:
        self.facts.pop(attribute, None)

    def add_rule(self, rule: Rule) -> None:
        self.rules.append(rule)

    def remove_rule(self, rule_id: str) -> None:
        self.rules = [rule for rule in self.rules if rule.id != rule_id]

    def get_rule(self, rule_id: str) -> Rule | None:
        for rule in self.rules:
            if rule.id == rule_id:
                return rule
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "facts": self.facts,
            "rules": [
                {
                    "id": rule.id,
                    "description": rule.description,
                    "when": [asdict(condition) for condition in rule.when],
                    "then": [asdict(fact) for fact in rule.then],
                }
                for rule in self.rules
            ],
            "goals": [asdict(goal) for goal in self.goals],
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        facts = dict(data.get("facts", {}))
        rules = []
        for item in data.get("rules", []):
            rules.append(
                Rule(
                    id=item["id"],
                    description=item.get("description", ""),
                    when=[Condition(**condition) for condition in item.get("when", [])],
                    then=[Fact(**fact) for fact in item.get("then", [])],
                )
            )
        goals = [Fact(**goal) for goal in data.get("goals", [])]
        return cls(
            name=data.get("name", "knowledge-base"),
            facts=facts,
            rules=rules,
            goals=goals,
            metadata=dict(data.get("metadata", {})),
        )
