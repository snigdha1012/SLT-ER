"""Independent role endpoints with shared endpoint limits and separate request logs."""
import json
from pathlib import Path
import threading

from .client import Client


class AgentClients:
    def __init__(self, speaker, listener, reflection):
        self.speaker, self.listener, self.reflection = speaker, listener, reflection

    def chat(self, *args, **kwargs):
        return self.speaker.chat(*args, **kwargs)

    @property
    def sequence(self):
        return sum(c.sequence for c in {self.speaker, self.listener, self.reflection})


def configure_roles(args, manifest):
    """Resolve explicit independent roles without changing default single-student runs."""
    specs = dict(
        speaker=dict(directory='.', model=args.model, endpoint=args.endpoint, max_inflight=args.max_inflight),
        teacher=dict(directory='teacher', model=args.teacher_model, endpoint=args.teacher_endpoint, max_inflight=1))
    for flag, name in [('listener', 'listener'), ('reflection', 'student_reflection')]:
        fields = [getattr(args, f'{flag}_{field}') for field in ('model', 'endpoint', 'serving_record')]
        if any(v is not None for v in fields) and not all(v is not None for v in fields):
            raise ValueError(f'--{flag}-model, --{flag}-endpoint and --{flag}-serving-record must be provided together')
        model, endpoint, record = fields if all(v is not None for v in fields) else (
            args.model, args.endpoint, args.serving_record)
        saved = json.loads(Path(record).read_text())
        if saved.get('model') != model or saved.get('endpoint') != endpoint:
            raise ValueError(f'{name} serving record does not match model/endpoint')
        manifest[f'{name}_serving_record'] = saved
        specs[name] = dict(directory=flag, model=model, endpoint=endpoint,
                           max_inflight=1 if flag=='reflection' else args.max_inflight)
    manifest['request_streams'] = specs
    manifest['roles'] = {name: dict(model=s['model'], endpoint=s['endpoint']) for name,s in specs.items()}


def create_clients(args, manifest):
    gates = {s['endpoint']: threading.BoundedSemaphore(args.max_inflight)
             for s in manifest['request_streams'].values()}
    clients = {}
    for name,s in manifest['request_streams'].items():
        tokens = args.teacher_max_tokens if name=='teacher' else args.reflection_max_tokens if name=='student_reflection' else args.max_tokens
        clients[name] = Client(s['endpoint'], s['model'], args.output / s['directory'], tokens,
            resume=args.resume, max_inflight=s['max_inflight'], execution_segment=args.execution_segment,
            endpoint_gate=gates[s['endpoint']])
    return AgentClients(clients['speaker'], clients['listener'], clients['student_reflection']), clients['teacher']
