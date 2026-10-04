import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('build_sft', Path(__file__).resolve().parents[1] / 'scripts' / 'build_sft.py')
b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)

GOLD = "--- a/src/m.py\n+++ b/src/m.py\n@@ -1,2 +1,2 @@\n-x = 1\n+x = 2\n"


def test_matches_gold_same_change():
    assert b.matches_gold(GOLD, GOLD)


def test_matches_gold_rejects_other_file():
    other = GOLD.replace('src/m.py', 'src/n.py')
    assert not b.matches_gold(other, GOLD)


def test_strip_hint():
    s = 'Fix it.' + "\n\n<reference_fix>\n" + GOLD + "</reference_fix>\nblah. Never mention or quote the reference fix."
    assert b._strip({'c': [s]}) == {'c': ['Fix it.']}


def test_conversations_keep_only_maximal_chain():
    m1 = [{'role': 'system', 'content': 'S'}, {'role': 'user', 'content': 'U'}]
    r1 = {'model': 'x', 'messages': m1, 'response': {'content': None, 'tool_calls': [{'id': '1', 'function': {'name': 'f', 'arguments': '{}'}}]}}
    m2 = m1 + [b._assistant(r1['response']), {'role': 'tool', 'tool_call_id': '1', 'content': 'ok'}]
    r2 = {'model': 'x', 'messages': m2, 'response': {'content': 'done'}}
    convs = b.conversations([r1, r2])
    assert len(convs) == 1 and convs[0]['messages'][-1]['content'] == 'done'
