import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('train_lora', Path(__file__).resolve().parents[1] / 'scripts' / 'train_lora.py')
t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)


class FakeTok:
    """Prefix-stable toy template: <role>content</role>, generation prompt '<assistant>'."""
    def apply_chat_template(self, msgs, tools=None, tokenize=False, add_generation_prompt=False):
        s = ''.join(f"<{m['role']}>{m.get('content') or ''}{m.get('tool_calls') or ''}</{m['role']}>" for m in msgs)
        return s + ('<assistant>' if add_generation_prompt else '')

    def __call__(self, text, add_special_tokens=True):
        return {'input_ids': [ord(c) for c in text]}


def test_norm_parses_tool_arguments():
    m = t.norm_messages([{'role': 'assistant', 'content': None,
                          'tool_calls': [{'id': '1', 'function': {'name': 'f', 'arguments': '{"a": 1}'}}]}])
    assert m[0]['tool_calls'][0]['function']['arguments'] == {'a': 1} and 'content' not in m[0]


def test_encode_masks_everything_but_assistant():
    conv = {'messages': [{'role': 'user', 'content': 'hi'}, {'role': 'assistant', 'content': 'yo'}]}
    e = t.encode(FakeTok(), conv, 10_000)
    trained = ''.join(chr(i) for i, l in zip(e['input_ids'], e['labels']) if l != -100)
    assert trained == 'yo</assistant>'


def test_encode_drops_too_long():
    conv = {'messages': [{'role': 'user', 'content': 'x' * 100}, {'role': 'assistant', 'content': 'y'}]}
    assert t.encode(FakeTok(), conv, 50) is None
