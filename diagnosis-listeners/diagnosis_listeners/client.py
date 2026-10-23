"""Sequential, audited requests to a loopback vLLM endpoint."""
import json
import time
import threading
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Client:
    def __init__(self, endpoint, model, output, max_tokens=4096, timeout=300, resume=False,
                 max_inflight=1, execution_segment='sequential-original'):
        p = urlsplit(endpoint)
        if (p.scheme != 'http' or p.hostname not in {'localhost', '127.0.0.1', '::1'}
                or p.username or p.password or p.query or p.fragment):
            raise ValueError('Use an unauthenticated loopback vLLM endpoint')
        self.endpoint, self.model, self.output = endpoint.rstrip('/'), model, Path(output)
        self.max_tokens, self.timeout = max_tokens, timeout
        if max_inflight < 1:
            raise ValueError('max_inflight must be positive')
        self._local = threading.local()
        self._sequence_lock = threading.Lock()
        self._gate = threading.BoundedSemaphore(max_inflight)
        self.max_inflight = max_inflight
        self.execution_segment = execution_segment
        self.sequence = 0
        if resume:
            existing = sorted((self.output / 'requests').glob('*'))
            self.sequence = max((int(p.name) for p in existing), default=0)
            for folder in existing:
                if not (folder / 'timing.json').exists():
                    # Explicit resume is allowed only after confirming the old runner is terminal.
                    (folder / 'interrupted.json').write_text(json.dumps(dict(
                        status='interrupted', reason='Runner exited before recording response',
                        observed_unix=time.time())))
                    (folder / 'timing.json').write_text(json.dumps(dict(
                        start=(folder / 'request.json').stat().st_mtime, end=time.time())))

    def chat(self, messages, tools=None, seed=42, tool_choice='auto', parallel_tool_calls=None):
        with self._gate:
            return self._chat(messages, tools, seed, tool_choice, parallel_tool_calls)

    def _chat(self, messages, tools, seed, tool_choice, parallel_tool_calls):
        with self._sequence_lock:
            self.sequence += 1
            sequence = self.sequence
        payload = dict(model=self.model, messages=messages, max_tokens=self.max_tokens,
                       temperature=0.7, top_p=0.95, seed=seed,
                       chat_template_kwargs={'enable_thinking': False})
        if tools:
            payload.update(tools=tools, tool_choice=tool_choice)
            if parallel_tool_calls is not None:
                payload['parallel_tool_calls'] = parallel_tool_calls
        folder = self.output / 'requests' / f'{sequence:05d}'
        folder.mkdir(parents=True, exist_ok=False)
        (folder / 'request.json').write_text(json.dumps(payload, indent=2))
        (folder / 'execution.json').write_text(json.dumps(dict(segment_id=self.execution_segment,
                                                              max_inflight=self.max_inflight)))
        start = time.time()
        try:
            request = Request(self.endpoint + '/chat/completions',
                data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
            if not hasattr(self._local, 'opener'):
                self._local.opener = build_opener(ProxyHandler({}), NoRedirect())
            with self._local.opener.open(request, timeout=self.timeout) as response:
                result = json.load(response)
            (folder / 'response.json').write_text(json.dumps(result, indent=2))
            choice = result['choices'][0]
            if choice['finish_reason'] not in {'stop', 'tool_calls'}:
                raise ValueError(f"Incomplete generation: {choice['finish_reason']}")
            return choice['message']
        except Exception as exc:
            (folder / 'error.json').write_text(json.dumps(dict(error_type=type(exc).__name__, error=str(exc),
                http_status=getattr(exc, 'code', None))))
            raise
        finally:
            (folder / 'timing.json').write_text(json.dumps(dict(start=start, end=time.time())))
