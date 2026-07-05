from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable

from .model import Condition, Fact, KnowledgeBase, Rule


@dataclass(slots=True)
class InferenceStep:
    fact: Fact
    method: str
    rule_id: str | None = None
    supports: list[str] = field(default_factory=list)


@dataclass(slots=True)
class QuestionContext:
    target: str
    goal_chain: list[str]
    supporting_rule: str | None = None
    supporting_goal: str | None = None


class InferenceEngine:
    def __init__(self, knowledge_base: KnowledgeBase) -> None:
        self.kb = knowledge_base
        self.known_facts: dict[str, set[str]] = {}
        self.trace: dict[tuple[str, str], InferenceStep] = {}
        self._question_context_stack: list[QuestionContext] = []
        self._observable_attributes: set[str] = {
            item["attribute"]
            for item in knowledge_base.metadata.get("possible_facts", [])
            if isinstance(item, dict) and "attribute" in item
        }
        for attribute, value in knowledge_base.facts.items():
            self._store_inferred(Fact(attribute, value, source="base"), "base")

    def run_forward(self) -> list[Fact]:
        inferred: list[Fact] = []
        changed = True
        while changed:
            changed = False
            for rule in self.kb.rules:
                if self._rule_applies(rule) and not self._rule_conclusions_known(rule):
                    supports = [condition.describe() for condition in rule.when]
                    for conclusion in rule.then:
                        if self._store_inferred(conclusion, "forward", rule.id, supports):
                            inferred.append(conclusion)
                            changed = True
        return inferred

    def run_hybrid(self, goals: Iterable[Fact]) -> list[Fact]:
        self.run_forward()
        results: list[Fact] = []
        for goal in goals:
            if self.prove(goal):
                results.append(goal)
        return results

    def prove(self, goal: Fact) -> bool:
        if self.has_fact(goal.attribute, goal.value):
            return True

        cached = self.trace.get((goal.attribute, goal.value))
        if cached:
            return True

        candidate_rules = self._rules_for_conclusion(goal)
        for rule in candidate_rules:
            self._question_context_stack.append(
                QuestionContext(
                    target=f"{goal.attribute}={goal.value}",
                    goal_chain=[f"{goal.attribute}={goal.value}"],
                    supporting_rule=rule.id,
                )
            )
            if self._prove_rule(rule, goal):
                self._question_context_stack.pop()
                self._store_inferred(goal, "backward", rule.id, [c.describe() for c in rule.when])
                return True
            self._question_context_stack.pop()

        if goal.attribute not in self._observable_attributes:
            return False

        return self._ask_user_for_fact(goal)

    def explain_how(self, attribute: str, value: str | None = None) -> str:
        values = [value] if value is not None else self.get_values(attribute)
        if not values:
            return f"Nenhuma inferência registrada para {attribute}."
        parts = []
        for current_value in sorted(values):
            step = self.trace.get((attribute, current_value))
            if step is None:
                continue
            if step.method == "base":
                parts.append(f"{attribute} = {current_value} veio como fato inicial.")
            else:
                supports = ", ".join(step.supports) if step.supports else "sem suportes registrados"
                parts.append(
                    f"{attribute} = {current_value} foi obtido por {step.method} usando a regra {step.rule_id}. "
                    f"Condições usadas: {supports}."
                )
        return " ".join(parts)

    def has_fact(self, attribute: str, value: str) -> bool:
        return value in self.known_facts.get(attribute, set())

    def get_values(self, attribute: str) -> list[str]:
        return sorted(self.known_facts.get(attribute, set()))

    def explain_why(self) -> str:
        if not self._question_context_stack:
            return "A pergunta atual não está associada a um objetivo ativo."
        context = self._question_context_stack[-1]
        chain = " -> ".join(context.goal_chain)
        if context.supporting_rule:
            return (
                f"Estou perguntando isso para provar {context.target} durante a análise do objetivo {chain}. "
                f"A regra {context.supporting_rule} depende dessa informação."
            )
        return f"Estou perguntando isso para avançar no objetivo {chain}."

    def ask_and_store(self, prompt: str, input_provider: Callable[[str], str]) -> str:
        answer = input_provider(prompt).strip().lower()
        return answer

    def _ask_user_for_fact(self, goal: Fact) -> bool:
        if not self._input_provider:
            return False
        if goal.attribute not in self._observable_attributes:
            return False
        prompt = self._build_question_prompt(goal)
        answer = self._input_provider(prompt).strip().lower()
        if not answer:
            return False
        self.known_facts.setdefault(goal.attribute, set()).add(answer)
        self._store_inferred(Fact(goal.attribute, answer, source="user"), "user")
        return answer == goal.value

    def set_input_provider(self, input_provider: Callable[[str], str]) -> None:
        self._input_provider = input_provider

    def _build_question_prompt(self, goal: Fact) -> str:
        why = self.explain_why()
        return f"{why}\nInforme {goal.attribute} ({goal.value} esperado): "

    def _prove_rule(self, rule: Rule, goal: Fact) -> bool:
        for condition in rule.when:
            if self.has_fact(condition.attribute, condition.value):
                continue
            if not self._prove_condition(condition, rule, goal):
                return False
        return True

    def _prove_condition(self, condition: Condition, rule: Rule, goal: Fact) -> bool:
        subgoal = Fact(condition.attribute, condition.value)
        self._question_context_stack.append(
            QuestionContext(
                target=f"{condition.attribute}={condition.value}",
                goal_chain=[f"{goal.attribute}={goal.value}", f"{condition.attribute}={condition.value}"],
                supporting_rule=rule.id,
                supporting_goal=f"{goal.attribute}={goal.value}",
            )
        )
        try:
            return self.prove(subgoal)
        finally:
            self._question_context_stack.pop()

    def _store_inferred(
        self,
        fact: Fact,
        method: str,
        rule_id: str | None = None,
        supports: list[str] | None = None,
    ) -> bool:
        current_values = self.known_facts.setdefault(fact.attribute, set())
        if fact.value in current_values:
            return False
        current_values.add(fact.value)
        self.trace[(fact.attribute, fact.value)] = InferenceStep(
            fact=Fact(fact.attribute, fact.value, source=fact.source, rule_id=rule_id),
            method=method,
            rule_id=rule_id,
            supports=supports or [],
        )
        return True

    def _rule_applies(self, rule: Rule) -> bool:
        return all(condition.evaluate(self.known_facts) for condition in rule.when)

    def _rule_conclusions_known(self, rule: Rule) -> bool:
        return all(self.has_fact(fact.attribute, fact.value) for fact in rule.then)

    def _rules_for_conclusion(self, goal: Fact) -> list[Rule]:
        return [
            rule
            for rule in self.kb.rules
            if any(fact.attribute == goal.attribute and fact.value == goal.value for fact in rule.then)
        ]

    _input_provider: Callable[[str], str] | None = None
