"""Sequential, audited requests to a loopback vLLM endpoint."""
import json
import time
import threading
from contextlib import nullcontext
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Client:
    def __init__(self, endpoint, model, output, max_tokens=4096, timeout=300, resume=False,
                 max_inflight=1, execution_segment='sequential-original', endpoint_gate=None,
                 enable_thinking=True):
        p = urlsplit(endpoint)
        if (p.scheme != 'http' or p.hostname not in {'localhost', '127.0.0.1', '::1'}
                or p.username or p.password or p.query or p.fragment):
            raise ValueError('Use an unauthenticated loopback vLLM endpoint')
        self.endpoint, self.model, self.output = endpoint.rstrip('/'), model, Path(output)
        self.max_tokens, self.timeout = max_tokens, timeout
        self.enable_thinking = enable_thinking
        if max_inflight < 1:
            raise ValueError('max_inflight must be positive')
        self._local = threading.local()
        self._sequence_lock = threading.Lock()
        self._gate = threading.BoundedSemaphore(max_inflight)
        self._endpoint_gate = endpoint_gate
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

    def chat(self, messages, tools=None, seed=42, tool_choice='auto', parallel_tool_calls=None, max_tokens=None,
             response_format=None, fit_context=False):
        with self._gate:
            with self._endpoint_gate if self._endpoint_gate is not None else nullcontext():
                return self._chat(messages, tools, seed, tool_choice, parallel_tool_calls, max_tokens, response_format, fit_context)

    def _chat(self, messages, tools, seed, tool_choice, parallel_tool_calls, max_tokens=None, response_format=None,
              fit_context=False):
        with self._sequence_lock:
            self.sequence += 1
            sequence = self.sequence
        payload = dict(model=self.model, messages=messages, max_tokens=self.max_tokens if max_tokens is None else max_tokens,
                       temperature=0.7, top_p=0.95, seed=seed,
                       chat_template_kwargs={'enable_thinking': self.enable_thinking})
        if response_format is not None:
            payload['response_format'] = response_format
        if tools:
            payload.update(tools=tools, tool_choice=tool_choice)
            if parallel_tool_calls is not None:
                payload['parallel_tool_calls'] = parallel_tool_calls
        folder = self.output / 'requests' / f'{sequence:05d}'
        folder.mkdir(parents=True, exist_ok=False)
        (folder / 'request.json').write_text(json.dumps(payload, indent=2))
        (folder / 'execution.json').write_text(json.dumps(dict(segment_id=self.execution_segment,
                                                              max_inflight=self.max_inflight, endpoint=self.endpoint)))
        start = time.time()
        try:
            if not hasattr(self._local, 'opener'):
                self._local.opener = build_opener(ProxyHandler({}), NoRedirect())
            if fit_context:
                tokenization = dict(model=self.model, messages=messages, add_generation_prompt=True,
                                    chat_template_kwargs=payload['chat_template_kwargs'])
                if tools:
                    tokenization['tools'] = tools
                # vLLM exposes /tokenize outside its /v1 OpenAI prefix.
                tokenize_url = self.endpoint.removesuffix('/v1') + '/tokenize'
                request = Request(tokenize_url, data=json.dumps(tokenization).encode(),
                                  headers={'Content-Type': 'application/json'})
                with self._local.opener.open(request, timeout=self.timeout) as response:
                    counted = json.load(response)
                count, limit = counted['count'], counted['max_model_len']
                if not isinstance(count, int) or not isinstance(limit, int) or count < 0 or limit < 1:
                    raise ValueError('Invalid token-count response from inference server')
                available = limit - count - 64
                budget = dict(input_tokens=count, context_limit=limit, safety_margin=64,
                              requested_output_tokens=payload['max_tokens'],
                              output_tokens=min(payload['max_tokens'], max(0, available)))
                (folder / 'context-budget.json').write_text(json.dumps(budget, indent=2))
                if available < 256:
                    raise ValueError(f'Reflection input uses {count}/{limit} tokens; '
                                     'insufficient output space. Use a smaller training window.')
                payload['max_tokens'] = min(payload['max_tokens'], available)
                (folder / 'request.json').write_text(json.dumps(payload, indent=2))
            request = Request(self.endpoint + '/chat/completions',
                data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
            with self._local.opener.open(request, timeout=self.timeout) as response:
                result = json.load(response)
            (folder / 'response.json').write_text(json.dumps(result, indent=2))
            choice = result['choices'][0]
            if choice['finish_reason'] not in {'stop', 'tool_calls'}:
                raise ValueError(f"Incomplete generation: {choice['finish_reason']}")
            return choice['message']
        except Exception as exc:
            error = dict(error_type=type(exc).__name__, error=str(exc), http_status=getattr(exc, 'code', None))
            if hasattr(exc, 'read'):
                error['response_body'] = exc.read().decode(errors='replace')
            (folder / 'error.json').write_text(json.dumps(error))
            raise
        finally:
            (folder / 'timing.json').write_text(json.dumps(dict(start=start, end=time.time())))
