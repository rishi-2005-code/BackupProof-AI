"""Two independent local Strands roles, with verified read-only tool calls."""
import json
import sys
import time
from backend.engine.stress_test import red_assessment, blue_assessment
from backend.agents.resilience_agent import MODEL, HOST


def role_runner(role, prompt, function):
    from strands import Agent, tool
    from strands.models.ollama import OllamaModel
    from strands.types.exceptions import MaxTokensReachedException

    class LocalModel(OllamaModel):
        def format_request(self, *args, **kwargs):
            request = super().format_request(*args, **kwargs)
            self.request_count = getattr(self,'request_count',0)+1
            if self.request_count > 4:
                raise RuntimeError('Role exceeded four model requests')
            request['think'] = False
            print(f'{role}: model request {self.request_count}', file=sys.stderr, flush=True)
            return request

    model = LocalModel(host=HOST, model_id=MODEL, temperature=0.0, max_tokens=1536,
                       additional_args={'think': False}, options={'num_ctx':8192})
    agent = Agent(model=model, tools=[tool(function)], callback_handler=None,
                  system_prompt='You are the '+role+' in a fictional winter appointment planning tabletop exercise. Call the only provided tool once, then say Done. Never invent results or give real-world clinical guidance.')
    try:
        agent(prompt+'\n/no_think')
        return 'completed'
    except MaxTokensReachedException:
        # A tool result may have completed before the optional prose was truncated.
        # The caller separately verifies tool execution; no model prose is used.
        return 'summary_token_limit'


def run_tabletop(scenario='cold_fog', budget_inr=200000, prep_days=14, runner=None):
    if type(budget_inr) is not int or not 0<=budget_inr<=2000000 or type(prep_days) is not int or not 0<=prep_days<=90:
        raise ValueError('Invalid constraints')
    from backend.engine.simulation import SCENARIOS
    if scenario not in SCENARIOS:
        raise ValueError('Unknown scenario')
    trace, results, role_status = [], {}, {}
    execute = runner or role_runner

    def record(role, name, calculation):
        if name not in results:
            print(f'{role}: tool started: {name}', file=sys.stderr, flush=True)
            start = time.perf_counter()
            results[name] = calculation()
            trace.append({'role':role,'tool':name,'status':'completed','duration_ms':round((time.perf_counter()-start)*1000,2)})
            print(f'{role}: tool completed: {name}', file=sys.stderr, flush=True)
        return results[name]

    def challenge_plan() -> str:
        """Evaluate the reference plan against four predefined synthetic winter stress cases."""
        value = record('Red Team','challenge_plan',lambda:red_assessment(scenario))
        return json.dumps({'worst_case':value['worst_case'],'worst_coverage':value['worst_coverage']})

    def defend_plan() -> str:
        """Compute the budget-feasible plan maximizing worst-case coverage across the same cases."""
        value = record('Blue Team','defend_plan',lambda:blue_assessment(scenario,budget_inr,prep_days))
        return json.dumps({'worst_coverage':value['robust_plan']['worst_coverage'],'spent_inr':value['spent_inr'],'actions':[a['id'] for a in value['selected_actions']]})

    role_status['red'] = execute('Red Team','Call challenge_plan now.',challenge_plan)
    if 'challenge_plan' not in results:
        raise RuntimeError('Red Team did not execute its tool')
    role_status['blue'] = execute('Blue Team',f"Red Team worst case: {results['challenge_plan']['worst_case']}. Call defend_plan now.",defend_plan)
    if 'defend_plan' not in results:
        raise RuntimeError('Blue Team did not execute its tool')
    return {'status':'tools_verified','framework':'AWS Strands Agents','model':MODEL,
            'mode':'local','trace':trace,'role_status':role_status,'red':results['challenge_plan'],
            'blue':results['defend_plan'],'limitation':'Synthetic tabletop exercise; only computed tool results are displayed.'}


if __name__ == '__main__':
    import argparse
    from backend.engine.simulation import SCENARIOS
    p=argparse.ArgumentParser()
    p.add_argument('--scenario',choices=SCENARIOS,default='cold_fog')
    p.add_argument('--budget',type=int,default=200000)
    p.add_argument('--prep-days',type=int,default=14)
    a=p.parse_args()
    print(json.dumps(run_tabletop(a.scenario,a.budget,a.prep_days),ensure_ascii=False))
