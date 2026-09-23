"""Experience retrieval adapters; the existing clinical Harness is unchanged."""
import json
import sys
from pathlib import Path
from ..agent.harness import run_session
from ..agent.patch import ALLOWED_TOOLS, baseline_patch
from .store import write_json


def diagnose(observations, root, endpoint, config, library, embedding_endpoint):
    root.mkdir(parents=True, exist_ok=False)
    write_json(root / 'observations.json', observations.to_dict())
    write_json(root / 'experience-before.json', library)

    def patch(directory, url, settings, prompt):
        result = baseline_patch(directory, url, settings, prompt)
        result[-1]['insert'].append({
            'id': 'experience-mcp', 'name': '@deepseek-ai/dsh-mcp-client', 'config': {
                'serverName': 'experience', 'transport': 'stdio', 'command': sys.executable,
                'args': ['-c', 'import sys; sys.path.insert(0, ' + repr(str(Path(__file__).resolve().parents[2])) + '); from clinical_skill_loop.experience.mcp import main; main()', str(directory / 'experience-before.json'),
                         '--embedding-endpoint', embedding_endpoint, '--log', str(directory / 'retrievals.jsonl')],
                'failOnStartupError': True}})
        return result

    return run_session(root, endpoint, config.agent, config.prompt_template,
                       'Patient history:\n' + observations.history, patch_factory=patch,
                       allowed_tools=ALLOWED_TOOLS | {'mcp__experience__search_experience'})


def summarize_case(root, endpoint, config, message):
    def patch(directory, url, settings, prompt):
        result = baseline_patch(directory, url, settings, prompt)
        result[-1]['insert'] = [p for p in result[-1]['insert'] if p['id'] == 'llm-local']
        return result

    root.mkdir(parents=True, exist_ok=False)
    (root / 'input.md').write_text(message, encoding='utf-8')
    return run_session(root, endpoint, config.agent, config.prompt_template, message,
                       patch_factory=patch, allowed_tools=set())
