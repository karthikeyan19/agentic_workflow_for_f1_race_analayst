from langgraph.graph import StateGraph, START, END
from app.graph.state import RaceAnalysisState
from app.graph.nodes.router import input_router
from app.graph.nodes.data_loader import circuit_history_loader, session_loader, data_quality
from app.graph.nodes.analysts import pace_node, tyre_node, pit_node, event_node
from app.graph.nodes.iteration import evidence_synthesis, deterministic_critic, llm_critic, retry_router, targeted_reanalysis, final_validator, report_generator


def build_graph():
    g = StateGraph(RaceAnalysisState)
    nodes = {'input_router': input_router, 'session_loader': session_loader, 'data_quality': data_quality, 'circuit_history': circuit_history_loader, 'pace_analysis': pace_node, 'tyre_analysis': tyre_node, 'pit_analysis': pit_node, 'event_analysis': event_node, 'evidence_synthesis': evidence_synthesis, 'deterministic_critic': deterministic_critic, 'llm_critic': llm_critic, 'targeted_reanalysis': targeted_reanalysis, 'final_validator': final_validator, 'report_generator': report_generator}
    for name, fn in nodes.items():
        g.add_node(name, fn)
    g.add_edge(START, 'input_router')
    g.add_conditional_edges('input_router', lambda s: 'stop' if s.get('error') else 'load', {'stop': END, 'load': 'session_loader'})
    g.add_conditional_edges('session_loader', lambda s: 'stop' if s.get('error') else 'quality', {'stop': END, 'quality': 'data_quality'})
    g.add_conditional_edges('data_quality', lambda s: 'stop' if not s.get('data_quality', {}).get('valid') else 'history', {'stop': END, 'history': 'circuit_history'})
    g.add_edge('circuit_history', 'pace_analysis')
    g.add_edge('circuit_history', 'tyre_analysis')
    g.add_edge('circuit_history', 'pit_analysis')
    g.add_edge('circuit_history', 'event_analysis')
    g.add_edge(['pace_analysis', 'tyre_analysis', 'pit_analysis', 'event_analysis'], 'evidence_synthesis')
    g.add_edge('evidence_synthesis', 'deterministic_critic')
    g.add_edge('deterministic_critic', 'llm_critic')
    g.add_conditional_edges('llm_critic', retry_router, {'retry': 'targeted_reanalysis', 'validate': 'final_validator'})
    g.add_edge('targeted_reanalysis', 'evidence_synthesis')
    g.add_edge('final_validator', 'report_generator')
    g.add_edge('report_generator', END)
    return g.compile()


race_strategy_graph = build_graph()


def run_analysis(payload: dict) -> dict:
    state = {'retry_count': 0, 'max_retries': int(payload.get('max_retries', 2)), **payload}
    result = race_strategy_graph.invoke(state)
    if result.get('error'):
        raise ValueError(result['error'])
    return result.get('report', result)
