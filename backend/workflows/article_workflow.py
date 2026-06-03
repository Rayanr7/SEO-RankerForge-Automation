from __future__ import annotations

from typing import Iterable

from agents.base import BaseAgent


class ArticleWorkflow:
    def __init__(self, agents: Iterable[BaseAgent]):
        self.agents = list(agents)
        self.graph = self._build_graph()

    def run(self, state: dict) -> dict:
        if self.graph:
            return self.graph.invoke(state)

        next_state = state
        for agent in self.agents:
            next_state = agent.run(next_state)
        return next_state

    def _build_graph(self):
        try:
            from langgraph.graph import END, START, StateGraph

            graph = StateGraph(dict)
            previous = START
            for index, agent in enumerate(self.agents):
                node_name = f"{index}_{agent.name.lower().replace(' ', '_')}"
                graph.add_node(node_name, agent.run)
                graph.add_edge(previous, node_name)
                previous = node_name
            graph.add_edge(previous, END)
            return graph.compile()
        except Exception:
            return None
